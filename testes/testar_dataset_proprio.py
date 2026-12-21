"""Criação e retomada de um dataset próprio: dataset/dataset_proprio.py e as etapas cenario, dataset e avaliar."""

import contextlib
import io
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import reproduzir
from cenarios.ferramentas_cenarios import check_plan, load_plan, read_json
from dataset import dataset_proprio as proprio

REPO = Path(__file__).resolve().parents[1]
RESUMO = {"runs": [{"run": "run-01", "states": ["normal"]}, {"run": "run-02", "states": ["normal", "disaster"]},
                   {"run": "run-03", "states": ["normal", "pre_disaster"]}, {"run": "run-04", "states": ["normal"]}]}


class NaPasta(unittest.TestCase):
    """Cada teste tem uma pasta temporária e não mostra o que os scripts imprimem."""

    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.pasta = Path(temporaria.name)
        self.novo = self.pasta / "novo"
        silencio = contextlib.redirect_stdout(io.StringIO())
        silencio.__enter__()
        self.addCleanup(silencio.__exit__, None, None, None)

    def copiar(self, destino=None, **opcoes):
        destino = destino or self.novo
        proprio.copy_scenario(proprio.PLAN, destino, **opcoes)
        return destino / "disaster-plan.json"

    def mudar_modelo(self):
        modelo = self.novo / "modelos/event-disaster.json"
        modelo.write_text(modelo.read_text(encoding="utf-8") + "\n", encoding="utf-8")


class CopiaDoCenario(NaPasta):
    def test_novo_muda_so_nome_semente_e_repeticoes(self):
        original, copia = read_json(proprio.PLAN), read_json(self.copiar(new=True))
        mudaram = {campo for campo in original if original[campo] != copia[campo]}
        self.assertEqual(mudaram, {"name", "seed", "repetitions", "device_model", "event_models"})
        self.assertEqual((copia["name"], copia["repetitions"]), ("novo", proprio.NEW_REPETITIONS))

    def test_nome_com_virgula_e_aspas(self):
        """O nome da pasta vai para o plano, e a cópia de um plano com esse nome continua sendo um JSON válido."""
        primeiro = self.copiar(self.pasta / 'incêndio, "teste"', new=True)
        self.assertEqual(read_json(primeiro)["name"], 'incêndio, "teste"')
        proprio.copy_scenario(primeiro, self.novo, new=True)
        self.assertEqual(read_json(self.novo / "disaster-plan.json")["name"], "novo")

    def test_copia_usa_os_proprios_modelos_e_e_aceita(self):
        plano = self.copiar(new=True)
        self.mudar_modelo()
        check_plan(plano, proprio.PLAN)
        self.assertEqual(load_plan(plano)["device_model_path"], (self.novo / "modelos/device-model.json").resolve())

    def test_plano_sozinho_usa_os_modelos_do_projeto(self):
        sozinho = self.pasta / "plano.json"
        shutil.copy(proprio.PLAN, sozinho)
        proprio.copy_scenario(sozinho, self.novo)
        self.assertEqual(read_json(self.novo / "modelos/event-disaster.json"),
                         read_json(REPO / "cenarios/modelos/event-disaster.json"))

    def test_erros(self):
        plano = read_json(proprio.PLAN)
        sem_campo, sem_modelo = self.pasta / "sem_campo.json", self.pasta / "sem_modelo.json"
        sem_campo.write_text(json.dumps({k: v for k, v in plano.items() if k != "event_models"}), encoding="utf-8")
        sem_modelo.write_text(json.dumps(plano | {"device_model": "outro.json"}), encoding="utf-8")
        casos = {"Plano não encontrado": self.pasta / "nada.json", "falta o campo 'event_models'": sem_campo,
                 "arquivo não encontrado: outro.json": sem_modelo}
        for mensagem, origem in casos.items():
            with self.subTest(mensagem), self.assertRaisesRegex(SystemExit, mensagem):
                proprio.copy_scenario(origem, self.novo)

    def test_etapa_cenario_nao_sobrescreve(self):
        argumentos = reproduzir.build_parser().parse_args(["cenario", str(self.novo)])
        argumentos.function(argumentos)
        with self.assertRaisesRegex(SystemExit, "já tem um cenário"):
            argumentos.function(argumentos)


class ComGeradorFalso(NaPasta):
    def gerar(self, plan=None, options=(), test=False, resultado=0):
        """Roda generate_scenarios com um gerador falso, que grava quatro execuções ou recusa o plano."""
        def falso(comando, stdout, check, cwd):
            self.comando = list(map(str, comando))
            configs = Path(comando[comando.index("--output") + 1])
            if resultado:
                raise subprocess.CalledProcessError(resultado, comando)
            for execucao in RESUMO["runs"]:
                (configs / execucao["run"]).mkdir(parents=True)
            (configs / "summary.json").write_text(json.dumps(RESUMO), encoding="utf-8")

        self.novo.mkdir(exist_ok=True)
        with mock.patch.object(subprocess, "run", falso):
            proprio.generate_scenarios(self.novo, plan, list(options), test)
        return sorted(pasta.name for pasta in (self.novo / "configuracoes").glob("run-*"))


class GeracaoDosCenarios(ComGeradorFalso):
    def test_pasta_nova_recebe_um_cenario_com_outra_semente(self):
        self.assertEqual(len(self.gerar(options=["--repetitions", "2"])), 4)
        self.assertEqual(self.comando[-2:], ["--repetitions", "2"])
        self.assertNotEqual(read_json(self.novo / "disaster-plan.json")["seed"], read_json(proprio.PLAN)["seed"])

    def test_plano_pedido_e_copiado_sem_mudar_a_semente(self):
        self.gerar(plan=proprio.PLAN)
        self.assertEqual(read_json(self.novo / "disaster-plan.json")["seed"], read_json(proprio.PLAN)["seed"])

    def test_plano_pedido_em_pasta_que_ja_tem_um(self):
        self.copiar()
        with self.assertRaisesRegex(SystemExit, "já tem um disaster-plan.json"):
            self.gerar(plan=proprio.PLAN)

    def test_recusa_tira_a_copia_mas_nunca_o_plano_da_pessoa(self):
        with self.assertRaisesRegex(SystemExit, "Nada foi coletado"):
            self.gerar(resultado=1)
        self.assertFalse((self.novo / "disaster-plan.json").exists())
        plano = self.copiar()
        with self.assertRaisesRegex(SystemExit, "Nada foi coletado"):
            self.gerar(resultado=1)
        self.assertTrue(plano.exists())
        self.assertFalse((self.novo / proprio.OPTIONS_FILE).exists())

    def test_o_teste_usa_so_duas_execucoes_sem_desastre(self):
        self.assertEqual(self.gerar(test=True), ["run-01", "run-03"])

    def test_teste_sem_nenhuma_sequencia_possivel(self):
        with (mock.patch.dict(RESUMO, runs=[{"run": "run-01", "states": ["disaster"]}]),
              self.assertRaisesRegex(SystemExit, "não tem nenhuma")):
            self.gerar(test=True)


class Retomada(ComGeradorFalso):
    OPCOES = ("--repetitions", "2")

    def setUp(self):
        super().setUp()
        self.gerar(plan=proprio.PLAN, options=self.OPCOES)

    def test_mesmas_opcoes_e_cenario(self):
        for plano in (None, proprio.PLAN):
            proprio.check_resume(self.novo, plano, list(self.OPCOES))

    def test_outras_opcoes(self):
        with self.assertRaisesRegex(SystemExit, "outras opções"):
            proprio.check_resume(self.novo, None, ["--repetitions", "3"])

    def test_modelo_editado_depois_de_comecar(self):
        self.mudar_modelo()
        with self.assertRaisesRegex(SystemExit, "O cenário mudou"):
            proprio.check_resume(self.novo, None, list(self.OPCOES))

    def test_outro_plano(self):
        outro = REPO / "cenarios/v3_ineditas/disaster-plan.json"
        with self.assertRaisesRegex(SystemExit, "O cenário mudou"):
            proprio.check_resume(self.novo, outro, list(self.OPCOES))


class Etapas(NaPasta):
    """O que cada comando do reproduzir.py chama, sem simulador."""

    def rodar(self, *comando, **trocas):
        """Executa o comando com as funções citadas em trocas substituídas e devolve as chamadas feitas a elas."""
        with mock.patch.multiple(reproduzir, **{nome: mock.Mock() for nome in trocas}):
            for nome, retorno in trocas.items():
                getattr(reproduzir, nome).side_effect = retorno
            argumentos = reproduzir.build_parser().parse_args(list(map(str, comando)))
            argumentos.function(argumentos)
            return {nome: getattr(reproduzir, nome).call_args_list for nome in trocas}

    def test_instalacao_do_simulador_pode_ser_repetida(self):
        """Sem a opção, o uv recusa um ambiente que já existe, como o de uma instalação interrompida."""
        comandos = [chamada.args for chamada in self.rodar("simulador", run=None)["run"]]
        (ambiente,) = [comando for comando in comandos if comando[:2] == ("uv", "venv")]
        self.assertIn("--allow-existing", ambiente)

    def test_opcoes_do_gerador(self):
        casos = {(): [], ("--repetitions", "2", "--seed", "5"): ["--repetitions", "2", "--seed", "5"],
                 ("--test",): ["--repetitions", "1", "--time-scale", "0.3"],
                 ("--base-port", "20000"): ["--base-port", "20000"]}
        for opcoes, esperado in casos.items():
            with self.subTest(opcoes):
                argumentos = reproduzir.build_parser().parse_args(["dataset", "pasta", *opcoes])
                self.assertEqual(reproduzir.generator_options(argumentos), esperado)

    def test_dataset_gera_coleta_e_organiza(self):
        chamadas = self.rodar("dataset", self.novo, "--batch-size", "3", simulador=None, generate_scenarios=None,
                              collect_checked=None, run_module=None)
        self.assertEqual(chamadas["collect_checked"],
                         [mock.call(self.novo.resolve() / "configuracoes", self.novo.resolve() / "coleta", 3)])
        self.assertEqual(chamadas["run_module"][0].args[0], "dataset.organizar_dados")
        self.assertEqual(len(chamadas["generate_scenarios"]), 1)

    def test_dataset_comecado_so_continua(self):
        self.novo.mkdir()
        (self.novo / proprio.OPTIONS_FILE).write_text("\nresumo\n", encoding="utf-8")
        chamadas = self.rodar("dataset", self.novo, simulador=None, generate_scenarios=None, check_resume=None,
                              collect_checked=None, run_module=None)
        self.assertEqual((len(chamadas["check_resume"]), chamadas["generate_scenarios"]), (1, []))

    def test_cenarios_de_todas_as_versoes(self):
        modulos = [chamada.args[0] for chamada in self.rodar("cenarios", "todas", run_module=None)["run_module"]]
        self.assertEqual(modulos, ["cenarios.v2.gerar_cenarios", *["cenarios.v3.gerar_cenarios"] * 2])
        with self.assertRaisesRegex(SystemExit, "à mão"):
            self.rodar("cenarios", "v1", run_module=None)

    def test_modelos_conferem_os_datasets_e_rodam_em_ordem(self):
        chamadas = self.rodar("modelos", "06", "04", check_version=None, run_with_uv=None)
        self.assertEqual(len(chamadas["check_version"]), 4)
        self.assertEqual([chamada.args[-1].name[:2] for chamada in chamadas["run_with_uv"]], ["04", "06"])

    def test_avaliar_exige_o_dataset_e_os_cenarios(self):
        with self.assertRaisesRegex(SystemExit, "não tem um dataset pronto"):
            self.rodar("avaliar", self.novo, run_with_uv=None)
        with self.assertRaisesRegex(SystemExit, "Falta .*summary.json"):
            self.rodar("avaliar", self.novo, check_dataset=None, run_with_uv=None)


if __name__ == "__main__":
    unittest.main()
