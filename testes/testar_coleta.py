"""Coleta em lotes (dataset/coletar_dados.py) e nova coleta das reprovadas (reproduzir.py), sem o simulador."""

import contextlib
import io
import os
import shutil
import signal
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import reproduzir
from coleta_falsa import T0_NS, gravar_coleta, trocar
from dataset import coletar_dados
from dataset.coletar_dados import CONFIG_DIGEST, RunsFailed, config_digest
from dataset.organizar_dados import FIELDS

REPO = Path(__file__).resolve().parents[1]
EXECUCOES = ("run-01", "run-06")


class ColetaConferida(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        pasta = Path(temporaria.name)
        self.configs, self.coletas = pasta / "configuracoes", pasta / "coleta"
        for nome in EXECUCOES:
            shutil.copytree(REPO / "cenarios/v3/configuracoes" / nome, self.configs / nome)
        shutil.copy(REPO / "cenarios/v3/configuracoes/summary.json", self.configs)
        self.chamadas = []

    def coletar(self, *tentativas):
        """Roda collect_checked. Cada tentativa diz o que acontece nela: 'boa', 'estragada', 'ilegivel' ou 'falha'."""
        def falsa(configs, raw, batch_size):
            resultado = tentativas[min(len(self.chamadas), len(tentativas) - 1)]
            faltam = [nome for nome in EXECUCOES if not (raw / nome).exists()]
            self.chamadas.append(faltam)
            if resultado == "falha":
                raise RunsFailed(f"Coleta não concluída: {', '.join(faltam)}.")
            for nome in faltam:
                gravar_coleta(configs / nome, raw / nome, T0_NS + len(self.chamadas) * 10**12)
            if resultado == "estragada":
                trocar(raw / "run-06/evman.log", "2.01 Created", "4.00 Bad Request")
            elif resultado == "ilegivel":
                (raw / "run-06/t0_ns.txt").unlink()

        with mock.patch.object(reproduzir, "collect_all", falsa), contextlib.redirect_stdout(io.StringIO()) as saida:
            try:
                reproduzir.collect_checked(self.configs, self.coletas)
            finally:
                self.saida = saida.getvalue()

    def guardadas(self):
        return sorted(pasta.name for pasta in (self.coletas / "reprovadas").glob("*"))

    def test_aprovadas_na_primeira(self):
        self.coletar("boa")
        self.assertEqual(self.chamadas, [list(EXECUCOES)])
        self.assertEqual(self.guardadas(), [])

    def test_so_a_reprovada_e_refeita(self):
        self.coletar("estragada", "boa")
        self.assertEqual(self.chamadas, [list(EXECUCOES), ["run-06"]])
        self.assertEqual(len(self.guardadas()), 1)
        self.assertIn("events_accepted_2_01", self.saida)

    def test_reprovada_duas_vezes_para_com_erro(self):
        with self.assertRaisesRegex(SystemExit, "Reprovadas na conferência: run-06"):
            self.coletar("estragada")
        self.assertEqual(len(self.chamadas), 2)
        self.assertEqual(len(self.guardadas()), 2)
        self.assertTrue((self.coletas / "run-01").is_dir())

    def test_ilegivel_duas_vezes_guarda_as_duas(self):
        with self.assertRaisesRegex(SystemExit, "run-06"):
            self.coletar("ilegivel")
        self.assertEqual(self.guardadas(), ["run-06-ilegivel", "run-06-ilegivel-2"])

    def test_falha_do_simulador_e_repetida(self):
        self.coletar("falha", "boa")
        self.assertEqual(self.chamadas, [list(EXECUCOES)] * 2)

    def test_falha_duas_vezes_para_com_erro(self):
        with self.assertRaisesRegex(SystemExit, "Coleta não concluída"):
            self.coletar("falha")


class VariasVersoes(unittest.TestCase):
    def coletar(self, problemas):
        feitas = []

        def falsa(configs, raw):
            feitas.append(raw.parent.name)
            if raw.parent.name in problemas:
                raise SystemExit(problemas[raw.parent.name])

        with (mock.patch.object(reproduzir, "collect_checked", falsa),
              mock.patch.object(reproduzir, "check_environment"), contextlib.redirect_stdout(io.StringIO())):
            try:
                reproduzir.coleta("v1", "v2", "v3")
                return feitas, None
            except SystemExit as erro:
                return feitas, erro.code

    def test_uma_falha_nao_impede_as_seguintes(self):
        feitas, erro = self.coletar({"v1": "Reprovadas"})
        self.assertEqual(feitas, ["v1", "v2", "v3"])
        self.assertIn("Coleta incompleta: v1", erro)

    def test_ctrl_c_para_tudo(self):
        self.assertEqual(self.coletar({"v2": 130}), (["v1", "v2"], 130))


class Lotes(unittest.TestCase):
    """collect_all com uma execução falsa no lugar de collect_run."""

    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.configs, self.coletas = Path(temporaria.name) / "configuracoes", Path(temporaria.name) / "coleta"
        for numero in (1, 2, 3):
            shutil.copytree(REPO / "cenarios/v3/configuracoes/run-01", self.configs / f"run-{numero:02d}")
        shutil.copy(REPO / "cenarios/v3/configuracoes/summary.json", self.configs)
        for nome in ("RUN_SPACING_S", "check_environment"):
            troca = mock.patch.object(coletar_dados, nome, 0 if nome.isupper() else mock.Mock())
            troca.start()
            self.addCleanup(troca.stop)

    def coletar(self, ao_coletar=lambda nome: None, lote=2):
        self.feitas, self.sinal_enviado = [], False

        def falsa(config, folder, interval_ms, warmup_s, stop):
            self.tempos = interval_ms, warmup_s
            self.feitas.append(config.name)
            folder.mkdir(parents=True)
            ao_coletar(config.name)
            if self.sinal_enviado and stop.wait(10):  # o programa principal pode demorar a reagir ao sinal
                raise coletar_dados.Interrupted
            (folder / CONFIG_DIGEST).write_text(config_digest(config), encoding="utf-8")

        with mock.patch.object(coletar_dados, "collect_run", falsa), contextlib.redirect_stdout(io.StringIO()):
            coletar_dados.collect_all(self.configs, self.coletas, lote)

    def prontas(self):
        return sorted(pasta.name for pasta in self.coletas.glob("run-*"))

    def test_todas_com_os_tempos_do_resumo(self):
        self.coletar()
        self.assertEqual(self.prontas(), ["run-01", "run-02", "run-03"])
        self.assertEqual(self.tempos, (5000, 120))

    def test_so_as_que_faltam_e_sem_restos(self):
        self.coletar()
        shutil.rmtree(self.coletas / "run-02")
        (self.coletas / "run-02.parcial").mkdir()
        self.coletar()
        self.assertEqual(self.feitas, ["run-02"])
        self.assertEqual(self.prontas(), ["run-01", "run-02", "run-03"])
        self.coletar()
        self.assertEqual(self.feitas, [])

    def test_uma_falha_nao_impede_as_outras(self):
        def falhar(nome):
            if nome == "run-01":
                raise coletar_dados.CollectionError("terminou antes da hora")

        with self.assertRaisesRegex(RunsFailed, "Coleta não concluída: run-01\\."):
            self.coletar(falhar)
        self.assertEqual(self.prontas(), ["run-01.parcial", "run-02", "run-03"])

    def test_tempos_mudaram_entre_as_coletas(self):
        self.coletar()
        shutil.rmtree(self.coletas / "run-02")
        trocar(self.configs / "summary.json", '"warmup_s": 120', '"warmup_s": 60')
        with self.assertRaisesRegex(SystemExit, "mudaram depois da coleta de run-01, run-03"):
            self.coletar()
        self.assertEqual(self.feitas, [])

    def test_ctrl_c_encerra_e_devolve_o_tratamento_do_sinal(self):
        antes = signal.getsignal(signal.SIGINT)

        def interromper(nome):
            time.sleep(0.1)  # o programa principal já está esperando a execução
            self.sinal_enviado = True
            os.kill(os.getpid(), signal.SIGINT)

        with self.assertRaises(SystemExit) as erro:
            self.coletar(interromper, lote=1)
        self.assertEqual(erro.exception.code, 130)
        self.assertEqual((self.feitas, self.prontas()), (["run-01"], ["run-01.parcial"]))
        self.assertIs(signal.getsignal(signal.SIGINT), antes)


PROGRAMA_FALSO = """#!{python}
import signal, sys, time
from pathlib import Path
nome = Path(sys.argv[0]).name
with open("ordem.txt", "a") as ordem:
    print(nome, *sys.argv[1:], file=ordem)
if nome == "{quebrado}":
    sys.exit(1)
try:
    time.sleep(60)
except KeyboardInterrupt:
    with open("ordem.txt", "a") as ordem:
        print("fim", nome, file=ordem)
"""


class UmaExecucao(unittest.TestCase):
    """collect_run com programas falsos, que só registram como foram chamados e esperam o Ctrl+C."""

    def coletar(self, quebrado="", parar=False):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        pasta = Path(temporaria.name)
        config = pasta / "configuracoes/run-01"
        shutil.copytree(REPO / "cenarios/v3/configuracoes/run-01", config)
        shutil.copy(REPO / "cenarios/v3/configuracoes/summary.json", config.parent)
        for nome in ("iot-sim-batch", "iot-gw", "ev-man"):
            programa = pasta / nome
            programa.write_text(PROGRAMA_FALSO.format(python=sys.executable, quebrado=quebrado), encoding="utf-8")
            programa.chmod(0o755)
        self.saida, sinal = pasta / "saida", threading.Event()
        if parar:
            sinal.set()
        with (mock.patch.multiple(coletar_dados, BIN=pasta, SENSORS_START_S=0.5, GATEWAY_SPACING_S=0.5, EXTRA_S=0.5,
                                  run_duration=lambda config: 0), contextlib.redirect_stdout(io.StringIO())):
            coletar_dados.collect_run(config, self.saida, 5000, 0, sinal)

    def linhas(self):
        return (self.saida / "ordem.txt").read_text(encoding="utf-8").splitlines()

    def test_ordem_dos_programas(self):
        self.coletar()
        linhas = self.linhas()
        self.assertEqual([linha.split()[0] for linha in linhas[:4]], ["iot-sim-batch", "iot-gw", "iot-gw", "ev-man"])
        self.assertIn("-i 5000 ", linhas[1])
        self.assertTrue(linhas[1].endswith("-t /gw/run-01-001/") and linhas[2].endswith("-t /gw/run-01-002/"))
        # Os gateways terminam antes dos sensores, para completarem os CSVs; os dois gateways, em qualquer ordem.
        self.assertEqual(linhas[4:6], ["fim iot-gw"] * 2)
        self.assertEqual(linhas[6:], ["fim iot-sim-batch", "fim ev-man"])
        self.assertTrue((self.saida / "t0_ns.txt").read_text(encoding="utf-8").strip().isdigit())

    def test_programa_que_termina_antes_da_hora(self):
        with self.assertRaisesRegex(coletar_dados.CollectionError, "iot-gw terminou antes da hora"):
            self.coletar(quebrado="iot-gw")
        self.assertIn("fim iot-sim-batch", self.linhas())

    def test_interrupcao_encerra_os_programas(self):
        with self.assertRaises(coletar_dados.Interrupted):
            self.coletar(parar=True)


class DatasetPronto(unittest.TestCase):
    def conferir(self, cabecalho=None, situacao="completed"):
        with tempfile.TemporaryDirectory() as nome:
            pasta = Path(nome)
            if cabecalho is not None:
                (pasta / "dataset.csv").write_text(",".join(cabecalho) + "\n", encoding="utf-8")
                (pasta / "execucao.json").write_text(
                    f'{{"executions": [{{"run_id": "run-01-1", "status": "{situacao}"}}]}}', encoding="utf-8")
            reproduzir.check_dataset(pasta, "Refaça.")

    def test_pronto(self):
        self.conferir(FIELDS)

    def test_problemas(self):
        casos = {"não tem um dataset pronto": {}, "formato antigo": {"cabecalho": FIELDS[:-1]},
                 "reprovadas.*run-01-1": {"cabecalho": FIELDS, "situacao": "needs_review"}}
        for mensagem, opcoes in casos.items():
            with self.subTest(mensagem), self.assertRaisesRegex(SystemExit, f"{mensagem}.*Refaça"):
                self.conferir(**opcoes)


if __name__ == "__main__":
    unittest.main()
