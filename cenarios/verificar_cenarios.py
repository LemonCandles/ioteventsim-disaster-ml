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


def check_run(folder):
    """Problemas encontrados em uma execução e as quantidades de sensores e eventos."""
    problems = []

    def unknown(where, content, fields):
        extra = sorted(set(content) - set(fields))
        if extra:
            problems.append(f"{where}: campos desconhecidos {extra}")

    uris, uuids = {}, []
    for path in sorted((folder / "devices").glob("*.json")):
        config = read_json(path)
        unknown(f"devices/{path.name}", config, DeviceConfig.model_fields)
        device = DeviceConfig.from_file(str(path))
        uris[f"coap://{device.server_host}:{device.server_port}/{'/'.join(device.resource_path)}"] = path.stem
        uuids.append(device.uuid)
    try:
        load_configs(str(folder / "devices"))
    except Exception as error:  # qualquer recusa do simulador é um problema da configuração
        problems.append(f"devices: {error}")
    if len(set(uuids)) != len(uuids):
        problems.append("devices: há UUIDs repetidos")

    schedule = read_json(folder / "schedule.json")
    message = io.StringIO()
    try:
        with contextlib.redirect_stdout(message):  # o carregador do simulador imprime o erro e encerra
            load_schedule(str(folder / "schedule.json"))
    except SystemExit:
        problems.append(f"schedule.json: {message.getvalue().strip()}")
    by_device = defaultdict(list)
    for item in schedule:
        unknown("schedule.json", item, ("time_ms", "device", "event"))
        unknown(f"schedule.json, {item['event'].get('event_name')}", item["event"], EventConfig.model_fields)
        if item["device"] not in uris:
            problems.append(f"schedule.json: destino desconhecido {item['device']}")
        by_device[item["device"]].append(item)
    for uri, items in by_device.items():
        items.sort(key=lambda i: i["time_ms"])
        for current, following in zip(items, items[1:]):
            event = current["event"]
            # Um evento novo cancela a volta de um transient, e o sensor nunca retornaria ao estado anterior.
            if (event.get("event_type") == "transient"
                    and current["time_ms"] + 1000 * event_duration(event) > following["time_ms"]):
                problems.append(f"{uris.get(uri, uri)}: {following['event']['event_name']} interrompe "
                                f"{event['event_name']}")

    listed = [uri for path in sorted(folder.glob("devices-*.json")) for uri in read_json(path)["devices"]]
    if sorted(listed) != sorted(uris):
        problems.append("devices-*.json: as listas dos gateways não correspondem aos sensores")
    roles = read_json(folder / "roles.json")
    if set(roles) != set(uris.values()):
        problems.append("roles.json: não corresponde aos sensores")
    for uri, device_id in uris.items():
        events = [item["event"]["event_name"] for item in by_device[uri]]
        problems += [f"{device_id}: {problem}" for problem in role_problems(roles.get(device_id), events)]
    with (folder / "phases.csv").open(encoding="utf-8", newline="") as stream:
        phases = list(csv.DictReader(stream))
    limits = [0.0] + [float(p["end_s"]) for p in phases]
    if [float(p["start_s"]) for p in phases] != limits[:-1]:
        problems.append("phases.csv: fases com lacunas ou sobreposições")
    return problems, len(uris), len(schedule)


def main():
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    folders = sorted(p for p in Path(sys.argv[1]).glob("run-*") if p.is_dir())
    if not folders:
        raise SystemExit(f"Nenhuma execução em {sys.argv[1]}.")
    failed, devices, events = 0, 0, 0
    for folder in folders:
        problems, n_devices, n_events = check_run(folder)
        devices, events, failed = devices + n_devices, events + n_events, failed + bool(problems)
        for problem in problems:
            print(f"{folder.name}: {problem}", file=sys.stderr)
    if failed:
        raise SystemExit(f"{failed} de {len(folders)} execuções com problemas.")
    print(f"Configurações aceitas pelo simulador: {len(folders)} execuções, {devices} sensores e {events} eventos.")


if __name__ == "__main__":
    main()
