"""Avaliação de um dataset próprio (modelos/avaliar_dataset.py), com consultas inventadas e um modelo rápido."""

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
import pandas as pd

import avaliar_dataset as avaliador
import comum
from classificadores import MODELOS
from comum import CLASSES

ARVORE = "Árvore de Decisão"


def dataset(execucoes, semente, fases=tuple(CLASSES), por_fase=12):
    """Consultas em que a temperatura separa as fases, com todos os atributos que o avaliador usa."""
    rng = np.random.default_rng(semente)
    y = np.tile(np.repeat(fases, por_fase), execucoes)
    dados = pd.DataFrame(rng.normal(size=(len(y), len(avaliador.COLUNAS))), columns=avaliador.COLUNAS)
    dados["temperature"] += 10 * np.array([CLASSES.index(fase) for fase in y])
    return dados.assign(y=y, run=np.repeat([f"run-{n:02d}" for n in range(1, execucoes + 1)], len(fases) * por_fase))


def resumo(execucoes, repeticoes=1, semente=10**9, time_scale=1):
    return {"scenario_id": "teste", "time_scale": time_scale,
            "runs": [{"run": f"run-{n + 1:02d}", "seed": semente + n, "repetition": n % repeticoes + 1}
                     for n in range(execucoes)]}


class Avisos(unittest.TestCase):
    def avisos(self, *argumentos, presentes=CLASSES, execucoes=10, **opcoes):
        return " ".join(avaliador.avisos(resumo(execucoes, **opcoes), presentes, execucoes))

    def test_sem_avisos(self):
        self.assertEqual(self.avisos(), "")

    def test_cada_condicao(self):
        sementes_v3 = min(e["seed"] for e in comum.ler_resumo("v3"))
        casos = {"fases foram encurtadas": {"time_scale": 0.3}, "10 execuções usam sementes da v3": {
            "semente": sementes_v3}, "Sem exemplos de: Pós-desastre": {"presentes": CLASSES[:3]},
                 "Execuções no dataset: 7": {"execucoes": 7}}
        for mensagem, opcoes in casos.items():
            with self.subTest(mensagem):
                self.assertIn(mensagem, self.avisos(**opcoes))


class Rodadas(unittest.TestCase):
    def test_uma_execucao_de_fora(self):
        dados = dataset(8, 0)
        rodadas = avaliador.rodadas_proprias(dados, resumo(8))
        self.assertEqual(len(rodadas), 8)
        for treino, teste in rodadas:
            self.assertFalse(set(dados["run"].iloc[treino]) & set(dados["run"].iloc[teste]))

    def test_muitas_execucoes_deixam_uma_repeticao_de_fora(self):
        self.assertEqual(len(avaliador.rodadas_proprias(dataset(25, 0, por_fase=1), resumo(25, repeticoes=5))), 5)
        self.assertEqual(len(avaliador.rodadas_proprias(dataset(25, 0, por_fase=1), resumo(25))), 25)

    def test_fase_em_uma_so_execucao_impede_o_treino(self):
        dados = dataset(8, 0)
        dados = dados[(dados["y"] != "disaster") | (dados["run"] == "run-01")].reset_index(drop=True)
        self.assertIsNone(avaliador.rodadas_proprias(dados, resumo(8)))
        self.assertIsNone(avaliador.rodadas_proprias(dataset(8, 0, fases=("normal",)), resumo(8)))


class Medidas(unittest.TestCase):
    def test_valores_e_intervalo(self):
        dados = dataset(8, 0, por_fase=5)
        errado = dados["y"].copy()
        errado[(dados["y"] == "normal") & (dados.index % 5 == 0)] = "disaster"
        errado[(dados["y"] == "disaster") & (dados.index % 5 < 2)] = "normal"
        gerais, por_fase = avaliador.medir({("v3", "certo"): dados["y"], ("v3", "errado"): errado}, dados, CLASSES)
        linha = gerais.loc[("v3", "errado")]
        self.assertEqual(gerais.loc[("v3", "certo"), "F1 (macro)"], 1)
        self.assertAlmostEqual(linha["acurácia"], 1 - 3 / 20)
        self.assertAlmostEqual(linha["alarmes falsos"], 1 / 5)
        self.assertAlmostEqual(linha["crise prevista como normal"], 2 / 15)
        self.assertTrue(linha["de"] <= linha["F1 (macro)"] <= linha["até"])
        desastre = por_fase[(por_fase["modelo"] == "errado") & (por_fase["fase"] == "Desastre")].iloc[0]
        self.assertAlmostEqual(desastre["revocação"], 3 / 5)
        self.assertEqual(desastre["consultas"], 40)

    def test_poucas_execucoes_ficam_sem_intervalo(self):
        dados = dataset(3, 0)
        gerais, _ = avaliador.medir({("v3", "certo"): dados["y"]}, dados, CLASSES)
        self.assertTrue(gerais[["de", "até"]].isna().all(axis=None))


class Completa(unittest.TestCase):
    """O script inteiro, da leitura às tabelas e à figura."""

    def avaliar(self, execucoes, fases=tuple(CLASSES)):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        pasta = Path(temporaria.name).resolve()
        (pasta / "configuracoes").mkdir()
        (pasta / "configuracoes/summary.json").write_text(json.dumps(resumo(execucoes)), encoding="utf-8")
        bases = {"v3": dataset(9, 1), pasta: dataset(execucoes, 2, fases)}
        with (mock.patch.multiple(avaliador, ESCOLHIDOS=[ARVORE], carregar_com_janelas=lambda origem, _: bases[origem]),
              mock.patch.object(comum, "GUARDADOS", pasta / "previsoes"),
              mock.patch.object(sys, "argv", ["avaliar_dataset.py", str(pasta)]),
              contextlib.redirect_stdout(io.StringIO()) as saida):
            avaliador.main()
        tabelas = {nome: pd.read_csv(pasta / f"resultados/tabelas/{nome}.csv")
                   for nome in ("metricas_por_modelo", "metricas_por_fase")}
        self.assertTrue((pasta / "resultados/figuras/matrizes_confusao.png").is_file())
        return tabelas, saida.getvalue()

    def test_com_treino_no_proprio_dataset(self):
        tabelas, texto = self.avaliar(8)
        self.assertEqual(list(tabelas["metricas_por_modelo"]["treino"]), ["v3", "próprio dataset"])
        self.assertGreater(tabelas["metricas_por_modelo"]["F1 (macro)"].min(), 0.9)
        self.assertNotIn("Atenção", texto)

    def test_poucas_execucoes_e_fase_ausente(self):
        tabelas, texto = self.avaliar(2, fases=("normal", "pre_disaster"))
        self.assertEqual(list(tabelas["metricas_por_modelo"]["treino"]), ["v3"])
        self.assertEqual(list(tabelas["metricas_por_fase"]["fase"]), ["Normal", "Pré-desastre"])
        self.assertIn("Sem exemplos de: Desastre, Pós-desastre", texto)
        self.assertIn("Execuções no dataset: 2", texto)

    def test_modelos_escolhidos_existem(self):
        self.assertLessEqual(set(avaliador.ESCOLHIDOS), set(MODELOS))


if __name__ == "__main__":
    unittest.main()
