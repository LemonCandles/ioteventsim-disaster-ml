"""Gera as configurações das execuções do cenário thermal-event-v2, a partir de disaster-plan.json.

As variações sorteadas (com semente fixa) atacam os problemas encontrados na v1: carga inicial e consumo diferentes por
sensor, número e posição dos sensores afetados, intensidade do evento, duração das fases, momento das falhas,
perturbações benignas no estado normal e uma execução sem desastre.

Uso, na raiz do repositório: python3 -m cenarios.v2.gerar_cenarios
"""

import random
from collections import Counter
from pathlib import Path

from cenarios import ferramentas_cenarios as tools

FOLDER = Path(__file__).resolve().parent


def generate_run(plan, number, seed, with_disaster, time_scale, base_port):
    """Sorteia uma execução: sensores, gateways, eventos, fases, papéis e o resumo do que foi sorteado."""
    rng = random.Random(seed)
    run = f"run-{number:02d}"

    def t(seconds):
        return int(round(seconds * time_scale))

    devices, gateways = tools.draw_devices(rng, plan, number, run, base_port)
    schedule = []
    roles = {d: "control" for d in devices}
    summary = {"run": run, "seed": seed, "with_disaster": with_disaster, "devices": len(devices),
               "devices_per_gateway": {f"gw-{int(g):03d}": len(m) for g, m in gateways.items()}}

    if not with_disaster:
        phases = [("normal", 0, t(tools.draw_duration(rng, plan["normal_only_duration_range_s"])), 0)]
        summary.update(intensity=None, durations_s={"normal": phases[0][2]})
    else:
        states = plan["states"]
        durations = {s: t(tools.draw_duration(rng, plan["phase_duration_range_s"][s])) for s in states}
        # Na v2, cada fase tem uma só forma de evoluir.
        transitions = {s: tools.draw_transition(rng, next(iter(plan["transitions"][s].values())), durations[s], t)
                       for s in states[1:]}
        phases, start = [], 0
        for state in states:
            phases.append((state, start, start + durations[state], transitions.get(state, 0)))
            start += durations[state]
        begin, end = {p[0]: p[1] for p in phases}, {p[0]: p[2] for p in phases}
        intensity, epicenter, roles, intensities = tools.draw_affected(rng, plan, devices, gateways, "free", True)
        energy, network = plan["failures"]["energy"], plan["failures"]["network"]

        for d, i in intensities.items():
            for state in ("pre_disaster", "disaster"):
                schedule.append((begin[state], d, tools.phase_event(plan, state, i, transitions[state])))
            if roles[d] == "energy_failure":
                moment = begin["disaster"] + t(rng.randint(*energy["start_range_s"]))
                schedule.append((moment, d, tools.energy_failure(plan)))
                continue
            if roles[d] == "network_failure":
                duration = t(rng.randint(*network["duration_range_s"]))
                moment = begin["disaster"] + t(rng.randint(*network["start_range_s"]))
                moment = min(moment, end["disaster"] - duration - t(20))
                schedule.append((moment, d, tools.network_failure(plan, duration)))
            recovery = tools.phase_event(plan, "post_disaster", i, transitions["post_disaster"])
            schedule.append((begin["post_disaster"], d, recovery))
        summary.update(intensity=intensity, durations_s=durations, transitions_s=transitions, epicenter=epicenter)

    benign = tools.schedule_benign_events(rng, plan, list(devices), phases[0][2],
                                          *tools.draw_benign_counts(rng, plan, not with_disaster))
    count = Counter(roles.values())
    summary.update(roles={r: count[r] for r in tools.ROLES}, events=len(schedule) + len(benign),
                   benign_events=len(benign),
                   total_duration_s=phases[-1][2])
    return run, devices, gateways, schedule + benign, phases, roles, summary


def main():
    args = tools.generator_arguments(__doc__, FOLDER).parse_args()
    tools.require_simulator()
    plan = tools.load_plan(args.plan)
    seed = plan["seed"] if args.seed is None else args.seed
    base_port = plan["base_port"] if args.base_port is None else args.base_port

    summaries = []
    for number in range(1, plan["runs"] + 1):
        with_disaster = number <= plan["runs"] - plan["runs_without_disaster"]
        run, *data, summary = generate_run(plan, number, seed + number, with_disaster, args.time_scale, base_port)
        tools.write_run(args.output, run, plan, *data)
        summaries.append(summary)
        print(f"{run}: {summary['devices']} sensores, papéis {summary['roles']}, {summary['events']} eventos "
              f"({summary['benign_events']} benignos), {summary['total_duration_s']} s")
    tools.write_summary(args.output, plan, seed, args.time_scale, summaries)
    tools.check(args.output)


if __name__ == "__main__":
    main()
