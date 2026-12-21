"""Atributos, janelas e medidas dos notebooks, comparados com contas feitas de outro jeito ou à mão."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import f1_score

import comum
from classificadores import COLUNAS_REGRA, MODELOS, REGRA, montar, prever
from comum import CLASSES, conferir_atributos, estabilidade_escolha, intervalos_f1
from deteccao import alarmes_falsos, atrasos, atrasos_por_fase, medir_deteccao, resumir_atrasos
from janelas import (TIMEOUT_S, adicionar_atributos_janela, carregar_com_janelas, carregar_com_roteiro, colunas_janela,
                     colunas_mudanca, instante_decisao)

NS = 1_000_000_000


def consultas(quantidade=240, semente=0):
    """Consultas inventadas de quatro sensores em dois gateways, com falhas e latências sorteadas."""
    rng = np.random.default_rng(semente)
    sensor = np.arange(quantidade) % 4
    envio = (np.arange(quantidade) // 4 * 5 + sensor) * NS
    valida = pd.Series(rng.random(quantidade) > 0.2)
    latencia = rng.uniform(50, 9000, quantidade)
    medidas = pd.DataFrame({"temperature": rng.normal(30, 5, quantidade), "latency_ms": latencia,
                            "battery_rate_pp_min": rng.random(quantidade)}).where(valida)
    chegada = pd.Series(envio + (latencia * 1e6).astype("int64"), dtype="Int64").where(valida)
    return medidas.assign(run_id="run-01-1", device_id=[f"d{s}" for s in sensor],
                          gateway_id=[f"g{s // 2}" for s in sensor], available=valida.astype(int),
                          sent_time=pd.Series(envio, dtype="Int64"), receipt_time=chegada)


class Janelas(unittest.TestCase):
    def test_decisao_na_chegada_ou_no_timeout(self):
        dados = pd.DataFrame({"sent_time": [0, 0], "receipt_time": [2 * NS, None]}, dtype="Int64")
        self.assertEqual(list(instante_decisao(dados)), [2 * NS, TIMEOUT_S * NS])

    def test_iguais_ao_calculo_direto(self):
        dados = consultas()
        janelas = adicionar_atributos_janela(dados, (60,), (60,))
        decisao = instante_decisao(dados)
        for i in (0, 37, 120, 239):
            idade = decisao[i] - decisao
            recente, anterior = (idade >= 0) & (idade < 60 * NS), (idade >= 60 * NS) & (idade < 120 * NS)
            sensor, gateway = (dados[c] == dados[c][i] for c in ("device_id", "gateway_id"))
            esperado = {"temp_media_60s": dados["temperature"][sensor & recente].mean(),
                        "disponibilidade_60s": dados["available"][sensor & recente].mean(),
                        "gw_temp_max_60s": dados["temperature"][gateway & recente].max(),
                        "gw_latencia_mediana_60s": dados["latency_ms"][gateway & recente].median(),
                        "gw_falhas_60s": 1 - dados["available"][gateway & recente].mean(),
                        "gw_mudanca_temp_60s": (dados["temperature"][gateway & recente].mean()
                                                - dados["temperature"][gateway & anterior].mean())}
            for coluna, valor in esperado.items():
                with self.subTest(consulta=i, coluna=coluna):
                    np.testing.assert_allclose(janelas[coluna][i], valor)

    def test_nada_do_futuro(self):
        """Trocar tudo o que fica conhecido depois de um instante não muda as janelas decididas até ele."""
        dados = consultas()
        corte = 150 * NS
        futuro = instante_decisao(dados) > corte
        outros = dados.copy()
        outros.loc[futuro, ["temperature", "latency_ms", "battery_rate_pp_min"]] = 999.0
        outros.loc[futuro, "available"] = 0
        colunas = colunas_janela(30) + colunas_janela(120) + colunas_mudanca(60)
        antes, depois = (adicionar_atributos_janela(d, (30, 120), (60,)).loc[~futuro, colunas] for d in (dados, outros))
        self.assertTrue(0 < futuro.sum() < len(dados))
        pd.testing.assert_frame_equal(antes, depois)


class Carregamento(unittest.TestCase):
    """Leitura de um dataset inventado: duas execuções de 300 s, com a volta ao normal na primeira."""

    FASES = {"run-01-7": [["normal", 0, 100], ["pre_disaster", 100, 200], ["normal", 200, 300]],
             "run-02-8": [["disaster", 0, 150], ["post_disaster", 150, 300]]}
    ROTEIRO = [{"run": "run-01", "composition": "alerta", "repetition": 1, "intensity": 0.9, "intensity_level": "low"},
               {"run": "run-02", "composition": "crise", "repetition": 2, "intensity": 1.2, "intensity_level": "high"}]

    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        for nome, valor in (("REPO", self.pasta), ("DATASETS", self.pasta / "dataset")):
            troca = mock.patch.object(comum, nome, valor)
            troca.start()
            self.addCleanup(troca.stop)
        partes = []
        for semente, (run_id, fases) in enumerate(self.FASES.items()):
            parte = consultas(semente=semente)
            segundos = parte["sent_time"].astype(float) / NS
            fase = [next(nome for nome, inicio, fim in fases if inicio <= s < fim) for s in segundos]
            partes.append(parte.assign(run_id=run_id, label=fase, elapsed_s=segundos, device_role="control",
                                       timestamp="1970-01-01T00:00:00+00:00", crossed_phase=0))
        self.todas = pd.concat(partes, ignore_index=True)
        self.cruzam = [70, 75, 300]
        self.todas.loc[self.cruzam, "crossed_phase"] = 1

    def gravar(self, roteiro=None, situacao="completed"):
        dataset, cenarios = self.pasta / "dataset/v9", self.pasta / "cenarios/v9/configuracoes"
        for pasta in (dataset, cenarios):
            pasta.mkdir(parents=True, exist_ok=True)
        self.todas.to_csv(dataset / "dataset.csv", index=False)
        registro = {"status": situacao, "executions": [{"run_id": r, "phase_sequence": f}
                                                       for r, f in self.FASES.items()]}
        (dataset / "execucao.json").write_text(json.dumps(registro), encoding="utf-8")
        (cenarios / "summary.json").write_text(json.dumps({"runs": roteiro or self.ROTEIRO}), encoding="utf-8")

    def test_respostas_que_cruzam_fase_so_contam_nas_janelas(self):
        self.gravar()
        dados = carregar_com_janelas("v9", (60,), (30,))
        self.assertEqual(len(dados), len(self.todas) - len(self.cruzam))
        self.assertEqual(list(dados.index), list(range(len(dados))))
        completas = adicionar_atributos_janela(self.todas, (60,), (30,)).drop(index=self.cruzam).reset_index(drop=True)
        colunas = colunas_janela(60) + colunas_mudanca(30)
        pd.testing.assert_frame_equal(dados[colunas], completas[colunas])
        sem_elas = adicionar_atributos_janela(self.todas.drop(index=self.cruzam).reset_index(drop=True), (60,), (30,))
        self.assertFalse(dados[colunas].equals(sem_elas[colunas]))

    def test_execucao_e_rotulo(self):
        self.gravar()
        dados = carregar_com_janelas("v9")
        self.assertEqual(list(dados["run"].unique()), ["run-01", "run-02"])
        self.assertEqual(list(dados["y"]), list(self.todas["label"].drop(index=self.cruzam)))

    def test_posicao_na_fase_mesmo_com_o_normal_repetido(self):
        self.gravar()
        dados = carregar_com_roteiro("v9")
        for run_id, fases in self.FASES.items():
            for ordem, (fase, inicio, fim) in enumerate(fases):
                nesta = dados[(dados["run_id"] == run_id) & (dados["elapsed_s"] >= inicio) & (dados["elapsed_s"] < fim)]
                with self.subTest(execucao=run_id, ordem=ordem):
                    self.assertGreater(len(nesta), 0)
                    self.assertEqual(set(nesta["ordem_fase"]), {ordem})
                    self.assertEqual(set(nesta["y"]), {fase})
                    np.testing.assert_allclose(nesta["desde_inicio_s"], nesta["elapsed_s"] - inicio)

    def test_composicao_de_cada_execucao(self):
        self.gravar()
        dados = carregar_com_roteiro("v9")
        for esperado in self.ROTEIRO:
            desta = dados[dados["run"] == esperado["run"]]
            for campo in ("composition", "repetition", "intensity", "intensity_level"):
                self.assertEqual(set(desta[campo]), {esperado[campo]})

    def test_versao_sem_composicao(self):
        self.gravar([{"run": "run-01", "intensity": 1.0}, {"run": "run-02", "intensity": 1.1}])
        dados = carregar_com_roteiro("v9")
        self.assertIn("intensity", dados)
        self.assertNotIn("composition", dados)

    def test_dataset_reprovado_ou_fora_do_roteiro(self):
        self.gravar(situacao="needs_review")
        with self.assertRaisesRegex(AssertionError, "reprovadas"):
            carregar_com_roteiro("v9")
        self.todas.loc[5, "elapsed_s"] = 300  # o fim não pertence à última fase
        self.gravar()
        with self.assertRaisesRegex(AssertionError, "fora das fases"):
            carregar_com_roteiro("v9")


class Atributos(unittest.TestCase):
    def test_permitidos(self):
        conferir_atributos(["temperature", "battery", "drop_rate", *colunas_janela(60), *colunas_mudanca(120)])

    def test_proibidos(self):
        for coluna in ("elapsed_s", "event_name", "device_role", "device_id", "run", "composition", "intensity",
                       "ordem_fase", "desde_inicio_s", "label", "in_transition", "latitude", "intensity_60s",
                       "gw_falhas", "gw_falhas_60", "elapsed_s_60s"):
            with self.subTest(coluna), self.assertRaisesRegex(ValueError, coluna):
                conferir_atributos(["temperature", coluna])

    def test_treino_recusa_proibidos(self):
        dados = pd.DataFrame({"temperature": [1.0, 2.0], "elapsed_s": [1.0, 2.0], "y": ["normal", "disaster"]})
        with self.assertRaisesRegex(ValueError, "elapsed_s"):
            prever(MODELOS["KNN"], dados, ["temperature", "elapsed_s"], [([0, 1], [0, 1])])


class TreinosGuardados(unittest.TestCase):
    """Um treino só é reaproveitado se os valores, o código dele e o código que ele chama forem os mesmos."""

    BASE = """
LIMITE = 3

def auxiliar(x):
    return x + 1

def treino():
    return auxiliar(LIMITE)
"""

    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        troca = mock.patch.object(comum, "GUARDADOS", Path(temporaria.name) / "previsoes")
        troca.start()
        self.addCleanup(troca.stop)

    def guardados(self, *trocas, chave=("a",)):
        """Guarda o treino de BASE com as trocas pedidas, como em um notebook, e conta os arquivos gravados."""
        texto = self.BASE
        for antes, depois in trocas:
            self.assertIn(antes, texto)
            texto = texto.replace(antes, depois)
        celula = {"__name__": "__main__"}
        exec(texto, celula)
        resultado = comum.guardar(celula["treino"], *chave)
        self.assertEqual(resultado, celula["treino"]())
        return len(list(comum.GUARDADOS.glob("*.joblib")))

    def test_o_mesmo_codigo_e_reaproveitado(self):
        self.assertEqual(self.guardados(), 1)
        self.assertEqual(self.guardados(), 1)
        self.assertEqual(self.guardados(("def treino():\n", "# explicação\n\n\ndef treino():\n    # outra\n")), 1)

    def test_mudancas_que_refazem_o_treino(self):
        self.guardados()
        casos = {"código do treino": ("auxiliar(LIMITE)", "auxiliar(LIMITE) * 2"),
                 "função que ele chama": ("x + 1", "x + 2"), "constante que ele usa": ("LIMITE = 3", "LIMITE = 4")}
        for quantidade, (nome, troca) in enumerate(casos.items(), 2):
            with self.subTest(nome):
                self.assertEqual(self.guardados(troca), quantidade)
        self.assertEqual(self.guardados(chave=("b",)), len(casos) + 2)

    def codigo(self, texto):
        """O que entra na chave para a função ``treino`` de uma célula."""
        celula = {"__name__": "__main__"}
        exec(texto, celula)
        return repr(comum._codigo(celula["treino"]))

    def test_codigo_de_classes(self):
        """Métodos estáticos e de classe, propriedades e classes herdadas também entram na chave."""
        for decorador in ("@staticmethod", "@classmethod", "@property", ""):
            with self.subTest(decorador or "classe herdada"):
                texto = (f"class Base:\n    {decorador or 'pass'}\n    def valor(*partes):\n        return 1\n\n"
                         "class Filha(Base):\n    pass\n\ndef treino():\n    return Filha().valor\n")
                self.assertEqual(self.codigo(texto), self.codigo(texto))
                self.assertNotEqual(self.codigo(texto), self.codigo(texto.replace("return 1", "return 2")))

    def test_formas_que_a_chave_nao_veria_sao_recusadas(self):
        auxiliar = "def auxiliar(x=1):\n    return x\n\n"
        casos = {"partial": f"from functools import partial\n{auxiliar}outra = partial(auxiliar, 2)\n",
                 "cache": f"from functools import cache\n{auxiliar}outra = cache(auxiliar)\n",
                 "from comum import": "import comum\nimport comum as outra\n"}
        for mensagem, texto in casos.items():
            with self.subTest(mensagem), self.assertRaisesRegex(TypeError, mensagem):
                self.codigo(f"{texto}\ndef treino():\n    return outra\n")

    def test_bibliotecas_sao_aceitas(self):
        self.codigo("import numpy as np\nfrom functools import cache\n\ndef treino():\n    return np.mean, cache\n")

    def test_notas_e_previsoes_saem_do_mesmo_treino(self):
        dados = consultas().dropna().reset_index(drop=True)
        dados["y"] = np.where(dados["temperature"] > 30, "disaster", "normal")
        rodadas = [(np.arange(60), np.arange(60, len(dados))), (np.arange(60, len(dados)), np.arange(60))]
        modelo = MODELOS["Árvore de Decisão"]
        previstas = prever(modelo, dados, ["temperature", "latency_ms"], rodadas)
        notas = prever(modelo, dados, ["temperature", "latency_ms"], rodadas, notas=True)
        self.assertEqual(len(list(comum.GUARDADOS.glob("*.joblib"))), 1)
        pd.testing.assert_series_equal(notas["previsto"], previstas)
        self.assertEqual(list(notas.columns), ["disaster", "normal", "previsto"])
        self.assertEqual(list(notas.index), list(dados.index))
        np.testing.assert_allclose(notas[["disaster", "normal"]].sum(axis=1), 1)

    def test_codigo_de_um_modelo_do_projeto(self):
        def previsao(regra, X):
            return X

        def resumo():
            resultado = comum.hashlib.sha256()
            comum._resumir(montar(REGRA), resultado)
            return resultado.hexdigest()

        antes = resumo()
        self.assertEqual(antes, resumo())
        with mock.patch.object(type(REGRA), "predict", previsao):
            self.assertNotEqual(antes, resumo())

    def test_previsoes_dependem_do_codigo_de_prever_rodadas(self):
        dados = pd.DataFrame({"temperature": [1.0, 2.0, 3.0, 4.0], "y": ["normal", "disaster"] * 2})
        with mock.patch.object(comum, "guardar", side_effect=lambda calcular, *chave: calcular()) as guardar:
            prever(MODELOS["Árvore de Decisão"], dados, ["temperature"], [([0, 1], [2, 3])])
        self.assertIn("rodada", [parte[0] for parte in comum._codigo(guardar.call_args.args[0])
                                 if isinstance(parte, list)])

    def test_chave_igual_em_outro_processo(self):
        """Uma execução interrompida só continua de onde parou se a chave não mudar entre processos."""
        comando = ("import comum, hashlib; from classificadores import MODELOS, REGRA, montar; r = hashlib.sha256(); "
                   "comum._resumir([comum._codigo(comum.prever_rodadas), montar(REGRA), montar(MODELOS['XGBoost'])], "
                   "r); "
                   "print(r.hexdigest())")
        resumos = {subprocess.run([sys.executable, "-c", comando], check=True, capture_output=True, text=True,
                                  env={"PYTHONPATH": ":".join(sys.path), "PYTHONHASHSEED": semente}).stdout
                   for semente in ("1", "2", "3")}
        self.assertEqual(len(resumos), 1)


def bom_e_ruim():
    """Dez execuções de 40 consultas e duas previsões; a ruim erra tudo o que a boa erra, e mais."""
    rng = np.random.default_rng(1)
    real = pd.Series(rng.choice(CLASSES, 400))
    erra = pd.Series(rng.random(400) < np.repeat(rng.uniform(0, 0.6, 10), 40))
    return (real, pd.Series(np.arange(400) // 40), real.where(~erra, "normal"),
            real.where(~erra & (rng.random(400) > 0.3), "disaster"))


class Intervalos(unittest.TestCase):
    def setUp(self):
        self.real, self.execucao, self.bom, self.ruim = bom_e_ruim()

    def test_igual_ao_sklearn_e_contem_o_valor(self):
        tabela = intervalos_f1(self.real, {"bom": self.bom, "ruim": self.ruim}, self.execucao, referencia="ruim")
        for nome, prev in (("bom", self.bom), ("ruim", self.ruim)):
            valor = f1_score(self.real, prev, average="macro")
            self.assertAlmostEqual(tabela.loc[nome, "F1 (macro)"], valor)
            self.assertTrue(tabela.loc[nome, "de"] < valor < tabela.loc[nome, "até"])
        self.assertAlmostEqual(tabela.loc["bom", "diferença"],
                               tabela.loc["bom", "F1 (macro)"] - tabela.loc["ruim", "F1 (macro)"])

    def test_sorteia_execucoes_inteiras(self):
        """Com execuções idênticas entre si, o sorteio de execuções não muda nada e o intervalo tem largura zero."""
        real = pd.Series(CLASSES * 5)
        prev = pd.Series(["normal", "normal", "disaster", "post_disaster"] * 5)
        linha = intervalos_f1(real, {"m": prev}, pd.Series(np.arange(20) // 4)).loc["m"]
        self.assertAlmostEqual(linha["de"], linha["até"])

    def test_estrato_mantem_cada_grupo(self):
        """Uma execução por grupo: sorteando dentro dos grupos, sai sempre o mesmo conjunto."""
        linha = intervalos_f1(self.real, {"m": self.bom}, self.execucao, estrato=self.execucao).loc["m"]
        self.assertAlmostEqual(linha["de"], linha["até"])


class EstabilidadeEscolha(unittest.TestCase):
    def test_melhor_em_tudo_vence_todos_os_sorteios(self):
        real, execucao, bom, ruim = bom_e_ruim()
        previsoes = {(av, nome): prev for av in ("a", "b") for nome, prev in (("bom", bom), ("ruim", ruim))}
        tabela = estabilidade_escolha(real, previsoes, execucao, sorteios=500)
        self.assertEqual(list(tabela.columns), ["a", "b", "média", "pior caso"])
        self.assertTrue((tabela.sum() == 1).all())
        self.assertTrue((tabela.loc["bom"] == 1).all())

    def test_media_e_pior_caso_escolhem_diferente(self):
        """Perfeito numa avaliação e fraco na outra vence pela média; o regular nas duas, pelo pior caso."""
        real = pd.Series(CLASSES * 5)
        regular = pd.Series(["normal", "normal", "disaster", "post_disaster"] * 5)  # F1 0,667
        fraco = pd.Series(["normal", "normal", "normal", "post_disaster"] * 5)  # F1 0,375
        previsoes = {("a", "irregular"): real, ("b", "irregular"): fraco,
                     ("a", "regular"): regular, ("b", "regular"): regular}
        tabela = estabilidade_escolha(real, previsoes, pd.Series(np.arange(20) // 4), sorteios=50)
        self.assertEqual(tabela["média"].idxmax(), "irregular")
        self.assertEqual(tabela["pior caso"].idxmax(), "regular")
        self.assertEqual(tabela.loc["regular", "pior caso"], 1)


def sequencia(previstos, reais, ordem=1, inicio_s=0):
    """Consultas de um sensor a cada 5 s em uma fase, respondidas em 1 s, e a previsão de cada uma."""
    envio = inicio_s + 5 * np.arange(len(previstos))
    dados = pd.DataFrame({"run_id": "run-01-1", "device_id": "d1", "ordem_fase": ordem, "y": reais,
                          "desde_inicio_s": envio - inicio_s, "sent_time": pd.array(envio * NS, "Int64"),
                          "receipt_time": pd.array((envio + 1) * NS, "Int64")})
    return dados, pd.Series(previstos)


class Deteccao(unittest.TestCase):
    N, D = "normal", "disaster"

    def test_atraso_conta_ate_a_terceira_resposta(self):
        casos = {(self.D,) * 4: 11, (self.N, self.D, self.D, self.D): 16,
                 (self.D, self.D, self.N, self.D, self.D, self.D): 26, (self.D, self.D, self.N, self.D, self.D): np.nan}
        for previstos, esperado in casos.items():
            with self.subTest(previstos):
                np.testing.assert_equal(atrasos(*sequencia(previstos, self.D))["atraso_s"].item(), esperado)

    def test_primeira_fase_nao_tem_atraso(self):
        self.assertTrue(atrasos(*sequencia([self.N] * 5, self.N, ordem=0)).empty)

    def test_fase_nunca_reconhecida_conta_na_mediana(self):
        self.assertEqual(resumir_atrasos(pd.Series([11, 16, np.nan]))["atraso mediano (s)"], 16)
        self.assertEqual(resumir_atrasos(pd.Series([11, np.nan, np.nan]))["atraso mediano (s)"], np.inf)

    def test_uma_sequencia_longa_e_um_so_alarme(self):
        previstos = [self.N, *[self.D] * 6, self.N, self.D, self.D, self.N, *[self.D] * 3]
        alarmes, horas = alarmes_falsos(*sequencia(previstos, self.N, ordem=0))
        self.assertEqual(alarmes, 2)
        self.assertAlmostEqual(horas, 5 * (len(previstos) - 1) / 3600)

    def test_na_volta_ao_normal_so_conta_depois_do_reconhecimento(self):
        demora = [self.D] * 5
        self.assertEqual(alarmes_falsos(*sequencia([*demora, *[self.N] * 5], self.N, ordem=2))[0], 0)
        self.assertEqual(alarmes_falsos(*sequencia([*demora, *[self.N] * 5, *demora], self.N, ordem=2))[0], 1)


class ResumoDaDeteccao(unittest.TestCase):
    """As tabelas do atraso e dos alarmes, com três sensores: normal, desastre e a volta ao normal."""

    def setUp(self):
        n, d = "normal", "disaster"
        # (ordem da fase, rótulo, previsões) de cada sensor: atrasos de 11 s, 16 s e nunca no desastre.
        sensores = {"d1": [(0, n, [n] * 6), (1, d, [d] * 6), (2, n, [n] * 6)],
                    "d2": [(0, n, [d, d, d, n, n, n]), (1, d, [n, d, d, d, d, d]), (2, n, [d, n, n, n, d, d])],
                    "d3": [(0, n, [n] * 6), (1, d, [n] * 6), (2, n, [d] * 6)]}
        partes = [sequencia(previstas, real, ordem, 30 * ordem) + (sensor,) for sensor, fases in sensores.items()
                  for ordem, real, previstas in fases]
        self.dados = pd.concat([dados.assign(device_id=sensor) for dados, _, sensor in partes], ignore_index=True)
        self.prev = pd.concat([prev for _, prev, _ in partes], ignore_index=True)

    def test_medidas_gerais(self):
        medidas = medir_deteccao(self.dados, self.prev)
        # Seis mudanças: 11, 16 e nunca no desastre; 11, 16 e nunca na volta ao normal.
        self.assertEqual(medidas["atraso mediano (s)"], 16)
        self.assertAlmostEqual(medidas["nunca reconhecidas"], 2 / 6)
        self.assertAlmostEqual(medidas["reconhecidas em 60 s"], 4 / 6)
        # Um alarme (d2, no começo). Horas: 25 s da primeira fase de cada sensor; na volta, só depois de reconhecida.
        self.assertAlmostEqual(medidas["alarmes falsos por hora"], 1 / ((3 * 25 + 10 + 5) / 3600))

    def test_sem_consultas_normais_nao_ha_taxa(self):
        crise = self.dados[self.dados["y"] == "disaster"]
        self.assertTrue(np.isnan(medir_deteccao(crise, self.prev)["alarmes falsos por hora"]))

    def test_por_fase_e_por_previsao(self):
        tabela = atrasos_por_fase(self.dados, {"modelo": self.prev, "perfeita": self.dados["y"]})
        self.assertEqual(list(tabela.index), [("modelo", "disaster"), ("modelo", "normal"), ("perfeita", "disaster"),
                                              ("perfeita", "normal")])
        self.assertEqual(set(tabela["mudanças"]), {3})
        self.assertEqual(list(tabela["atraso mediano (s)"]), [16, 16, 11, 11])
        np.testing.assert_allclose(tabela["nunca reconhecidas"], [1 / 3, 1 / 3, 0, 0])


class Floresta(unittest.TestCase):
    def test_previsao_sempre_igual(self):
        rng = np.random.default_rng(0)
        X, y = rng.normal(size=(400, 3)), rng.choice(CLASSES, 400)
        floresta = clone(MODELOS["Random Forest"]).set_params(n_estimators=60, min_samples_leaf=3).fit(X, y)
        notas = {floresta.predict_proba(X).tobytes() for _ in range(30)}
        self.assertEqual(len(notas), 1)
        self.assertEqual(floresta.n_jobs, -1)


class Regra(unittest.TestCase):
    """A regra de limiares, cujo treino usa uma conta acumulada, contra uma busca direta."""

    def test_perguntas_na_ordem(self):
        regra = montar(REGRA)
        X = pd.DataFrame([[0, 20, 0], [0, 40, 0], [0, 40, 1], [5, 20, 0], [5, 40, 1]] * 4, columns=COLUNAS_REGRA,
                         dtype=float)
        y = pd.Series(["normal", "pre_disaster", "post_disaster", "disaster", "disaster"] * 4)
        self.assertEqual(list(regra.fit(X, y).predict(X)), list(y))

    def test_limiares_sao_os_de_maior_f1(self):
        rng = np.random.default_rng(3)
        y = pd.Series(rng.choice(CLASSES, 300))
        X = rng.normal(size=(300, 3)) + np.c_[y == "disaster", y != "normal", y == "post_disaster"] * 1.5
        regra = type(REGRA)(candidatos=6).fit(X, y)
        escolhido = f1_score(y, regra.predict(X), average="macro")
        cortes = [np.quantile(coluna, np.linspace(0.02, 0.98, 6)) for coluna in X.T]
        melhor = 0
        for limiares in np.stack(np.meshgrid(*cortes), axis=-1).reshape(-1, 3):
            regra.limiares_ = limiares
            melhor = max(melhor, f1_score(y, regra.predict(X), average="macro"))
        self.assertAlmostEqual(escolhido, melhor)


if __name__ == "__main__":
    unittest.main()
