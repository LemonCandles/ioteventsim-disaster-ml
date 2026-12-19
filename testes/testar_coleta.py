"""Conferência e nova coleta das execuções reprovadas (reproduzir.py), com uma coleta falsa no lugar do simulador."""

import contextlib
import io
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import reproduzir
from coleta_falsa import T0_NS, gravar_coleta, trocar
from dataset.coletar_dados import RunsFailed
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
