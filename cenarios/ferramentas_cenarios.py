"""Funções comuns aos geradores de cenários da v2 e da v3.

Os valores vêm de arquivos JSON no formato do IoTEventSim: o sensor normal em modelos/device-model.json e os eventos em
modelos/event-*.json. O que o simulador não cobre (sorteios, composições e intensidade) está no disaster-plan.json de
cada versão. Cada sensor é gravado por generate-config.sh, do próprio simulador; aqui ficam o sorteio e o agendamento.
"""

import argparse
import copy
import csv
import difflib
import json
import math
import shutil
import subprocess
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCENARIOS = Path(__file__).resolve().parent
SIMULATOR = SCENARIOS.parent / "iot-sim-main"
GENERATE_CONFIG = SIMULATOR / "scripts/generate-config.sh"
NAMESPACE = uuid.UUID("6f1c2d0e-7a51-4c4b-9a36-2b8f0e5d3c10")
ROLES = ("control", "degradation", "energy_failure", "network_failure")
# Parâmetros que uma fase altera no sensor; a pressão não muda em nenhuma.
PHASE_FIELDS = ("temperature_range", "battery_transmit_discharge", "battery_idle_discharge", "drop_percentage",
                "delay_profiles")
FAILURE_EVENTS = {"energy_failure": "Energy failure", "network_failure": "Network failure"}
# Margens das falhas, em segundos, usadas no sorteio e na conferência do plano.
TRANSITION_MARGIN_S = 10  # as falhas só ocorrem depois da transição: um evento novo cancelaria a que está em andamento
NETWORK_RETURN_S = 90  # tempo mínimo para o sensor voltar a responder quando a execução termina no desastre


def read_json(path):
    """Lê um JSON; se houver um erro de escrita, para dizendo onde ele está."""
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except json.JSONDecodeError as error:
        raise SystemExit(f"{path}: o JSON tem um erro na linha {error.lineno}, coluna {error.colno} (vírgula, aspas ou "
                         f"chave faltando ou sobrando). Detalhe: {error.msg}.") from None


def load_plan(path):
    """Lê o plano e os modelos que ele cita. Os caminhos são relativos ao plano; se ele foi copiado para outra pasta,
    valem os arquivos de mesmo nome em cenarios/modelos/."""
    path = Path(path).resolve()
    plan = read_json(path)

    def model(reference):
        local = path.parent / reference
        return local if local.exists() else SCENARIOS / "modelos" / Path(reference).name

    plan["device_model_path"] = model(plan["device_model"])
    plan["device"] = read_json(plan["device_model_path"])
    plan["events"] = {name: read_json(model(reference)) for name, reference in plan["event_models"].items()}
    return plan


FREE_NAMES = ("compositions", "planned_runs", "transitions", "level_ranges")  # chaves que o autor do plano escolhe


def structure_problems(content, model, where=""):
    """Campos a mais, a menos ou com o tipo errado, em comparação com um plano que funciona."""
    for key in content:
        if key not in model:
            close = difflib.get_close_matches(key, model, 1)
            yield f"{where}{key}: campo desconhecido" + (f"; seria {close[0]}?" if close else "")
    for key, expected in model.items():
        if key not in content:
            yield f"{where}{key}: falta este campo"
        elif isinstance(expected, dict) and not isinstance(content[key], dict):
            yield f"{where}{key}: deveria ser um objeto, entre chaves"
        elif isinstance(expected, dict) and key not in FREE_NAMES:
            yield from structure_problems(content[key], expected, f"{where}{key}.")


def range_problems(content, where=""):
    """Faixas que não são [mínimo, máximo] e probabilidades fora de 0 a 100."""
    for key, value in content.items() if isinstance(content, dict) else enumerate(content):
        name = f"{where}{key}"
        if isinstance(value, dict) or isinstance(value, list) and value and isinstance(value[0], dict):
            yield from range_problems(value, f"{name}.")
        elif "_range" in str(key) or where.endswith(("_range_s.", "level_ranges.")):
            numeric = isinstance(value, list) and all(isinstance(v, (int, float)) for v in value)
            if not numeric or len(value) != 2:
                yield f"{name}: deveria ser uma faixa [mínimo, máximo]"
            elif value[0] > value[1]:
                yield f"{name}: a faixa está invertida, {value}"
        elif key == "probability" and not (isinstance(value, (int, float)) and 0 <= value <= 100):
            yield f"{name}: deveria ser uma porcentagem de 0 a 100"


def composition_problems(compositions, known):
    """Sequências vazias, com uma fase repetida em seguida ou que não está em known."""
    for name, states in compositions.items():
        for state in states:
            if state not in known:
                yield f"compositions.{name}: fase desconhecida {state!r}; use {', '.join(known)}"
        if not states or any(a == b for a, b in zip(states, states[1:])):
            yield f"compositions.{name}: precisa de pelo menos uma fase, sem repetir a mesma em seguida"


def transition_problems(transitions, defaults):
    """Evoluções sem duração ou com as duas formas dela, e evoluções padrão que não existem."""
    for state, options in transitions.items():
        for name, spec in options.items():
            if set(spec) not in ({"phase_fraction_range"}, {"duration_range_s"}):
                yield f"transitions.{state}.{name}: use phase_fraction_range ou duration_range_s"
    for state, name in defaults.items():
        if name not in transitions.get(state, {}):
            yield f"default_transitions.{state}: {name!r} não está em transitions.{state}"


def planned_run_problems(plan):
    """Escolhas de cada repetição que citam uma composição, fase, evolução ou intensidade que não existe."""
    transitions, levels = plan["transitions"], plan["intensity"]["level_ranges"]
    for composition, choices in plan["planned_runs"].items():
        if composition not in plan["compositions"]:
            yield f"planned_runs.{composition}: não está em compositions"
            continue
        for number, choice in enumerate(choices, 1):
            where = f"planned_runs.{composition}, repetição {number}"
            if choice.get("intensity") not in levels:
                yield f"{where}: intensity deveria ser {', '.join(levels)}"
            for state in sorted(set(choice) - {"intensity"}):
                if state not in plan["compositions"][composition]:
                    yield f"{where}: a composição não tem a fase {state!r}"
                elif choice[state] not in transitions.get(state, {}):
                    yield f"{where}: {choice[state]!r} não está em transitions.{state}"


def feasibility_problems(plan):
    """Valores que só dariam errado no sorteio ou depois de horas de coleta."""
    topology = plan["topology"]
    if not 1 <= len(topology["gateways"]) <= 2:
        yield "topology.gateways: use um ou dois gateways (a numeração das portas só comporta dois)"
    if not topology["min_affected_devices"] < topology["devices_per_gateway_range"][0]:
        yield ("topology.min_affected_devices: deve ser menor que o mínimo de sensores por gateway, para sobrar um "
               "controle")
    if plan["repetitions"] < 1:
        yield "repetitions: deve ser pelo menos 1"
    if any("disaster" in states for states in plan["compositions"].values()):
        shortest = plan["phase_duration_range_s"]["disaster"][0]
        longest = max(spec["phase_fraction_range"][1] * shortest if "phase_fraction_range" in spec
                      else spec["duration_range_s"][1] for spec in plan["transitions"]["disaster"].values())
        latest_start = max(plan["failures"][kind]["start_range_s"][1] for kind in ("energy", "network"))
        needed = math.ceil(max(latest_start, longest + TRANSITION_MARGIN_S) + NETWORK_RETURN_S)
        if shortest < needed:
            yield (f"phase_duration_range_s.disaster: com {shortest} s, as falhas não cabem no desastre; use pelo "
                   f"menos {needed} s ou adiante failures.*.start_range_s")


def plan_problems(plan, reference):
    """Erros de um plano no formato da v3, comparado com reference. Cada grupo só faz sentido se o anterior passou."""
    problems = list(structure_problems(plan, reference))
    if not problems:
        # As composições e as escolhas de cada repetição são nomes, e não faixas.
        problems = [*range_problems({k: v for k, v in plan.items() if k not in ("compositions", "planned_runs")}),
                    *composition_problems(plan["compositions"], list(reference["phase_duration_range_s"])),
                    *transition_problems(plan["transitions"], plan["default_transitions"]),
                    *planned_run_problems(plan)]
    return problems or list(feasibility_problems(plan))


def model_problems(plan, reference):
    """Campos que faltam no sensor e nos eventos. O resto é conferido por verificar_cenarios.py."""
    pairs = [(plan["device_model"], plan["device"], reference["device"])]
    pairs += [(plan["event_models"][name], plan["events"][name], event) for name, event in reference["events"].items()]
    for path, content, expected in pairs:
        for field in expected.keys() - content.keys():
            close = difflib.get_close_matches(field, content.keys() - expected.keys(), 1)
            yield f"{path}: falta o campo {field}" + (f"; está escrito {close[0]}?" if close else "")


def check_plan(path, reference):
    """Para com a lista de problemas do plano e dos modelos que ele cita, se houver."""
    problems = plan_problems(read_json(path), read_json(reference))
    problems = problems or sorted(model_problems(load_plan(path), load_plan(reference)))
    if problems:
        raise SystemExit(f"O plano {path} tem {len(problems)} problema(s):\n"
                         + "\n".join(f"  - {problem}" for problem in problems))


def draw_int(rng, limits):
    """Inteiro sorteado no intervalo; com limites iguais, o próprio valor."""
    low, high = limits
    return low if low == high else rng.randint(low, high)


def draw_duration(rng, limits, step=30):
    """Duração sorteada em passos de 30 s."""
    low, high = limits
    return low if low == high else rng.choice(range(low, high + 1, step))


def draw_transition(rng, spec, duration, t):
    """Tempo até os parâmetros da fase serem atingidos: fração da fase ou intervalo em segundos."""
    if "phase_fraction_range" in spec:
        return int(duration * rng.uniform(*spec["phase_fraction_range"]))
    return min(t(rng.randint(*spec["duration_range_s"])), duration - t(30))


def phase_event(plan, phase, intensity, transition_s):
    """Evento de entrada em uma fase. O JSON traz os valores da intensidade 1; o plano, quanto cada um varia com ela."""
    event, effect = copy.deepcopy(plan["events"][phase]), plan["intensity"]["effect"][phase]

    def scaled(value, change, digits):
        return round((value - change) + change * intensity, digits)

    event["temperature_range"] = [scaled(value, change, 1) for value, change
                                  in zip(event["temperature_range"], effect["temperature_range"])]
    for field in ("battery_transmit_discharge", "battery_idle_discharge"):
        event[field] = scaled(event[field], effect[field], 3)
    drop = event["drop_percentage"] - effect["drop_percentage"] + effect["drop_percentage"] * intensity
    event["drop_percentage"] = round(min(plan["intensity"]["max_drop_percentage"], drop), 1)
    # Os atrasos são sempre multiplicados pela intensidade.
    event["delay_profiles"] = [{**p, "min": round(p["min"] * intensity, 3), "max": round(p["max"] * intensity, 3)}
                               for p in event["delay_profiles"]]
    event["transition_duration_s"] = transition_s
    return event


def network_failure(plan, duration_s):
    """Evento que corta a comunicação do sensor por duration_s segundos."""
    return {**copy.deepcopy(plan["events"]["network_failure"]), "transient_event_duration_s": duration_s}


def energy_failure(plan):
    """Evento que esgota a bateria do sensor."""
    return copy.deepcopy(plan["events"]["energy_failure"])


def event_duration(event):
    """Duração total de um evento transitório, com a transição de entrada e a de volta."""
    return sum(event.get(field, 0)
               for field in ("transition_duration_s", "transient_event_duration_s", "transient_event_return_s"))


def schedule_benign_events(rng, plan, devices, end, congestions, heatings):
    """Perturbações benignas na fase normal que vai até ``end``: rede congestionada sem calor, ou calor local sem falha
    de rede. O rótulo continua normal. Elas terminam pelo menos 20 s antes da fase seguinte."""
    spec, schedule, busy = plan["benign_events"], [], {}
    for name, quantity in (("benign_congestion", congestions), ("benign_heating", heatings)):
        for _ in range(quantity):
            for _attempt in range(50):
                device = rng.choice(devices)
                event = copy.deepcopy(plan["events"][name])
                if name == "benign_congestion":
                    event["transient_event_duration_s"] = rng.randint(*spec["duration_range_s"])
                    event["drop_percentage"] = round(rng.uniform(*spec["congestion"]["drop_percentage_range"]), 1)
                else:
                    low = round(rng.uniform(*spec["heating"]["temperature_min_range"]), 1)
                    event["transient_event_duration_s"] = rng.randint(*spec["duration_range_s"])
                    increase = rng.uniform(*spec["heating"]["temperature_increase_range"])
                    event["temperature_range"] = [low, round(low + increase, 1)]
                last_start = end - event_duration(event) - 20
                if last_start <= 30:
                    break
                start = rng.randint(30, last_start)
                window = (start, start + event_duration(event))
                if all(window[1] + 10 < a or window[0] > b + 10 for a, b in busy.get(device, [])):
                    busy.setdefault(device, []).append(window)
                    schedule.append((start, device, event))
                    break
    return schedule


def draw_benign_counts(rng, plan, normal_only):
    """Quantos congestionamentos e aquecimentos a execução terá."""
    congestion, heating = plan["benign_events"]["congestion"], plan["benign_events"]["heating"]
    if normal_only:
        return draw_int(rng, congestion["count_range_normal_only"]), draw_int(rng, heating["count_range_normal_only"])
    return (int(rng.random() < congestion["probability"] / 100) * draw_int(rng, congestion["count_range"]),
            int(rng.random() < heating["probability"] / 100) * draw_int(rng, heating["count_range"]))


def draw_devices(rng, plan, number, run, base_port):
    """Sensores de cada gateway, com posição, carga, faixa de temperatura e consumo sorteados em torno do modelo."""
    topology, variation, model = plan["topology"], plan["device_variation"], plan["device"]
    devices, gateways = {}, {}
    for g, center in enumerate(topology["gateways"], 1):
        region = f"{g:02d}"
        gateways[region] = []
        for i in range(1, rng.randint(*topology["devices_per_gateway_range"]) + 1):
            device_id = f"device-{region}-{i:04d}"
            angle, radius = rng.uniform(0, 2 * math.pi), topology["radius_degrees"] * math.sqrt(rng.random())
            devices[device_id] = {
                **copy.deepcopy(model),
                "uuid": str(uuid.uuid5(NAMESPACE, f"{plan['name']}/{run}/{device_id}")),
                "server_port": base_port + 100 * number + 50 * (g - 1) + i,
                "coordinate": {"latitude": round(center["latitude"] + radius * math.sin(angle), 6),
                               "longitude": round(center["longitude"] + radius * math.cos(angle), 6)},
                "battery_charge": round(rng.uniform(*variation["battery_charge_range"]), 2),
                "temperature_range": [round(rng.uniform(*variation["temperature_min_range"]), 1),
                                      round(rng.uniform(*variation["temperature_max_range"]), 1)],
                "battery_transmit_discharge": round(
                    model["battery_transmit_discharge"] * rng.uniform(*variation["discharge_factor_range"]), 4),
                "battery_idle_discharge": round(
                    model["battery_idle_discharge"] * rng.uniform(*variation["discharge_factor_range"]), 4),
            }
            gateways[region].append(device_id)
    return devices, gateways


def draw_affected(rng, plan, devices, gateways, level, with_failures):
    """Intensidade, epicentro e papéis: em cada gateway, os sensores mais próximos do epicentro são os afetados."""
    topology, failures = plan["topology"], plan["failures"]
    intensity = round(rng.uniform(*plan["intensity"]["level_ranges"][level]), 3)
    offset = topology["epicenter_offset_degrees"]
    centers = topology["gateways"]
    epicenter = tuple(sum(g[axis] for g in centers) / len(centers) + rng.uniform(-offset, offset)
                      for axis in ("latitude", "longitude"))
    roles, intensities = {d: "control" for d in devices}, {}
    for members in gateways.values():
        order = sorted(members, key=lambda d: math.dist(tuple(devices[d]["coordinate"].values()), epicenter))
        affected = order[:rng.randint(topology["min_affected_devices"], len(members) - 1)]
        for d in affected:
            roles[d] = "degradation"
            intensities[d] = round(intensity * rng.uniform(*plan["intensity"]["device_factor_range"]), 3)
        if with_failures:
            available = affected[:]
            rng.shuffle(available)
            if rng.random() < failures["energy"]["probability"] / 100:
                roles[available.pop()] = "energy_failure"
            if rng.random() < failures["network"]["probability"] / 100 and available:
                roles[available.pop()] = "network_failure"
    if with_failures and not any(r.endswith("_failure") for r in roles.values()):
        roles[rng.choice(list(intensities))] = rng.choice(["energy_failure", "network_failure"])
    return intensity, {"latitude": round(epicenter[0], 6), "longitude": round(epicenter[1], 6)}, roles, intensities


def role_problems(role, events):
    """O que há de errado nos eventos de um sensor, em ordem de envio, para o papel que ele tem."""
    disaster = [name for name in events if not name.startswith("Benign")]
    if role == "control" and disaster:
        yield f"é controle e recebe {', '.join(dict.fromkeys(disaster))}"
    for failing_role, name in FAILURE_EVENTS.items():
        if events.count(name) != (role == failing_role):
            yield f"tem o papel {role} e recebe {events.count(name)} evento(s) {name}"
    if role == "energy_failure" and "Energy failure" in events[:-1]:
        yield "recebe eventos depois da falha energética, que é permanente"


def write_device(model_path, model, config, destination):
    """Grava um sensor com o generate-config.sh do simulador."""
    number = repr  # o texto mais curto que volta ao mesmo valor
    args = ["-h", config["server_host"], "-p", str(config["server_port"]), "-u", config["uuid"],
            "-a", number(config["coordinate"]["latitude"]), "-o", number(config["coordinate"]["longitude"]),
            "-s", number(config["temperature_range"][0]), "-e", number(config["temperature_range"][1]),
            "-m", number(config["pressure_range"][0]), "-x", number(config["pressure_range"][1]),
            "-d", number(config["drop_percentage"]), "-i", number(config["battery_idle_discharge"]),
            "-t", number(config["battery_transmit_discharge"]), "-c", number(config["battery_charge"])]
    if config["delay_profiles"] != model["delay_profiles"]:
        # Na versão 87015b6, a opção -f aplica fromjson ao valor recebido: a lista precisa chegar como texto JSON.
        args += ["-f", json.dumps(json.dumps(config["delay_profiles"]))]
    result = subprocess.run(["bash", str(GENERATE_CONFIG), str(model_path), *args], capture_output=True, text=True)
    if result.returncode or json.loads(result.stdout) != config:
        raise SystemExit(f"generate-config.sh não gerou {destination.name} como esperado. {result.stderr.strip()}")
    destination.write_text(result.stdout, encoding="utf-8")


def write_run(output, run, plan, devices, gateways, schedule, phases, roles):
    """Grava a pasta de uma execução, com os nomes de arquivo usados pelo simulador."""
    folder = output / run
    if folder.exists():
        shutil.rmtree(folder)
    (folder / "devices").mkdir(parents=True)
    with ThreadPoolExecutor() as pool:
        list(pool.map(lambda item: write_device(plan["device_model_path"], plan["device"], item[1],
                                                folder / "devices" / f"{item[0]}.json"), devices.items()))
    uris = {d: f'coap://{c["server_host"]}:{c["server_port"]}/{"/".join(c["resource_path"])}'
            for d, c in devices.items()}

    def write(name, content):
        (folder / name).write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    for region, members in gateways.items():
        write(f"devices-{region}.json", {"devices": [uris[d] for d in members]})
    write("schedule.json", [{"time_ms": int(time_s * 1000), "device": uris[d], "event": event}
                            for time_s, d, event in sorted(schedule, key=lambda item: (item[0], item[1]))])
    write("roles.json", roles)
    with (folder / "phases.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(["label", "start_s", "end_s", "transition_duration_s"])
        writer.writerows(phases)


def write_summary(output, plan, seed, time_scale, runs):
    """summary.json: o que foi sorteado em cada execução e os tempos de coleta, lidos por coletar_dados.py."""
    content = {"scenario_id": plan["name"], "base_seed": seed, "time_scale": time_scale,
               "request_interval_ms": plan["request_interval_ms"], "warmup_s": plan["warmup_s"], "runs": runs}
    (output / "summary.json").write_text(json.dumps(content, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def check(output):
    """Confere as configurações com os modelos do próprio simulador (verificar_cenarios.py)."""
    print(end="", flush=True)  # a conferência aparece depois da lista de execuções
    result = subprocess.run([SIMULATOR / ".venv/bin/python", SCENARIOS / "verificar_cenarios.py", output])
    if result.returncode:
        raise SystemExit(result.returncode)


def require_simulator():
    missing = [p for p in ("jq", "bc") if not shutil.which(p)]
    if missing:
        raise SystemExit(f"Instale antes: {', '.join(missing)} (usados pelo generate-config.sh do simulador).")
    if not GENERATE_CONFIG.exists() or not (SIMULATOR / ".venv/bin/python").exists():
        raise SystemExit("Simulador não encontrado. Instale com: python3 reproduzir.py simulador")


def generator_arguments(description, folder):
    """Opções comuns aos geradores; folder é a pasta da versão."""
    parser = argparse.ArgumentParser(description=description, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--plan", type=Path, default=folder / "disaster-plan.json", help="Plano dos cenários")
    parser.add_argument("--seed", type=int, help="Semente (padrão: a do plano)")
    parser.add_argument("--time-scale", type=float, default=1.0, help="Multiplica as durações (use < 1 só para testes)")
    parser.add_argument("--base-port", type=int, help="Primeira faixa de portas (padrão: a do plano)")
    parser.add_argument("--output", type=Path, default=folder / "configuracoes")
    return parser
