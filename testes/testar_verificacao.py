"""Conferência das configurações com os carregadores do simulador (cenarios/verificar_cenarios.py).

O script roda com o Python do simulador. Sem ele instalado, estes testes são pulados.
"""

import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
PYTHON = REPO / "iot-sim-main/.venv/bin/python"
ORIGEM = REPO / "cenarios/v3/configuracoes/run-06"  # as quatro fases e os quatro papéis


def mudar_json(caminho, mudar):
    conteudo = json.loads(caminho.read_text(encoding="utf-8"))
    mudar(conteudo)
    caminho.write_text(json.dumps(conteudo), encoding="utf-8")


def primeiro(agenda, nome):
    """Primeiro evento da agenda com este nome."""
    return next(item for item in agenda if item["event"]["event_name"] == nome)


def campo_errado_no_sensor(pasta):
    mudar_json(min((pasta / "devices").glob("*.json")), lambda sensor: sensor.update(drop_percent=3))


def uuid_repetido(pasta):
    um, outro = sorted((pasta / "devices").glob("*.json"))[:2]
    uuid = json.loads(um.read_text(encoding="utf-8"))["uuid"]
    mudar_json(outro, lambda sensor: sensor.update(uuid=uuid))


def porta_repetida(pasta):
    um, outro = sorted((pasta / "devices").glob("*.json"))[:2]
    porta = json.loads(um.read_text(encoding="utf-8"))["server_port"]
    mudar_json(outro, lambda sensor: sensor.update(server_port=porta))


def valor_invalido_no_sensor(pasta):
    mudar_json(min((pasta / "devices").glob("*.json")), lambda sensor: sensor.update(drop_percentage="muito"))


def na_agenda(mudar):
    return lambda pasta: mudar_json(pasta / "schedule.json", mudar)


def evento_durante_a_falha(agenda):
    falha = primeiro(agenda, "Network failure")
    evento = primeiro(agenda, "Disaster")["event"]
    agenda.append({"time_ms": falha["time_ms"] + 1000, "device": falha["device"], "event": evento})


def sensor_sem_gateway(pasta):
    mudar_json(pasta / "devices-01.json", lambda lista: lista["devices"].pop())


def papel_trocado(pasta):
    def trocar(papeis):
        papeis[next(nome for nome, papel in papeis.items() if papel == "energy_failure")] = "control"
    mudar_json(pasta / "roles.json", trocar)


def papel_faltando(pasta):
    mudar_json(pasta / "roles.json", lambda papeis: papeis.popitem())


def fases_com_lacuna(pasta):
    linhas = (pasta / "phases.csv").read_text(encoding="utf-8").splitlines()
    rotulo, _, resto = linhas[2].split(",", 2)
    linhas[2] = f"{rotulo},1,{resto}"
    (pasta / "phases.csv").write_text("\n".join(linhas) + "\n", encoding="utf-8")


DEFEITOS = {
    "campos desconhecidos ['drop_percent']": campo_errado_no_sensor,
    "há UUIDs repetidos": uuid_repetido,
    "duplicate server_port": porta_repetida,
    "drop_percentage": valor_invalido_no_sensor,
    "campos desconhecidos ['time']": na_agenda(lambda agenda: agenda[0].update(time=3)),
    "campos desconhecidos ['drop_percent', 'event_kind']":
        na_agenda(lambda agenda: agenda[0]["event"].update(event_kind="x", drop_percent=1)),
    "há um evento sem event_name": na_agenda(lambda agenda: agenda[0]["event"].pop("event_name")),
    "time_ms que não é um número": na_agenda(lambda agenda: agenda[0].update(time_ms="cedo")),
    "Invalid event data": na_agenda(lambda agenda: agenda[0].pop("device")),
    "destino desconhecido coap://outro/x": na_agenda(lambda agenda: agenda[0].update(device="coap://outro/x")),
    "Disaster interrompe Network failure": na_agenda(evento_durante_a_falha),
    "as listas dos gateways não correspondem": sensor_sem_gateway,
    "é controle e recebe": papel_trocado,
    "roles.json: não corresponde": papel_faltando,
    "lacunas ou sobreposições": fases_com_lacuna,
}


@unittest.skipUnless(PYTHON.exists(), "o simulador não está instalado")
class Verificacao(unittest.TestCase):
    """Uma execução correta e cópias dela, cada uma com um defeito."""

    @classmethod
    def setUpClass(cls):
        temporaria = tempfile.TemporaryDirectory()
        cls.addClassCleanup(temporaria.cleanup)
        cls.pasta = Path(temporaria.name)
        shutil.copytree(ORIGEM, cls.pasta / "boas/run-01")
        for numero, estragar in enumerate(DEFEITOS.values(), 1):
            copia = cls.pasta / f"estragadas/run-{numero:02d}"
            shutil.copytree(ORIGEM, copia)
            estragar(copia)

    def verificar(self, nome):
        return subprocess.run([PYTHON, REPO / "cenarios/verificar_cenarios.py", self.pasta / nome],
                              capture_output=True, text=True, env={})

    def test_configuracao_correta(self):
        resultado = self.verificar("boas")
        self.assertEqual(resultado.returncode, 0, resultado.stderr)
        self.assertIn("1 execuções", resultado.stdout)

    def test_cada_defeito_e_apontado(self):
        resultado = self.verificar("estragadas")
        self.assertEqual(resultado.returncode, 1)
        linhas = resultado.stderr.splitlines()
        self.assertIn(f"{len(DEFEITOS)} de {len(DEFEITOS)} execuções com problemas", linhas[-1])
        for numero, mensagem in enumerate(DEFEITOS, 1):
            with self.subTest(mensagem):
                desta = [linha for linha in linhas if linha.startswith(f"run-{numero:02d}: ")]
                self.assertTrue(any(mensagem in linha for linha in desta), desta)

    def test_pasta_vazia(self):
        self.assertIn("Nenhuma execução", self.verificar("nada").stderr)


if __name__ == "__main__":
    unittest.main()
