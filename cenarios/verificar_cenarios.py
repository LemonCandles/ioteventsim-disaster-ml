"""Confere configurações geradas com os carregadores do próprio IoTEventSim, antes da coleta.

Uso: iot-sim-main/.venv/bin/python cenarios/verificar_cenarios.py CONFIGS
  CONFIGS  pasta com as execuções (run-01, run-02, ...), como cenarios/v3/configuracoes

Os carregadores conferem tipos, portas repetidas e a soma das probabilidades, mas ignoram um campo com nome errado.
Por isso, os nomes também são comparados com os campos dos modelos. A última parte confere regras do projeto: o papel de
cada sensor precisa combinar com os eventos que ele recebe.
"""

import contextlib
import csv
import io
import sys
from collections import defaultdict
from pathlib import Path

from iot_sim.batch import load_configs
from iot_sim.evman import load_schedule
from iot_sim.model import DeviceConfig, EventConfig

from ferramentas_cenarios import event_duration, read_json, role_problems


def unknown_fields(where, content, fields):
    """Campos que o simulador ignoraria em silêncio."""
    extra = sorted(set(content) - set(fields))
    if extra:
        yield f"{where}: campos desconhecidos {extra}"


def check_devices(folder):
    """Problemas dos sensores e o nome de cada um, pela URI, ou None se o simulador não conseguir ler algum."""
    problems, uris, uuids = [], {}, []
    for path in sorted((folder / "devices").glob("*.json")):
        problems += unknown_fields(f"devices/{path.name}", read_json(path), DeviceConfig.model_fields)
        try:
            device = DeviceConfig.from_file(str(path))
        except ValueError as error:  # inclui a recusa de um campo ausente ou com o tipo errado
            return [*problems, f"devices/{path.name}: {' '.join(str(error).split())}"], None
        uris[f"coap://{device.server_host}:{device.server_port}/{'/'.join(device.resource_path)}"] = path.stem
        uuids.append(device.uuid)
    try:
        load_configs(str(folder / "devices"))
    except Exception as error:  # qualquer recusa do simulador é um problema da configuração
        problems.append(f"devices: {error}")
    if len(set(uuids)) != len(uuids):
        problems.append("devices: há UUIDs repetidos")
    return problems, uris


def cut_transients(events):
    """Pares de eventos seguidos de um sensor em que o segundo chega antes de o primeiro, transient, terminar.

    Um evento novo cancela a volta de um transient, e o sensor nunca retornaria ao estado anterior.
    """
    ordered = sorted(events, key=lambda item: item["time_ms"])
    for current, following in zip(ordered, ordered[1:]):
        event = current["event"]
        if (event.get("event_type") == "transient"
                and current["time_ms"] + 1000 * event_duration(event) > following["time_ms"]):
            yield event["event_name"], following["event"]["event_name"]


def check_schedule(folder, uris):
    """Problemas do agendamento e os eventos de cada sensor, pela URI, ou None se não der para usá-lo."""
    problems, events_of, message = [], defaultdict(list), io.StringIO()
    try:
        with contextlib.redirect_stdout(message):  # o carregador do simulador imprime o erro e encerra
            load_schedule(str(folder / "schedule.json"))
    except SystemExit:
        return [f"schedule.json: {' '.join(message.getvalue().split())}"], None
    schedule = read_json(folder / "schedule.json")
    # O carregador aceita os dois casos: o primeiro só falharia na coleta, e o nome é usado pelo projeto.
    if not all(isinstance(item["time_ms"], (int, float)) and item["event"].get("event_name") for item in schedule):
        return ["schedule.json: há um evento sem event_name ou com time_ms que não é um número"], None
    for item in schedule:
        problems += unknown_fields("schedule.json", item, ("time_ms", "device", "event"))
        problems += unknown_fields(f"schedule.json, {item['event']['event_name']}", item["event"],
                                   EventConfig.model_fields)
        if item["device"] not in uris:
            problems.append(f"schedule.json: destino desconhecido {item['device']}")
        events_of[item["device"]].append(item)
    for uri, events in events_of.items():
        problems += [f"{uris.get(uri, uri)}: {following} interrompe {name}"
                     for name, following in cut_transients(events)]
    return problems, events_of


def check_project_rules(folder, uris, events_of):
    """Problemas das listas dos gateways, dos papéis e da tabela de fases, que são deste projeto."""
    listed = [uri for path in sorted(folder.glob("devices-*.json")) for uri in read_json(path)["devices"]]
    if sorted(listed) != sorted(uris):
        yield "devices-*.json: as listas dos gateways não correspondem aos sensores"
    roles = read_json(folder / "roles.json")
    if set(roles) != set(uris.values()):
        yield "roles.json: não corresponde aos sensores"
    for uri, device_id in uris.items():
        events = [item["event"]["event_name"] for item in sorted(events_of[uri], key=lambda item: item["time_ms"])]
        for problem in role_problems(roles.get(device_id), events):
            yield f"{device_id}: {problem}"
    with (folder / "phases.csv").open(encoding="utf-8", newline="") as stream:
        phases = list(csv.DictReader(stream))
    limits = [0.0] + [float(phase["end_s"]) for phase in phases]
    if [float(phase["start_s"]) for phase in phases] != limits[:-1]:
        yield "phases.csv: fases com lacunas ou sobreposições"


def check_config(folder):
    """Problemas encontrados na configuração de uma execução e as quantidades de sensores e eventos."""
    problems, uris = check_devices(folder)
    if uris is None:  # sem os sensores, o resto só repetiria o mesmo problema
        return problems, 0, 0
    schedule_problems, events_of = check_schedule(folder, uris)
    if events_of is None:
        return problems + schedule_problems, len(uris), 0
    problems += [*schedule_problems, *check_project_rules(folder, uris, events_of)]
    return problems, len(uris), sum(map(len, events_of.values()))


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    folders = sorted(p for p in Path(sys.argv[1]).glob("run-*") if p.is_dir())
    if not folders:
        raise SystemExit(f"Nenhuma execução em {sys.argv[1]}.")
    failed, devices, events = 0, 0, 0
    for folder in folders:
        problems, n_devices, n_events = check_config(folder)
        devices, events, failed = devices + n_devices, events + n_events, failed + bool(problems)
        for problem in problems:
            print(f"{folder.name}: {problem}", file=sys.stderr)
    if failed:
        raise SystemExit(f"{failed} de {len(folders)} execuções com problemas.")
    print(f"Configurações aceitas pelo simulador: {len(folders)} execuções, {devices} sensores e {events} eventos.")


if __name__ == "__main__":
    main()
