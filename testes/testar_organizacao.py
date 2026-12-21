"""Rótulos, conferências e registros corrompidos de dataset/organizar_dados.py."""

import contextlib
import csv
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from coleta_falsa import ANTES_S, INTERVALO_S, T0_NS, gravar_coleta, segundos, trocar
from dataset import organizar_dados as organizador

REPO = Path(__file__).resolve().parents[1]
CICLO_COMPLETO = REPO / "cenarios/v3/configuracoes/run-06"  # as quatro fases e os quatro papéis


def ler_tabela(caminho):
    with caminho.open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo, delimiter=";"))


def gravar_tabela(caminho, linhas):
    with caminho.open("w", encoding="utf-8", newline="") as arquivo:
        tabela = csv.DictWriter(arquivo, linhas[0], delimiter=";")
        tabela.writeheader()
        tabela.writerows(linhas)


class Rotulos(unittest.TestCase):
    FASES = [{"label": "normal", "start_s": 0, "end_s": 300}, {"label": "disaster", "start_s": 300, "end_s": 600}]

    def fase(self, instante):
        fase = organizador.phase_at(instante, self.FASES)
        return fase and fase["label"]

    def test_fronteira_pertence_a_fase_que_comeca(self):
        self.assertEqual([self.fase(t) for t in (0, 299.999, 300, 599.999)],
                         ["normal", "normal", "disaster", "disaster"])

    def test_fora_do_roteiro_nao_tem_rotulo(self):
        self.assertEqual([self.fase(t) for t in (-0.001, 600)], [None, None])

    def test_evento_transitorio_devolve_o_anterior(self):
        eventos = [(100, float("inf"), "Disaster", "permanent"), (200, 260, "Network failure", "transient")]
        nomes = [organizador.current_event(eventos, t)[0] for t in (99, 100, 200, 259, 260)]
        self.assertEqual(nomes, ["Normal", "Disaster", "Network failure", "Network failure", "Disaster"])

    def test_taxa_de_descarga_usa_leitura_de_60_s_antes(self):
        historico = [(segundos(0), 80.0), (segundos(30), 79.0), (segundos(50), 78.0)]
        self.assertEqual(organizador.battery_rate(historico, segundos(59), 77.0), "")
        self.assertAlmostEqual(organizador.battery_rate(historico, segundos(60), 77.0), 3.0)
        self.assertAlmostEqual(organizador.battery_rate(historico, segundos(90), 76.0), 3.0)


class Coleta(unittest.TestCase):
    """Organiza uma coleta inventada que cumpriu o roteiro, e cópias dela com um defeito."""

    @classmethod
    def setUpClass(cls):
        temporaria = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporaria.cleanup)
        cls.modelo = Path(temporaria.name) / "coleta"
        gravar_coleta(CICLO_COMPLETO, cls.modelo)

    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.coleta = Path(temporaria.name) / "run-06"
        shutil.copytree(self.modelo, self.coleta)
        self.tabela = min((self.coleta / "logs").glob("*.csv"))

    def organizar(self):
        return organizador.organize_run(CICLO_COMPLETO, self.coleta, "teste")

    def reprovadas(self):
        return [nome for nome, passou in self.organizar()[1]["checks"].items() if not passou]

    def editar(self, mudar):
        """Aplica mudar a cada linha de um gateway; a linha sai se mudar devolver False."""
        gravar_tabela(self.tabela, [linha for linha in ler_tabela(self.tabela) if mudar(linha) is not False])

    def sensor(self, papel):
        """URI de um sensor do gateway editado com o papel pedido."""
        do_gateway = {linha["uri"] for linha in ler_tabela(self.tabela)}
        return next(uri for uri, sensor in organizador.load_topology(CICLO_COMPLETO).items()
                    if sensor["role"] == papel and uri in do_gateway)

    def test_coleta_correta_passa_em_todas(self):
        linhas, registro = self.organizar()
        self.assertEqual(self.reprovadas(), [])
        self.assertEqual(registro["status"], "completed")
        self.assertEqual({linha["label"] for linha in linhas}, {"normal", "pre_disaster", "disaster", "post_disaster"})
        self.assertGreaterEqual(min(linha["elapsed_s"] for linha in linhas), 0)
        self.assertEqual(registro["excluded_rows"]["before_t0"],
                         registro["devices"] * ANTES_S // INTERVALO_S)

    def test_horario_sempre_com_microssegundos(self):
        # Um formato só: o pandas deduz o formato da primeira linha e recusa uma consulta enviada num segundo exato.
        linhas, _ = self.organizar()
        self.assertTrue(any(linha["sent_time"] % 10**9 == 0 for linha in linhas))
        for linha in linhas:
            self.assertRegex(linha["timestamp"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{6}\+00:00$")

    def test_sem_resposta_vira_ausencia(self):
        linhas, _ = self.organizar()
        perdidas = [linha for linha in linhas if not linha["available"]]
        self.assertTrue(perdidas)
        for linha in perdidas:
            self.assertEqual([linha[c] for c in ("temperature", "pressure", "battery", "latency_ms", "receipt_time")],
                             [""] * 5)

    def test_resposta_que_cruza_a_fronteira_e_marcada(self):
        fronteira = organizador.load_phases(CICLO_COMPLETO)[1][0]["end_s"]
        ultima = max(int(linha["sent_time"]) for linha in ler_tabela(self.tabela)
                     if int(linha["sent_time"]) < segundos(fronteira))

        def atrasar(linha):
            if int(linha["sent_time"]) == ultima:
                linha["receipt_time"] = segundos(fronteira + 1)

        self.editar(atrasar)
        linhas, _ = self.organizar()
        self.assertEqual([linha["label"] for linha in linhas if linha["crossed_phase"]], ["normal"])

    def test_evento_recusado(self):
        trocar(self.coleta / "evman.log", "2.01 Created", "4.00 Bad Request")
        self.assertEqual(self.reprovadas(), ["events_accepted_2_01"])

    def test_evento_nao_registrado_pelo_sensor(self):
        registro = self.coleta / "batch.log"
        _, resto = registro.read_text(encoding="utf-8").split("\n", 1)
        registro.write_text(resto, encoding="utf-8")
        self.assertIn("events_logged_by_devices", self.reprovadas())

    def test_eventos_atrasados(self):
        (self.coleta / "t0_ns.txt").write_text(f"{T0_NS - 2_000_000_000}\n", encoding="utf-8")
        self.assertIn("events_received_within_1s", self.reprovadas())

    def test_coleta_encerrada_cedo(self):
        for tabela in (self.coleta / "logs").glob("*.csv"):
            self.tabela = tabela
            self.editar(lambda linha: int(linha["sent_time"]) < segundos(700))
        self.assertIn("collection_covers_full_cycle", self.reprovadas())
        self.assertIn("expected_classes", self.reprovadas())

    def test_sensor_que_nunca_respondeu(self):
        controle = self.sensor("control")
        self.editar(lambda linha: linha["uri"] != controle)
        reprovadas = self.reprovadas()
        self.assertIn("all_devices", reprovadas)
        self.assertIn("no_attempt_lost_in_cycle", reprovadas)

    def test_primeira_resposta_so_depois_de_t0(self):
        controle = self.sensor("control")
        self.editar(lambda linha: linha["uri"] != controle or int(linha["sent_time"]) > segundos(30))
        self.assertEqual(self.reprovadas(), ["no_attempt_lost_in_cycle"])

    def test_sensor_sem_energia_que_volta(self):
        uri = next(u for u, s in organizador.load_topology(CICLO_COMPLETO).items() if s["role"] == "energy_failure")
        self.tabela = next(t for t in (self.coleta / "logs").glob("*.csv") if uri in t.read_text(encoding="utf-8"))

        def ressuscitar(linha):
            if linha["uri"] == uri:
                linha.update(error=0, receipt_time=int(linha["sent_time"]) + 50_000_000)

        self.editar(ressuscitar)
        self.assertEqual(self.reprovadas(), ["energy_failure_is_permanent"])

    def test_falha_de_rede_sem_volta(self):
        uri = next(u for u, s in organizador.load_topology(CICLO_COMPLETO).items() if s["role"] == "network_failure")
        self.tabela = next(t for t in (self.coleta / "logs").glob("*.csv") if uri in t.read_text(encoding="utf-8"))
        inicio = min(int(linha["sent_time"]) for linha in ler_tabela(self.tabela)
                     if linha["uri"] == uri and linha["error"] == "1")

        def calar(linha):
            if linha["uri"] == uri and int(linha["sent_time"]) >= inicio:
                linha.update(error=1, receipt_time=-1)

        self.editar(calar)
        self.assertEqual(self.reprovadas(), ["network_failure_is_transient"])

    def test_controle_aquecido_sem_perturbacao(self):
        controle = self.sensor("control")

        def aquecer(linha):
            if linha["uri"] == controle:
                linha["temperature"] = 60

        self.editar(aquecer)
        self.assertEqual(self.reprovadas(), ["controls_stay_normal"])

    def test_registros_ilegiveis_reprovam_so_a_execucao(self):
        defeitos = {
            "t0 ausente": lambda: (self.coleta / "t0_ns.txt").unlink(),
            "t0 inválido": lambda: (self.coleta / "t0_ns.txt").write_text("abc", encoding="utf-8"),
            "log dos sensores ausente": lambda: (self.coleta / "batch.log").unlink(),
            "sem CSV dos gateways": lambda: shutil.rmtree(self.coleta / "logs"),
            "número cortado": lambda: self.editar(lambda linha: linha.update(sent_time="17x")),
            "sensor desconhecido": lambda: self.editar(lambda linha: linha.update(uri="coap://outro/x")),
            "UUID trocado": lambda: self.editar(lambda linha: linha.update(uuid="outro")),
        }
        for nome, estragar in defeitos.items():
            with self.subTest(nome):
                shutil.rmtree(self.coleta)
                shutil.copytree(self.modelo, self.coleta)
                estragar()
                linhas, registro = self.organizar()
                self.assertEqual((linhas, registro["status"]), ([], "needs_review"))
                self.assertEqual(registro["checks"], {"readable_records": False})
                self.assertTrue(registro["check_details"]["error"])


class Versao(unittest.TestCase):
    """Organiza uma pasta com mais de uma execução, como a etapa organizar."""

    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.configs, self.coletas = self.pasta / "configuracoes", self.pasta / "coleta"
        self.configs.mkdir()
        shutil.copy(REPO / "cenarios/v3/configuracoes/summary.json", self.configs)
        for nome in ("run-01", "run-06"):
            shutil.copytree(REPO / "cenarios/v3/configuracoes" / nome, self.configs / nome)
            gravar_coleta(self.configs / nome, self.coletas / nome)

    def organizar(self):
        with contextlib.redirect_stdout(io.StringIO()):
            aprovada = organizador.organize_all(self.configs, self.coletas, self.pasta)
        return aprovada, json.loads((self.pasta / "execucao.json").read_text(encoding="utf-8"))

    def test_todas_aprovadas(self):
        aprovada, registro = self.organizar()
        self.assertTrue(aprovada)
        with (self.pasta / "dataset.csv").open(encoding="utf-8", newline="") as arquivo:
            linhas = list(csv.DictReader(arquivo))
        self.assertEqual(list(linhas[0]), organizador.FIELDS)
        self.assertEqual(len(linhas), registro["row_count"])

    def test_uma_ilegivel_nao_impede_as_outras(self):
        (self.coletas / "run-01/t0_ns.txt").unlink()
        aprovada, registro = self.organizar()
        self.assertFalse(aprovada)
        self.assertEqual([e["status"] for e in registro["executions"]], ["needs_review", "completed"])
        self.assertGreater(registro["row_count"], 0)

    def test_configuracao_mudou_depois_da_coleta(self):
        trocar(self.configs / "run-01/phases.csv", "720", "690")
        with self.assertRaisesRegex(SystemExit, "mudaram depois da coleta de run-01\\."):
            self.organizar()

    def test_tempos_da_coleta_mudaram(self):
        for campo, antes in (("request_interval_ms", 5000), ("warmup_s", 120)):
            with self.subTest(campo):
                trocar(self.configs / "summary.json", f'"{campo}": {antes}', f'"{campo}": 60')
                with self.assertRaisesRegex(SystemExit, "mudaram depois da coleta de run-01, run-06"):
                    self.organizar()
                trocar(self.configs / "summary.json", f'"{campo}": 60', f'"{campo}": {antes}')
        self.assertTrue(self.organizar()[0])

    def test_falta_uma_coleta(self):
        shutil.rmtree(self.coletas / "run-01")
        with self.assertRaisesRegex(SystemExit, "Faltam coletas.*run-01"):
            self.organizar()


if __name__ == "__main__":
    unittest.main()
