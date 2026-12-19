"""Registros brutos inventados para uma configuração, no formato gravado por dataset/coletar_dados.py.

Servem para testar a organização sem o simulador. Os sensores respondem a cada 5 s, com medições constantes, e só deixam
de responder nas falhas que estão na agenda. Uma coleta assim passa em todas as conferências; cada teste estraga uma
parte dela.
"""

import csv
from datetime import datetime
from pathlib import Path

from dataset.coletar_dados import CONFIG_DIGEST, config_digest
from dataset.organizar_dados import load_phases, load_schedule, load_topology

T0_NS = 1_800_000_000_000_000_000
INTERVALO_S = 5
ANTES_S, DEPOIS_S = 20, 15  # consultas antes de t0 e depois do fim do roteiro, como em uma coleta real
RESPOSTA_S = 0.05
COLUNAS = ["uuid", "message_id", "sent_time", "receipt_time", "timestamp", "uri", "longitude", "latitude",
           "temperature", "pressure", "battery", "error"]


def segundos(valor, t0_ns=T0_NS):
    """Instante em nanossegundos de um tempo contado a partir de t0."""
    return t0_ns + round(valor * 1e9)


def sem_resposta(eventos, instante):
    """O sensor está em uma falha energética (para sempre) ou de rede (enquanto ela durar)?"""
    return any(inicio <= instante < fim for inicio, fim, nome, _ in eventos if nome.endswith("failure"))


def gravar_coleta(config, pasta, t0_ns=T0_NS):
    """Grava em pasta os registros de uma coleta que cumpriu o roteiro de config."""
    config, pasta = Path(config), Path(pasta)
    (pasta / "logs").mkdir(parents=True)
    sensores = load_topology(config)
    agenda, eventos = load_schedule(config)
    fim = load_phases(config)[1][-1]["end_s"]

    for gateway in sorted({sensor["gateway_id"] for sensor in sensores.values()}):
        falhas = []
        with (pasta / "logs" / f"{gateway}-19700101-000000.csv").open("w", encoding="utf-8", newline="") as arquivo:
            tabela = csv.DictWriter(arquivo, COLUNAS, delimiter=";")
            tabela.writeheader()
            for ordem, (uri, sensor) in enumerate(sensores.items()):
                if sensor["gateway_id"] != gateway:
                    continue
                for numero in range(1, int((ANTES_S + fim + DEPOIS_S) / INTERVALO_S) + 1):
                    envio = -ANTES_S + ordem / 10 + (numero - 1) * INTERVALO_S
                    linha = {"uuid": sensor["uuid"], "message_id": numero, "sent_time": segundos(envio, t0_ns),
                             "uri": uri, "longitude": 0, "latitude": 0, "timestamp": 0}
                    if sem_resposta(eventos[uri], envio):
                        linha |= {"receipt_time": -1, "temperature": 0, "pressure": 0, "battery": 0, "error": 1}
                        falhas.append(f"Timeout requesting {uri}")
                    else:
                        linha |= {"receipt_time": segundos(envio + RESPOSTA_S, t0_ns), "error": 0, "pressure": 1010,
                                  "temperature": sum(sensor["temperature_range"]) / 2, "battery": 80 - envio / 600}
                    tabela.writerow(linha)
        (pasta / f"{gateway}.log").write_text("\n".join(falhas), encoding="utf-8")

    (pasta / "t0_ns.txt").write_text(f"{t0_ns}\n", encoding="utf-8")
    (pasta / CONFIG_DIGEST).write_text(f"{config_digest(config)}\n", encoding="utf-8")
    (pasta / "evman.log").write_text("".join(f"Sent event to {item['device']}: 2.01 Created\n" for item in agenda),
                                     encoding="utf-8")
    with (pasta / "batch.log").open("w", encoding="utf-8") as arquivo:
        for item in agenda:
            hora = datetime.fromtimestamp(t0_ns / 1e9 + item["time_ms"] / 1000 + 0.1)
            arquivo.write(f"{hora:%Y-%m-%d %H:%M:%S},{hora.microsecond // 1000:03d} [sensor] INFO Received Event Mode "
                          f"Trigger: event_name='{item['event']['event_name']}'\n")


def trocar(arquivo, antes, depois, vezes=1):
    """Troca um texto em um registro, conferindo que ele estava lá."""
    texto = arquivo.read_text(encoding="utf-8")
    if antes not in texto:
        raise ValueError(f"{antes!r} não está em {arquivo}")
    arquivo.write_text(texto.replace(antes, depois, vezes), encoding="utf-8")
