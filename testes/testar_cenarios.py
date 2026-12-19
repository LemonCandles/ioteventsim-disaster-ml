"""Geração dos cenários: mesmo sorteio das configurações versionadas, conferência do plano e papéis dos sensores."""

import copy
import json
import random
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from cenarios import ferramentas_cenarios as ferramentas
from cenarios.v2 import gerar_cenarios as gerador_v2
from cenarios.v3 import gerar_cenarios as gerador_v3

CENARIOS = Path(__file__).resolve().parents[1] / "cenarios"


def gravar_sensor(model_path, model, config, destino):
    """Grava o que foi sorteado, sem passar pelo generate-config.sh do simulador."""
    destino.write_text(json.dumps(config), encoding="utf-8")


def conteudo(pasta):
    """Arquivos de uma execução: os JSONs pelo valor, e a tabela de fases pelo texto."""
    return {str(arquivo.relative_to(pasta)): (ferramentas.read_json(arquivo) if arquivo.suffix == ".json"
                                              else arquivo.read_text(encoding="utf-8"))
            for arquivo in pasta.rglob("*") if arquivo.is_file()}


class Reproducao(unittest.TestCase):
    """A mesma semente produz as configurações que estão no repositório, execução por execução."""

    def conferir(self, versao, gerar):
        pasta = CENARIOS / versao
        plano = ferramentas.load_plan(pasta / "disaster-plan.json")
        resumo = ferramentas.read_json(pasta / "configuracoes/summary.json")
        self.assertEqual(resumo["base_seed"], plano["seed"])
        with tempfile.TemporaryDirectory() as nome, mock.patch.object(ferramentas, "write_device", gravar_sensor):
            for numero, esperado in enumerate(resumo["runs"], 1):
                with self.subTest(execucao=esperado["run"]):
                    execucao, *dados, sorteado = gerar(plano, numero, esperado)
                    self.assertEqual(json.loads(json.dumps(sorteado)), esperado)
                    ferramentas.write_run(Path(nome), execucao, plano, *dados)
                    self.assertEqual(conteudo(Path(nome) / execucao), conteudo(pasta / "configuracoes" / execucao))

    def test_v2(self):
        self.conferir("v2", lambda plano, numero, e: gerador_v2.generate_run(
            plano, numero, e["seed"], e["with_disaster"], 1, plano["base_port"]))

    def test_v3_e_ineditas(self):
        for versao in ("v3", "v3_ineditas"):
            self.conferir(versao, lambda plano, numero, e: gerador_v3.generate_run(
                plano, numero, e["seed"], e["composition"], e["repetition"], 1, plano["base_port"]))

    def test_ineditas_nao_repetem_execucoes_da_v3(self):
        sementes = [{e["seed"] for e in ferramentas.read_json(CENARIOS / v / "configuracoes/summary.json")["runs"]}
                    for v in ("v3", "v3_ineditas")]
        self.assertFalse(sementes[0] & sementes[1])


class RegrasDaV3(unittest.TestCase):
    """Regras do sorteio que valem para qualquer semente, e não só para as execuções versionadas."""

    @classmethod
    def setUpClass(cls):
        cls.plano = ferramentas.load_plan(CENARIOS / "v3/disaster-plan.json")

    def falhas(self, papel, fases):
        """Falhas sorteadas com 200 sementes para um sensor com o papel pedido."""
        return [gerador_v3.failure_events(random.Random(semente), self.plano, fases, papel, int)
                for semente in range(200)]

    def test_falha_so_depois_de_uma_transicao_longa(self):
        """Um evento novo cancelaria a transição em andamento. Até 45 s, ela já terminou quando a falha pode ocorrer."""
        for transicao in (46, 100, 160):
            fases = [("normal", 0, 300, 0), ("disaster", 300, 660, transicao)]
            for papel in ("energy_failure", "network_failure"):
                with self.subTest(papel=papel, transicao=transicao):
                    instantes = [falhas[0][1] for falhas in self.falhas(papel, fases)]
                    self.assertGreaterEqual(min(instantes), 300 + transicao + ferramentas.TRANSITION_MARGIN_S)

    def test_falha_de_rede_termina_a_tempo_da_volta(self):
        ultima = [("normal", 0, 300, 0), ("disaster", 300, 540, 30)]
        seguida = [*ultima, ("post_disaster", 540, 800, 60)]
        for fases, folga in ((ultima, ferramentas.NETWORK_RETURN_S), (seguida, gerador_v3.PHASE_END_MARGIN_S)):
            fins = [inicio + evento["transient_event_duration_s"]
                    for ((_, inicio, evento),) in self.falhas("network_failure", fases)]
            self.assertLessEqual(max(fins), 540 - folga)

    def test_falha_energetica_so_uma_vez_e_a_de_rede_em_cada_desastre(self):
        fases = [("disaster", 0, 300, 0), ("post_disaster", 300, 600, 60), ("disaster", 600, 900, 30)]
        self.assertEqual({len(falhas) for falhas in self.falhas("energy_failure", fases)}, {1})
        self.assertEqual({len(falhas) for falhas in self.falhas("network_failure", fases)}, {2})

    def test_carga_inicial_cobre_o_consumo_com_reserva(self):
        # 12 consultas por minuto, sem repouso: 12 p.p./min, por 300 s de fase e 150 s de aquecimento, dão 90 p.p.
        consumo = {"battery_idle_discharge": 0, "battery_transmit_discharge": 1}
        fases = [("disaster", 0, 300, 0)]
        self.assertAlmostEqual(gerador_v3.expected_discharge(self.plano, fases, [consumo], int), 90)
        cargas = []
        for semente in range(200):
            sensor = {"battery_charge": 60.0}
            gerador_v3.ensure_charge(random.Random(semente), self.plano, sensor, fases, [consumo], "run-01", int)
            cargas.append(sensor["battery_charge"])
        self.assertGreaterEqual(min(cargas), 95)  # o consumo e a reserva de 5 p.p.
        self.assertLess(min(cargas), 95.5)
        with self.assertRaisesRegex(SystemExit, "Encurte as fases"):
            gerador_v3.ensure_charge(random.Random(0), self.plano, {"battery_charge": 60.0},
                                     [("disaster", 0, 360, 0)], [consumo], "run-01", int)


class Plano(unittest.TestCase):
    """Cada erro de escrita em um plano é explicado antes da coleta."""

    @classmethod
    def setUpClass(cls):
        cls.modelo = ferramentas.read_json(CENARIOS / "v3/disaster-plan.json")

    def problemas(self, mudar):
        plano = copy.deepcopy(self.modelo)
        mudar(plano)
        return "\n".join(ferramentas.plan_problems(plano, self.modelo))

    def test_planos_do_repositorio(self):
        for versao in ("v3", "v3_ineditas"):
            plano = ferramentas.read_json(CENARIOS / versao / "disaster-plan.json")
            self.assertEqual(ferramentas.plan_problems(plano, self.modelo), [])

    def test_erros(self):
        def renomear(plano):
            plano["repetition"] = plano.pop("repetitions")

        casos = {
            "seria repetitions": renomear,
            "topology: deveria ser um objeto": lambda p: p.update(topology=3),
            "a faixa está invertida": lambda p: p["phase_duration_range_s"].update(normal=[360, 240]),
            "deveria ser uma faixa": lambda p: p["phase_duration_range_s"].update(normal=300),
            "porcentagem de 0 a 100": lambda p: p["failures"]["energy"].update(probability=150),
            "fase desconhecida 'flood'": lambda p: p["compositions"].update(nova=["normal", "flood"]),
            "sem repetir a mesma": lambda p: p["compositions"].update(nova=["normal", "normal"]),
            "planned_runs.outra: não está em compositions": lambda p: p["planned_runs"].update(outra=[]),
            "default_transitions.disaster": lambda p: p["default_transitions"].update(disaster="rapida"),
            "pelo menos 1": lambda p: p.update(repetitions=0),
            "um ou dois gateways": lambda p: p["topology"].update(gateways=p["topology"]["gateways"] * 2),
            "para sobrar um controle": lambda p: p["topology"].update(min_affected_devices=50),
            "as falhas não cabem no desastre": lambda p: p["phase_duration_range_s"].update(disaster=[60, 90]),
        }
        for mensagem, mudar in casos.items():
            with self.subTest(mensagem):
                self.assertIn(mensagem, self.problemas(mudar))

    def test_json_com_erro_diz_a_linha(self):
        with tempfile.TemporaryDirectory() as nome:
            arquivo = Path(nome) / "plano.json"
            arquivo.write_text('{\n  "seed": 1\n  "name": "x"\n}', encoding="utf-8")
            with self.assertRaisesRegex(SystemExit, "linha 3"):
                ferramentas.read_json(arquivo)


class Papeis(unittest.TestCase):
    def test_eventos_de_cada_papel(self):
        casos = {
            ("control", ()): True,
            ("control", ("Benign heating",)): True,
            ("control", ("Disaster",)): False,
            ("degradation", ("Pre-disaster", "Disaster")): True,
            ("degradation", ("Disaster", "Energy failure")): False,
            ("energy_failure", ("Disaster", "Energy failure")): True,
            ("energy_failure", ("Disaster",)): False,
            ("energy_failure", ("Energy failure", "Post-disaster")): False,
            ("network_failure", ("Disaster", "Network failure", "Post-disaster")): True,
            ("network_failure", ("Network failure", "Network failure")): False,
        }
        for (papel, eventos), certo in casos.items():
            with self.subTest(papel=papel, eventos=eventos):
                self.assertEqual(not list(ferramentas.role_problems(papel, list(eventos))), certo)


if __name__ == "__main__":
    unittest.main()
