"""Gera as configurações das execuções do cenário thermal-event-v3, a partir de disaster-plan.json.

A v3 mantém os parâmetros da v2 (durações, intensidade, epicentro, papéis, falhas e perturbações benignas) e varia a
composição: quais estados aparecem em cada execução, em que ordem e em qual estado ela começa. A faixa de intensidade e
a evolução de cada fase seguem a tabela planned_runs do plano, com uma linha por repetição; repetições além dela, ou
composições fora dela, sorteiam a intensidade livremente e usam as evoluções de default_transitions.

Uso, na raiz do repositório: python3 -m cenarios.v3.gerar_cenarios
Para criar outros cenários: python3 reproduzir.py cenario PASTA (referencias/documentacao.md, seção 2.7).
"""

import random
from collections import Counter
from pathlib import Path

from cenarios import ferramentas_cenarios as tools

FOLDER = Path(__file__).resolve().parent
WARMUP_MARGIN_S = 30  # folga sobre o aquecimento da coleta, para prever o consumo da bateria antes de t0
BATTERY_RESERVE_PP = 5  # carga que deve sobrar em um sensor sem falha energética
SHORT_TRANSITION_S = 45  # transições até este tempo já terminaram quando a primeira falha pode ocorrer
PHASE_END_MARGIN_S = 20  # folga entre o fim de uma falha de rede e a fase seguinte
MIN_NETWORK_FAILURE_S = 30


def draw_phases(rng, plan, states, transitions, t):
    """Lista de (rótulo, início, fim, transição) em segundos. A primeira fase não tem transição."""
    phases, start = [], 0
    for k, state in enumerate(states):
        limits = plan["normal_only_duration_range_s"] if states == ["normal"] else plan["phase_duration_range_s"][state]
        duration = t(tools.draw_duration(rng, limits))
        transition = tools.draw_transition(rng, plan["transitions"][state][transitions[state]], duration, t) if k else 0
        phases.append((state, start, start + duration, transition))
        start += duration
    return phases


def expected_discharge(plan, phases, parameters, t):
    """Limite superior da descarga (p.p.) de um sensor afetado, sem contar a falha energética."""
    requests_per_minute = 60_000 / plan["request_interval_ms"]

    def per_minute(p):
        return p["battery_idle_discharge"] + requests_per_minute * p["battery_transmit_discharge"]

    total = t(plan["warmup_s"] + WARMUP_MARGIN_S) / 60 * per_minute(parameters[0])
    return total + sum((end - start) / 60 * per_minute(p) for (_, start, end, _), p in zip(phases, parameters))


def phase_events(phases, parameters, base, role):
    """Eventos que levam um sensor afetado de uma fase a outra, como (posição da fase, evento).

    A volta ao normal usa o evento transient do simulador, que desfaz a fase sozinho. Ele só não serve quando a fase é
    a inicial, que não tem evento de entrada, ou quando há uma falha dentro dela, que cancelaria a volta.
    """
    events = []
    for k, (state, start, end, transition) in enumerate(phases):
        returns = k + 1 < len(phases) and phases[k + 1][0] == "normal"
        fails = state == "disaster" and role.endswith("_failure")
        if state == "normal":
            if k and not events_return(events, k):
                events.append((k, {"event_name": "Normal", "event_type": "permanent",
                                   **{f: base[f] for f in tools.PHASE_FIELDS}, "transition_duration_s": transition}))
        elif k and returns and not fails:
            events.append((k, {**parameters[k], "event_type": "transient",
                               "transient_event_duration_s": end - start - transition,
                               "transient_event_return_s": phases[k + 1][3]}))
        elif k:
            events.append((k, parameters[k]))
    return events


def events_return(events, k):
    """A fase anterior a k já volta sozinha ao normal?"""
    return bool(events) and events[-1][0] == k - 1 and events[-1][1]["event_type"] == "transient"


def ensure_charge(rng, plan, device, phases, parameters, run, t):
    """Sorteia de novo a carga inicial se ela puder acabar sem uma falha energética planejada."""
    low, high = plan["device_variation"]["battery_charge_range"]
    minimum = max(low, expected_discharge(plan, phases, parameters, t) + BATTERY_RESERVE_PP)
    if minimum > high:
        raise SystemExit(f"{run}: um sensor afetado gastaria até {minimum - BATTERY_RESERVE_PP:.0f} p.p. de bateria, "
                         f"mais do que a carga máxima permite ({high}%). Encurte as fases ou reduza "
                         "battery_idle_discharge dos eventos.")
    if device["battery_charge"] < minimum:
        device["battery_charge"] = round(rng.uniform(minimum, high), 2)


def failure_events(rng, plan, phases, role, t):
    """Falhas de um sensor nas fases de desastre, como (posição da fase, segundo, evento).

    A falha energética é definitiva e só ocorre uma vez; a de rede se repete em cada desastre da sequência.
    """
    energy, network = plan["failures"]["energy"], plan["failures"]["network"]
    events = []
    for k, (state, start, end, transition) in enumerate(phases):
        if state != "disaster":
            continue
        developed = start + transition + t(tools.TRANSITION_MARGIN_S) if transition > t(SHORT_TRANSITION_S) else start
        if role == "energy_failure":
            moment = max(start + t(rng.randint(*energy["start_range_s"])), developed)
            return [(k, moment, tools.energy_failure(plan))]
        if role == "network_failure":
            duration = t(rng.randint(*network["duration_range_s"]))
            margin = t(PHASE_END_MARGIN_S if k < len(phases) - 1 else tools.NETWORK_RETURN_S)
            moment = max(start + t(rng.randint(*network["start_range_s"])), developed)
            # Em um desastre curto, a falha dura menos para caber entre o fim da transição e a folga final.
            duration = min(duration, max(t(MIN_NETWORK_FAILURE_S), end - margin - developed))
            events.append((k, min(moment, end - duration - margin), tools.network_failure(plan, duration)))
    return events


def generate_run(plan, number, seed, composition, repetition, time_scale, base_port):
    """Sorteia uma execução: sensores, gateways, eventos, fases, papéis e o resumo do que foi sorteado."""
    rng = random.Random(seed)
    run = f"run-{number:02d}"
    states = plan["compositions"][composition]
    planned = plan["planned_runs"].get(composition, [])
    choice = planned[repetition - 1] if repetition <= len(planned) else {"intensity": "free"}
    transitions = {s: choice.get(s) or plan["default_transitions"][s] for s in states}
    normal_only = states == ["normal"]

    def t(seconds):
        return int(round(seconds * time_scale))

    devices, gateways = tools.draw_devices(rng, plan, number, run, base_port)
    phases = draw_phases(rng, plan, states, transitions, t)
    schedule = []
    roles = {d: "control" for d in devices}
    summary = {"run": run, "composition": composition, "repetition": repetition, "seed": seed, "states": states,
               "durations_s": [end - start for _, start, end, _ in phases], "transitions_s": [p[3] for p in phases],
               "devices": len(devices),
               "devices_per_gateway": {f"gw-{int(g):03d}": len(m) for g, m in gateways.items()},
               "intensity": None, "intensity_level": None, "transition_types": {}}

    if not normal_only:
        intensity, epicenter, roles, intensities = tools.draw_affected(
            rng, plan, devices, gateways, choice["intensity"], "disaster" in states)
        levels = {name: limits for name, limits in plan["intensity"]["level_ranges"].items() if name != "free"}
        level = next((name for name, (_, high) in levels.items() if intensity < high), list(levels)[-1])
        types = {s: "developed" if s == states[0] else transitions[s] for s in states if s != "normal"}
        summary.update(intensity=intensity, intensity_level=level, transition_types=types, epicenter=epicenter)

        for d, device_intensity in intensities.items():
            base = dict(devices[d])
            parameters = [base if state == "normal" else tools.phase_event(plan, state, device_intensity, transition)
                          for state, _, _, transition in phases]
            ensure_charge(rng, plan, devices[d], phases, parameters, run, t)
            if states[0] != "normal":
                # Começa em outro estado: o sensor já é ligado com os parâmetros dele, sem evento de entrada.
                devices[d].update({f: parameters[0][f] for f in tools.PHASE_FIELDS})
            failures = failure_events(rng, plan, phases, roles[d], t)
            schedule += [(moment, d, event) for _, moment, event in failures]
            # Sem bateria, o sensor não recebe mais eventos.
            last_phase = failures[0][0] if roles[d] == "energy_failure" else len(phases)
            schedule += [(phases[k][1], d, event) for k, event in phase_events(phases, parameters, base, roles[d])
                         if k <= last_phase]

    # Perturbações benignas na primeira fase normal. Algumas repetições da linha de base ficam sem nenhuma.
    benign = []
    if states[0] == "normal" and not (normal_only and repetition in plan["repetitions_without_benign_events"]):
        benign = tools.schedule_benign_events(rng, plan, list(devices), phases[0][2],
                                              *tools.draw_benign_counts(rng, plan, normal_only))
    count = Counter(roles.values())
    summary.update(roles={r: count[r] for r in tools.ROLES}, events=len(schedule) + len(benign),
                   benign_events=len(benign), total_duration_s=phases[-1][2])
    return run, devices, gateways, schedule + benign, phases, roles, summary


def main():
    parser = tools.generator_arguments(__doc__, FOLDER)
    parser.add_argument("--repetitions", type=int, help="Execuções de cada composição (padrão: as do plano)")
    args = parser.parse_args()
    tools.require_simulator()
    tools.check_plan(args.plan, FOLDER / "disaster-plan.json")
    plan = tools.load_plan(args.plan)
    seed = plan["seed"] if args.seed is None else args.seed
    base_port = plan["base_port"] if args.base_port is None else args.base_port
    repetitions = plan["repetitions"] if args.repetitions is None else args.repetitions
    if repetitions < 1:
        parser.error("--repetitions deve ser pelo menos 1")

    summaries, number = [], 0
    for repetition in range(1, repetitions + 1):
        for composition in plan["compositions"]:
            number += 1
            run, *data, summary = generate_run(plan, number, seed + number, composition, repetition, args.time_scale,
                                               base_port)
            tools.write_run(args.output, run, plan, *data)
            summaries.append(summary)
            print(f"{run}: {' -> '.join(summary['states'])}; {summary['devices']} sensores, "
                  f"{summary['events']} eventos ({summary['benign_events']} benignos), {summary['total_duration_s']} s")
    tools.write_summary(args.output, plan, seed, args.time_scale, summaries)
    tools.check(args.output)


if __name__ == "__main__":
    main()
