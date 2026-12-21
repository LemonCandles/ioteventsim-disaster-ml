"""Cenário e configurações de um dataset próprio, usados pelas etapas cenario e dataset do reproduzir.py.

A pasta do dataset guarda uma cópia do plano (disaster-plan.json) e dos modelos que ele cita (modelos/). O gerador da v3
grava as configurações, e opcoes.txt registra as opções e o resumo do cenário usados, para uma coleta interrompida só
continuar com os mesmos.
"""

import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from cenarios.ferramentas_cenarios import read_json
from dataset.coletar_dados import REPO, files_digest

PLAN = REPO / "cenarios/v3/disaster-plan.json"
OPTIONS_FILE = "opcoes.txt"
NEW_REPETITIONS = 3  # repetições de um cenário novo: 24 execuções, cerca de 1h10 de coleta


def copy_scenario(plan, folder, new=False):
    """Copia um plano e os modelos que ele cita para folder, com os caminhos apontando para a cópia.

    Um cenário novo (``new``) recebe menos repetições e outros nome e semente, para não repetir as execuções da v3.
    """
    if not plan.is_file():
        raise SystemExit(f"Plano não encontrado: {plan}")
    text, content = plan.read_text(encoding="utf-8"), read_json(plan)
    try:
        references = {content["device_model"], *content["event_models"].values()}
    except KeyError as error:
        raise SystemExit(f"{plan}: falta o campo {error}.") from None
    (folder / "modelos").mkdir(parents=True, exist_ok=True)
    for reference in references:
        # Um plano copiado sozinho para outra pasta usa os modelos do projeto.
        options = plan.parent / reference, REPO / "cenarios/modelos" / Path(reference).name
        source = next((p for p in options if p.is_file()), None)
        if source is None:
            raise SystemExit(f"{plan}: arquivo não encontrado: {reference}")
        shutil.copyfile(source, folder / "modelos" / source.name)
        text = text.replace(json.dumps(reference), json.dumps(f"modelos/{source.name}"))
    if new:
        # Troca só estes campos no texto, para manter a formatação do plano. O nome pode ter vírgulas e aspas.
        for field, value in (("name", json.dumps(folder.name, ensure_ascii=False)),
                             ("seed", random.SystemRandom().randrange(10**7, 10**8)), ("repetitions", NEW_REPETITIONS)):
            text = re.sub(rf'("{field}": )("(\\.|[^"\\])*"|[^,\n]+)', lambda m, value=value: f"{m[1]}{value}", text,
                          count=1)
    (folder / "disaster-plan.json").write_text(text, encoding="utf-8")


def scenario_digest(folder):
    """Resumo do plano e dos modelos de uma pasta, para saber se algo mudou."""
    return files_digest(folder, [folder / "disaster-plan.json", *sorted((folder / "modelos").glob("*.json"))])


def select_test_runs(configs):
    """Deixa só duas execuções sem desastre: com as fases encurtadas, as falhas de energia e de rede não cabem."""
    runs = read_json(configs / "summary.json")["runs"]
    chosen = [r["run"] for r in runs if "disaster" not in r["states"]][:2]
    if not chosen:
        raise SystemExit("O --test usa sequências sem desastre, e este plano não tem nenhuma. Confira a instalação com "
                         "outra pasta, sem --plan: python3 reproduzir.py dataset teste --test")
    for config in configs.glob("run-*"):
        if config.name not in chosen:
            shutil.rmtree(config)


def check_resume(folder, plan, options):
    """Recusa continuar um dataset se as opções ou o cenário mudaram: misturaria configurações diferentes."""
    previous, _, digest = (folder / OPTIONS_FILE).read_text(encoding="utf-8").strip("\n").rpartition("\n")
    if previous != " ".join(options):
        raise SystemExit(f"{folder} foi criada com outras opções ({previous or 'nenhuma'}). Repita as mesmas ou use "
                         "outra pasta.")
    changed = scenario_digest(folder) != digest
    if plan and not changed:
        with tempfile.TemporaryDirectory() as other:
            copy_scenario(plan.resolve(), Path(other))
            changed = scenario_digest(Path(other)) != digest
    if changed:
        raise SystemExit(f"O cenário mudou depois que o dataset de {folder} foi começado. Crie outra pasta com a "
                         "versão nova: python3 reproduzir.py cenario OUTRA_PASTA --plan "
                         f"{plan or folder / 'disaster-plan.json'}")


def generate_scenarios(folder, plan, options, test):
    """Gera as configurações de um dataset novo e registra as opções e o cenário usados."""
    own_plan, configs = folder / "disaster-plan.json", folder / "configuracoes"
    copied = not own_plan.exists()
    if plan and not copied:
        raise SystemExit(f"{folder} já tem um disaster-plan.json. Tire o --plan para usá-lo ou escolha outra pasta.")
    if copied:
        copy_scenario((plan or PLAN).resolve(), folder, new=not plan)
    shutil.rmtree(configs, ignore_errors=True)  # sobras de uma geração que não terminou
    try:
        with (folder / "cenarios.txt").open("w", encoding="utf-8") as output:
            subprocess.run([sys.executable, "-m", "cenarios.v3.gerar_cenarios", "--plan", own_plan, "--output", configs,
                            *options], cwd=REPO, stdout=output, check=True)
    except subprocess.CalledProcessError:
        if copied:  # sem a cópia recusada, o mesmo comando serve depois de corrigir o plano original
            own_plan.unlink()
            shutil.rmtree(folder / "modelos")
        raise SystemExit("Nada foi coletado. Corrija o cenário e repita o comando.") from None
    if test:
        select_test_runs(configs)
    print(f"Cenários gerados: {len(list(configs.glob('run-*')))} execuções (detalhes em cenarios.txt)")
    (folder / OPTIONS_FILE).write_text(f"{' '.join(options)}\n{scenario_digest(folder)}\n", encoding="utf-8")
