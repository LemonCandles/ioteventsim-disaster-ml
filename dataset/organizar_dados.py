"""Organiza os registros brutos das coletas em um CSV rotulado.

Para cada execução, lê os CSVs dos gateways, o instante inicial (t0) e os logs, trata as limitações conhecidas da
exportação do gateway, atribui os rótulos pela tabela de fases e confere se o roteiro foi cumprido. As regras estão em
referencias/documentacao.md, seções 6 e 7.4. Nenhuma simulação é executada aqui.

Uso, na raiz do repositório:
    python3 -m dataset.organizar_dados v3        # cenarios/v3/configuracoes + dataset/v3/coleta -> dataset/v3
    python3 -m dataset.organizar_dados --configs CONFIGS --raw RAW --output PASTA   # outra coleta
"""

import argparse
import csv
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from cenarios.ferramentas_cenarios import event_duration
from dataset.coletar_dados import REPO, check_same_configs, read_json

VERSIONS = ("v1", "v2", "v3", "v3_ineditas")
DROP_WINDOW = 12  # tentativas usadas na taxa empírica de falhas
BATTERY_WINDOW_S = 60  # distância mínima entre leituras usadas na taxa de descarga
GATEWAY_TIMEOUT_S = 15  # DEVICE_TIMEOUT do iot-gw (iot-sim-main/src/iot_sim/gw.py)
BATTERY_CYCLE_S = 70  # o simulador desconta o repouso a cada 60 s: depois disso, a falha energética já esgotou o sensor
EVENT_MARGIN_S = 5  # folga para um evento de rede começar ou terminar de valer
HEATING_MARGIN_S = 10  # folga depois de um aquecimento benigno
MIN_CONTROL_AVAILABILITY = 0.85
FIELDS = [
    "timestamp", "run_id", "device_id", "gateway_id", "latitude", "longitude",
    "temperature", "pressure", "battery", "battery_rate_pp_min", "latency_ms", "drop_rate", "drop_window_n",
    "available", "error", "event_type", "event_name", "device_role", "scenario_id", "label",
    "elapsed_s", "sent_time", "receipt_time", "message_id", "in_transition", "crossed_phase",
]
# Código de erro gravado pelo iot-gw: 0 = resposta válida, 1 = sem resposta (timeout ou 5.03),
# 2 = consulta pulada porque a anterior ainda estava pendente.
VALID, NO_RESPONSE, SKIPPED = 0, 1, 2
# Evento que leva a cada fase, para os sensores que já são ligados nela.
PHASE_EVENTS = {"pre_disaster": "Pre-disaster", "disaster": "Disaster", "post_disaster": "Post-disaster"}
# O que pode acontecer ao ler um registro incompleto ou corrompido. Outros erros são defeitos deste script e param tudo.
UNREADABLE = (OSError, ValueError, KeyError, TypeError, IndexError)


@dataclass
class Plan:
    """O roteiro de uma execução, lido das configurações."""

    phases_path: Path
    phases: list
    topology: dict  # sensores, pela URI
    schedule: list  # eventos, em ordem de envio
    events_by_uri: dict  # intervalos em que cada evento vale, em segundos desde t0


@dataclass
class Records:
    """Os registros brutos de uma coleta."""

    t0_ns: int
    gateway_files: list
    rows: list  # linhas dos CSVs dos gateways, por sensor e número da tentativa
    accepted: Counter  # eventos aceitos, por URI
    send_failures: list
    other_messages: Counter
    received: list  # (segundos desde t0, nome) de cada evento registrado pelos sensores
    depletions: int
    failures_by_type: Counter
    failures_by_uri: dict


def relative(path):
    """Caminho relativo ao repositório, quando está dentro dele."""
    return str(path.relative_to(REPO) if path.is_relative_to(REPO) else path)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_phases(config):
    """Tabela de fases da execução: caminho e linhas do phases.csv."""
    path = config / "phases.csv"
    with path.open(encoding="utf-8", newline="") as stream:
        phases = list(csv.DictReader(stream))
    for phase in phases:
        for key in ("start_s", "end_s", "transition_duration_s"):
            phase[key] = float(phase[key])
    if phases[0]["start_s"] != 0:
        raise ValueError(f"{path}: a primeira fase deve começar em 0.")
    for previous, current in zip(phases, phases[1:]):
        if current["start_s"] != previous["end_s"]:
            raise ValueError(f"{path}: fases com lacunas ou sobreposições.")
    return path, phases


def phase_at(time_s, phases):
    for phase in phases:
        if phase["start_s"] <= time_s < phase["end_s"]:
            return phase
    return None


def load_topology(config):
    """Associa cada URI ao arquivo do sensor, à configuração, ao gateway e ao papel."""
    roles = read_json(config / "roles.json")
    devices = {}
    for path in sorted((config / "devices").glob("*.json")):
        cfg = read_json(path)
        uri = f'coap://{cfg["server_host"]}:{cfg["server_port"]}/{"/".join(cfg["resource_path"])}'
        devices[uri] = {"device_id": path.stem, "uuid": cfg["uuid"], "coordinate": cfg["coordinate"],
                        "temperature_range": cfg["temperature_range"], "role": roles[path.stem]}
    for path in sorted(config.glob("devices-*.json")):
        for uri in read_json(path)["devices"]:
            if "gateway_id" in devices[uri]:
                raise ValueError(f"{uri} aparece em dois gateways.")
            devices[uri]["gateway_id"] = f'gw-{int(path.stem.removeprefix("devices-")):03d}'
    return devices


def load_schedule(config):
    """Eventos planejados por URI, com o intervalo em que cada um vale (em s desde t0)."""
    items = sorted(read_json(config / "schedule.json"), key=lambda item: item["time_ms"])
    by_uri = defaultdict(list)
    for item in items:
        event = item["event"]
        start, end = item["time_ms"] / 1000, float("inf")
        if event.get("event_type") == "transient":
            end = start + event_duration(event)
        by_uri[item["device"]].append((start, end, event["event_name"], event.get("event_type", "permanent")))
    return items, by_uri


def current_event(events, time_s, initial="Normal"):
    """Último evento agendado já enviado ao sensor; um transitório expira e devolve o anterior."""
    current = (initial, "none")
    for start, end, name, kind in events:
        if start <= time_s < end:
            current = (name, kind)
    return current


def read_t0(raw):
    text = (raw / "t0_ns.txt").read_text(encoding="utf-8").strip()
    if not text.isdigit():
        raise ValueError("t0_ns.txt deve conter apenas o instante Unix em nanossegundos.")
    return int(text)


def read_evman(raw):
    """Respostas do ev-man: 'Sent event to <uri>: <código>' e as mensagens de falha de envio.

    Outras linhas (por exemplo, avisos internos do aiocoap ao descartar conexões) são contadas
    à parte, pois não indicam falha de um POST.
    """
    accepted, failures, others = Counter(), [], Counter()
    for row in (raw / "evman.log").read_text(encoding="utf-8", errors="replace").splitlines():
        row = row.strip()
        m = re.match(r"Sent event to (\S+): (.+)$", row)
        if m and m.group(2).startswith("2.01"):
            accepted[m.group(1)] += 1
        elif m or row.startswith(("Timeout sending event", "Failed to send event", "Fatal error")):
            failures.append(row)
        elif row:
            others[row] += 1
    return accepted, failures, others


def read_batch(raw, t0_ns):
    """Instantes (s desde t0) em que os sensores registraram eventos, e quantos esgotamentos de bateria houve."""
    received, depletions = [], 0
    moment = None
    time_pattern = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) ")
    for row in (raw / "batch.log").read_text(encoding="utf-8", errors="replace").splitlines():
        m = time_pattern.match(row)
        if m:
            local = datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S,%f").astimezone()
            moment = local.timestamp() - t0_ns / 1e9
        m = re.search(r"Received Event Mode Trigger: event_name='([^']+)'", row)
        if m and moment is not None:
            received.append((moment, m.group(1)))
        if "🔋 Battery fully discharged." in row:  # mensagem do modelo de bateria, uma por esgotamento
            depletions += 1
    return received, depletions


def read_gateway_failures(raw):
    """Falhas impressas pelos gateways: total por tipo e, por URI, a sequência de tipos em ordem cronológica.

    A saída não tem horário, mas cada tentativa malsucedida gera exatamente uma linha, na ordem em que ocorreu.
    """
    kinds, by_uri = Counter(), defaultdict(list)
    patterns = [("timeout", r"Timeout requesting (\S+)"), ("5.03", r"503 Service Unavailable.* for (\S+)"),
                ("4.04", r"404 Not Found for (\S+)"), ("error", r"Error requesting (\S+?):")]
    for path in sorted(raw.glob("gw-*.log")):
        for row in path.read_text(encoding="utf-8", errors="replace").splitlines():
            for kind, pattern in patterns:
                m = re.search(pattern, row)
                if m:
                    kinds[kind] += 1
                    by_uri[m.group(1)].append(kind)
                    break
    return kinds, by_uri


def read_gateway_csvs(raw, topology):
    files = sorted((raw / "logs").glob("gw-*.csv"))
    if not files:
        raise FileNotFoundError(f"Nenhum logs/gw-*.csv em {raw}.")
    rows = []
    for path in files:
        with path.open(encoding="utf-8", newline="") as stream:
            file_rows = list(csv.DictReader(stream, delimiter=";"))
        gateways = {topology[row["uri"]]["gateway_id"] for row in file_rows}
        if len(gateways) != 1:
            raise ValueError(f"{path.name} mistura dispositivos de gateways diferentes: {gateways}")
        rows += file_rows
    # Por sensor e número da tentativa, a ordem de que as taxas em janela precisam.
    rows.sort(key=lambda row: (topology[row["uri"]]["device_id"], int(row["message_id"])))
    return files, rows


def battery_rate(history, sent_ns, charge):
    """Descarga observada (p.p./min) desde a última leitura válida feita pelo menos 60 s antes."""
    previous = None
    for t_ns, value in reversed(history):
        if sent_ns - t_ns >= BATTERY_WINDOW_S * 1e9:
            previous = (t_ns, value)
            break
    if previous is None:
        return ""
    return (previous[1] - charge) / ((sent_ns - previous[0]) / 60e9)


def read_plan(config):
    phases_path, phases = load_phases(config)
    schedule, events_by_uri = load_schedule(config)
    return Plan(phases_path=phases_path, phases=phases, topology=load_topology(config), schedule=schedule,
                events_by_uri=events_by_uri)


def read_records(raw, topology):
    t0_ns = read_t0(raw)
    gateway_files, rows = read_gateway_csvs(raw, topology)
    accepted, send_failures, other_messages = read_evman(raw)
    received, depletions = read_batch(raw, t0_ns)
    failures_by_type, failures_by_uri = read_gateway_failures(raw)
    return Records(t0_ns=t0_ns, gateway_files=gateway_files, rows=rows, accepted=accepted, send_failures=send_failures,
                   other_messages=other_messages, received=received, depletions=depletions,
                   failures_by_type=failures_by_type, failures_by_uri=failures_by_uri)


def build_rows(plan, records, run_id, scenario_id):
    """Linhas do dataset, a primeira tentativa gravada de cada sensor e quantas linhas ficaram fora do roteiro."""
    history = defaultdict(lambda: deque(maxlen=DROP_WINDOW))
    charges = defaultdict(list)
    first_attempt, rows, excluded = {}, [], Counter()
    for raw_row in records.rows:
        uri = raw_row["uri"]
        device = plan.topology[uri]
        if raw_row["uuid"] != device["uuid"]:
            raise ValueError(f"UUID inesperado para {uri}.")
        sent_ns, received_ns = int(raw_row["sent_time"]), int(raw_row["receipt_time"])
        elapsed = (sent_ns - records.t0_ns) / 1e9
        first_attempt.setdefault(device["device_id"], (int(raw_row["message_id"]), elapsed))
        valid = raw_row["error"] == "0" and received_ns > 0
        # As taxas contam também as tentativas fora do roteiro, que um gateway real teria visto.
        history[uri].append(0 if valid else 1)
        rate = ""
        if valid:
            charge = float(raw_row["battery"])
            rate = battery_rate(charges[uri], sent_ns, charge)
            charges[uri].append((sent_ns, charge))
        phase = phase_at(elapsed, plan.phases)
        if phase is None:
            excluded["before_t0" if elapsed < 0 else "after_end"] += 1
            continue

        # Em uma execução que começa fora do normal, os sensores afetados já são ligados no estado da primeira fase.
        first_label = plan.phases[0]["label"]
        initial = "Normal" if device["role"] == "control" or first_label == "normal" else PHASE_EVENTS[first_label]
        event_name, event_type = current_event(plan.events_by_uri[uri], elapsed, initial)
        row = {field: "" for field in FIELDS}
        row.update(
            # Sempre com microssegundos: sem timespec, um envio num segundo exato sairia sem fração, em outro formato.
            timestamp=datetime.fromtimestamp(sent_ns / 1e9, timezone.utc).isoformat(timespec="microseconds"),
            run_id=run_id, device_id=device["device_id"], gateway_id=device["gateway_id"],
            latitude=device["coordinate"]["latitude"], longitude=device["coordinate"]["longitude"],
            drop_rate=sum(history[uri]) / len(history[uri]), drop_window_n=len(history[uri]),
            available=int(valid), error=VALID if valid else SKIPPED if raw_row["error"] == "2" else NO_RESPONSE,
            event_type=event_type, event_name=event_name, device_role=device["role"], scenario_id=scenario_id,
            label=phase["label"], elapsed_s=elapsed, sent_time=sent_ns,
            receipt_time=received_ns if received_ns > 0 else "", message_id=int(raw_row["message_id"]),
            in_transition=int(elapsed < phase["start_s"] + phase["transition_duration_s"]), crossed_phase=0,
        )
        if valid:
            # Só respostas válidas trazem medições; em falhas o gateway grava zeros, que viram ausência.
            row.update(temperature=float(raw_row["temperature"]), pressure=float(raw_row["pressure"]),
                       battery=charge, battery_rate_pp_min=rate, latency_ms=(received_ns - sent_ns) / 1e6)
            receipt_phase = phase_at((received_ns - records.t0_ns) / 1e9, plan.phases)
            row["crossed_phase"] = int(receipt_phase is None or receipt_phase["label"] != phase["label"])
        rows.append(row)
    return rows, first_attempt, excluded


def energy_failure_holds(rows, items):
    """O sensor respondia antes da falha energética e não volta a responder."""
    start = next(i["time_ms"] / 1000 for i in items if i["event"]["event_name"] == "Energy failure")
    return (any(row["available"] for row in rows if row["elapsed_s"] < start)
            and not any(row["available"] for row in rows if row["elapsed_s"] > start + BATTERY_CYCLE_S))


def network_failure_holds(rows, items, end):
    """O sensor fica mudo durante a falha de rede e volta a responder depois dela."""
    item = next(i for i in items if i["event"]["event_name"] == "Network failure")
    start = item["time_ms"] / 1000
    finish = start + item["event"]["transient_event_duration_s"]
    return (not any(row["available"] for row in rows if start + EVENT_MARGIN_S <= row["elapsed_s"] < finish)
            and any(row["available"] for row in rows if finish + EVENT_MARGIN_S <= row["elapsed_s"] < end))


def control_holds(rows, items, limits):
    """O controle responde quase sempre, com temperaturas normais, exceto durante um aquecimento benigno."""
    heating = [(i["time_ms"] / 1000, i["time_ms"] / 1000 + event_duration(i["event"]) + HEATING_MARGIN_S)
               for i in items if i["event"]["event_name"] == "Benign heating"]
    normal = all(limits[0] <= row["temperature"] <= limits[1] for row in rows
                 if row["available"] and not any(a <= row["elapsed_s"] < b for a, b in heating))
    available = sum(row["available"] for row in rows) / len(rows) if rows else 0
    return normal and available >= MIN_CONTROL_AVAILABILITY


def lost_attempts(first_attempt, uri_of, failures_by_uri):
    """Tentativas que o gateway não gravou, por sensor, e se alguma delas caiu dentro do roteiro.

    O gateway só grava um sensor a partir da primeira resposta válida. Se a primeira linha gravada tem message_id m, as
    m - 1 tentativas anteriores falharam; a saída do gateway mostra o tipo de cada falha, na ordem. Se todas foram
    timeouts, cada uma ocupou 15 s, e a última foi enviada até 15 s antes da primeira linha gravada: fica fora do ciclo
    quando essa linha foi enviada menos de 15 s depois de t0.
    """
    lost, within_cycle = {}, False
    for device, (message_id, elapsed) in first_attempt.items():
        if message_id == 1:
            continue
        previous = failures_by_uri.get(uri_of[device], [])[:message_id - 1]
        only_timeouts = len(previous) == message_id - 1 and all(kind == "timeout" for kind in previous)
        lost[device] = {"attempts_not_logged": message_id - 1, "types_in_gateway_output": previous,
                        "first_row_elapsed_s": round(elapsed, 3),
                        "last_lost_until_s": round(elapsed - GATEWAY_TIMEOUT_S, 3)}
        within_cycle = within_cycle or not (only_timeouts and elapsed < GATEWAY_TIMEOUT_S)
    return lost, within_cycle


def check_run(rows, plan, records, first_attempt, excluded):
    """Confere se o roteiro foi cumprido. referencias/documentacao.md, seção 7.4, explica cada conferência."""
    rows_of, items_of, results = defaultdict(list), defaultdict(list), defaultdict(list)
    for row in rows:
        rows_of[row["device_id"]].append(row)
    for item in plan.schedule:
        items_of[item["device"]].append(item)
    end = plan.phases[-1]["end_s"]
    for uri, device in plan.topology.items():
        device_rows, items, role = rows_of.get(device["device_id"], []), items_of[uri], device["role"]
        if role == "energy_failure":
            results[role].append(energy_failure_holds(device_rows, items))
        elif role == "network_failure":
            results[role].append(network_failure_holds(device_rows, items, end))
        elif role == "control":
            results[role].append(control_holds(device_rows, items, device["temperature_range"]))

    uri_of = {device["device_id"]: uri for uri, device in plan.topology.items()}
    # Distância entre a hora planejada de cada evento e o registro mais próximo dele em algum sensor.
    delays = [min((abs(moment - item["time_ms"] / 1000) for moment, name in records.received
                   if name == item["event"]["event_name"]), default=float("inf")) for item in plan.schedule]
    lost, lost_within_cycle = lost_attempts(first_attempt, uri_of, records.failures_by_uri)
    details = {"max_event_receipt_offset_s": max(delays) if delays else None,
               "energy_failure_devices": len(results["energy_failure"]),
               "network_failure_devices": len(results["network_failure"]), "control_devices": len(results["control"]),
               "initial_attempts_not_logged": lost}
    checks = {
        "events_accepted_2_01": (records.accepted == Counter(item["device"] for item in plan.schedule)
                                 and not records.send_failures),
        "events_logged_by_devices": (Counter(name for _, name in records.received)
                                     == Counter(item["event"]["event_name"] for item in plan.schedule)),
        "events_received_within_1s": all(delay < 1 for delay in delays),
        "collection_covers_full_cycle": (excluded["after_end"] > 0
                                         and min((row["elapsed_s"] for row in rows), default=float("inf")) < 5),
        "expected_classes": {row["label"] for row in rows} == {phase["label"] for phase in plan.phases},
        "all_devices": set(rows_of) == set(uri_of),
        "no_attempt_lost_in_cycle": all(device in first_attempt for device in uri_of) and not lost_within_cycle,
        "energy_failure_is_permanent": all(results["energy_failure"]),
        "network_failure_is_transient": all(results["network_failure"]),
        "controls_stay_normal": all(results["control"]),
    }
    return checks, details


def summarize_classes(rows, phases):
    """Quantidades e médias de cada fase, para o registro da execução."""
    summary = {}
    for label in dict.fromkeys(phase["label"] for phase in phases):
        selected = [row for row in rows if row["label"] == label]
        measured = [row for row in selected if row["available"]]
        summary[label] = {
            "rows": len(selected), "available": len(measured), "unavailable": len(selected) - len(measured),
            "crossed_phase": sum(row["crossed_phase"] for row in selected),
            "in_transition": sum(row["in_transition"] for row in selected),
            "mean_temperature_c": sum(row["temperature"] for row in measured) / len(measured) if measured else None,
            "mean_latency_ms": sum(row["latency_ms"] for row in measured) / len(measured) if measured else None,
        }
    return summary


def organize_run(config, raw, scenario_id):
    """Linhas rotuladas de uma execução e o registro dela, com as conferências e os resumos SHA-256 das fontes."""
    plan = read_plan(config)
    try:
        records = read_records(raw, plan.topology)
        run_id = f"{config.name}-{records.t0_ns}"
        rows, first_attempt, excluded = build_rows(plan, records, run_id, scenario_id)
    except UNREADABLE as error:
        # Um registro corrompido reprova só esta execução, que a etapa coleta refaz; as outras continuam valendo.
        return [], {"run_id": f"{config.name}-ilegivel", "config": relative(config), "raw": relative(raw),
                    "status": "needs_review", "row_count": 0, "checks": {"readable_records": False},
                    "check_details": {"error": f"{type(error).__name__}: {error}"}}

    checks, details = check_run(rows, plan, records, first_attempt, excluded)
    phases, roles = plan.phases, Counter(device["role"] for device in plan.topology.values())
    sources = [*records.gateway_files, *(raw / name for name in ("t0_ns.txt", "evman.log", "batch.log")),
               *sorted(raw.glob("gw-*.log")), *sorted(config.rglob("*.json")), plan.phases_path]
    return rows, {
        "run_id": run_id, "config": relative(config), "raw": relative(raw),
        "status": "completed" if all(checks.values()) else "needs_review",
        "t0_ns": records.t0_ns, "start_utc": datetime.fromtimestamp(records.t0_ns / 1e9, timezone.utc).isoformat(),
        "duration_s": phases[-1]["end_s"],
        "phases": {phase["label"]: [phase["start_s"], phase["end_s"]] for phase in phases},
        # Sequência completa: "phases" guarda um só intervalo por rótulo, e na v3 o normal pode se repetir.
        "phase_sequence": [[phase["label"], phase["start_s"], phase["end_s"]] for phase in phases],
        "devices": len(plan.topology), "roles": dict(roles),
        "row_count": len(rows), "excluded_rows": dict(excluded),
        "events_accepted": sum(records.accepted.values()), "events_expected": len(plan.schedule),
        "event_send_failures": records.send_failures, "other_evman_messages": dict(records.other_messages),
        "events_logged_by_devices": dict(Counter(name for _, name in records.received)),
        "battery_depletions_logged": records.depletions, "battery_depletions_planned": roles["energy_failure"],
        "gateway_failures_by_type": dict(records.failures_by_type),
        "checks": checks, "check_details": details, "summary_by_class": summarize_classes(rows, phases),
        "sources_sha256": {relative(path): sha256(path) for path in sources},
    }


def organize_all(configs, raw, output):
    """Organiza as execuções de configs em output/dataset.csv e output/execucao.json. Devolve se todas passaram."""
    summary = read_json(configs / "summary.json")
    runs = sorted(path for path in configs.glob("run-*") if path.is_dir())
    missing = [config.name for config in runs if not (raw / config.name).is_dir()]
    if missing or not runs:
        raise SystemExit(f"Faltam coletas em {relative(raw)}: {', '.join(missing) or 'todas'}")
    check_same_configs(runs, raw)

    rows, records = [], []
    for config in runs:
        run_rows, record = organize_run(config, raw / config.name, summary["scenario_id"])
        rows += run_rows
        records.append(record)
        failed = "".join(f"; FALHOU {name}" for name, passed in record["checks"].items() if not passed)
        reason = f" ({record['check_details']['error']})" if "error" in record["check_details"] else ""
        print(f"{record['run_id']}: {record['status']}, {record['row_count']} linhas{failed}{reason}")

    rows.sort(key=lambda row: (row["run_id"], row["sent_time"], row["device_id"]))
    output.mkdir(parents=True, exist_ok=True)
    csv_path = output / "dataset.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    approved = all(record["status"] == "completed" for record in records)
    total = {
        "status": "completed" if approved else "needs_review",
        "scenario_id": summary["scenario_id"],
        "method": f"iot-sim-batch + iot-gw (-i {summary['request_interval_ms']}, MQTT) + ev-man, conforme "
                  "Manual_IoTEventSim.pdf; t0 registrado imediatamente antes do ev-man",
        "drop_window_attempts": DROP_WINDOW, "battery_rate_min_gap_s": BATTERY_WINDOW_S,
        "runs": len(records), "row_count": len(rows), "rows_by_class": dict(Counter(row["label"] for row in rows)),
        "dataset_sha256": sha256(csv_path), "organizer_sha256": sha256(Path(__file__)),
        "python_version": sys.version.split()[0], "executions": records,
    }
    (output / "execucao.json").write_text(json.dumps(total, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{total['status']}: {len(records)} execuções, {len(rows)} linhas -> {relative(csv_path)}")
    return approved


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("version", nargs="?", choices=VERSIONS, help="Versão do repositório")
    parser.add_argument("--configs", type=Path, help="Pasta com as execuções (run-XX) e o summary.json")
    parser.add_argument("--raw", type=Path, help="Pasta com os registros brutos de cada execução")
    parser.add_argument("--output", type=Path, help="Pasta onde gravar dataset.csv e execucao.json")
    args = parser.parse_args()

    folders = args.configs, args.raw, args.output
    if args.version and not any(folders):
        output = REPO / "dataset" / args.version
        folders = REPO / "cenarios" / args.version / "configuracoes", output / "coleta", output
    elif args.version or not all(folders):
        parser.error(f"informe uma versão ({', '.join(VERSIONS)}) ou --configs, --raw e --output")
    return 0 if organize_all(*(folder.resolve() for folder in folders)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
