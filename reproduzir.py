"""Reproduz o trabalho por etapas.

Uso: python3 reproduzir.py ETAPA [VERSAO]

VERSAO vale para cenarios, coleta e organizar: v1, v2, v3 (padrão), v3_ineditas ou todas. A v1 tem uma única
configuração, escrita à mão, e por isso não passa pela etapa cenarios. A v3_ineditas usa o gerador da v3 com outro
plano.

Todo o trabalho, da coleta aos resultados: python3 reproduzir.py coleta todas && python3 reproduzir.py resultados
"""

import argparse
import json
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from cenarios.ferramentas_cenarios import read_json
from dataset.coletar_dados import BATCH_SIZE, RunsFailed, check_environment, collect_all, files_digest, positive
from dataset.organizar_dados import FIELDS, VERSIONS

REPO = Path(__file__).resolve().parent
SIMULATOR = REPO / "iot-sim-main"
SIMULATOR_URL = "https://github.com/paulo-coelho/iot-sim.git"
SIMULATOR_COMMIT = "87015b644e5dc868efe7b8aa7fe48c98a9172291"  # versão de todas as coletas
PLAN = REPO / "cenarios/v3/disaster-plan.json"
OPTIONS_FILE = "opcoes.txt"  # opções e resumo do cenário de um dataset próprio
TEST_TIME_SCALE = 0.3
NEW_REPETITIONS = 3  # repetições de um cenário novo: 24 execuções, cerca de 1h10 de coleta
NOTEBOOKS = ("01", "02", "03", "04", "05", "06")


def run(*command, **options):
    """Executa um comando e para tudo se ele falhar. Em um Ctrl+C, espera o comando terminar de se encerrar."""
    sys.stdout.flush()
    process = subprocess.Popen(list(map(str, command)), **options)
    try:
        status = process.wait()
    except KeyboardInterrupt:
        process.wait()
        raise
    if status:
        raise SystemExit(status)


def keep_awake():
    """Impede que o computador suspenda enquanto este programa estiver rodando (só em sistemas com systemd)."""
    if shutil.which("systemd-inhibit"):
        subprocess.Popen(["systemd-inhibit", "--what=idle:sleep", "--who=reproduzir.py",
                          "--why=Etapa longa em andamento", "tail", f"--pid={os.getpid()}", "-f", "/dev/null"],
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)


def run_module(module, *arguments, **options):
    """Executa um módulo do projeto com o mesmo Python, a partir da raiz, de onde os imports partem."""
    run(sys.executable, "-m", module, *arguments, cwd=REPO, **options)


def run_in_models(*command, **options):
    """Executa um comando no ambiente dos notebooks (modelos/pyproject.toml), que o uv cria ou atualiza."""
    run("uv", "run", "--locked", "--project", REPO / "modelos", *command, **options)


def simulador():
    """Baixa o simulador na versão usada e instala o ambiente dele."""
    if not SIMULATOR.exists():
        run("git", "clone", SIMULATOR_URL, SIMULATOR)
    run("git", "-C", SIMULATOR, "checkout", "--quiet", SIMULATOR_COMMIT)
    run("uv", "venv", "--python", "3.12", cwd=SIMULATOR)
    run("uv", "pip", "install", ".", cwd=SIMULATOR)


def cenarios(version):
    """Gera de novo as configurações de uma versão. A v3_ineditas usa o gerador da v3 com outro plano."""
    if version == "v1":
        raise SystemExit("A configuração da v1 foi escrita à mão: cenarios/v1/configuracoes.")
    folder = REPO / "cenarios" / version
    run_module(f"cenarios.{version.removesuffix('_ineditas')}.gerar_cenarios",
               "--plan", folder / "disaster-plan.json", "--output", folder / "configuracoes")


def set_rejected_aside(configs, raw):
    """Confere as coletas e move as reprovadas para raw/reprovadas/, onde ficam registradas. Devolve os nomes delas."""
    with tempfile.TemporaryDirectory() as output:
        report = subprocess.run([sys.executable, "-m", "dataset.organizar_dados", "--configs", configs, "--raw", raw,
                                 "--output", output], cwd=REPO, capture_output=True, text=True)
        record = Path(output) / "execucao.json"
        if not record.exists():
            raise SystemExit(f"Não foi possível conferir {raw}:\n{report.stdout}{report.stderr}")
        executions = read_json(record)["executions"]
    rejected = []
    for execution in executions:
        if execution["status"] == "completed":
            continue
        run_id = execution["run_id"]
        name = run_id.rsplit("-", 1)[0]
        failed = [check for check, passed in execution["checks"].items() if not passed]
        reason = execution["check_details"].get("error")
        print(f"[{run_id}] reprovada na conferência: {', '.join(failed)}{f' ({reason})' if reason else ''}", flush=True)
        (raw / "reprovadas").mkdir(exist_ok=True)
        # Sem o t0, duas reprovações da mesma execução teriam o mesmo nome.
        options = (raw / "reprovadas" / f"{run_id}{suffix}" for suffix in ("", *(f"-{n}" for n in range(2, 100))))
        (raw / name).rename(next(path for path in options if not path.exists()))
        rejected.append(name)
    return rejected


def collect_checked(configs, raw, batch_size=BATCH_SIZE):
    """Coleta e confere. As execuções que falharem ou forem reprovadas são coletadas mais uma vez."""
    for attempt in (1, 2):
        try:
            collect_all(configs, raw, batch_size)
        except RunsFailed as error:
            problem = str(error)
        else:
            rejected = set_rejected_aside(configs, raw)
            if not rejected:
                return
            problem = f"Reprovadas na conferência: {', '.join(rejected)}. Repita o mesmo comando para refazê-las."
        if attempt == 1:
            print(f"{problem} Segunda tentativa.", flush=True)
    raise SystemExit(problem)


def coleta(*versions):
    """Coleta as versões em sequência. Uma falha não impede as seguintes: elas rodam, e o erro é informado no fim."""
    check_environment()
    failures = []
    for version in versions:
        print(f"== Coleta da {version}", flush=True)
        try:
            collect_checked(REPO / "cenarios" / version / "configuracoes", REPO / "dataset" / version / "coleta")
        except SystemExit as error:
            if error.code == 130:  # Ctrl+C
                raise
            print(error, flush=True)
            failures.append(version)
    if failures:
        raise SystemExit(f"Coleta incompleta: {', '.join(failures)}. Repita o comando para refazer só o que falta.")
    print("Todas as execuções foram coletadas e aprovadas na conferência.")


def organizar(version):
    """Transforma as coletas de uma versão no dataset rotulado."""
    run_module("dataset.organizar_dados", version)


def check_dataset(folder, remedy):
    """Para com uma explicação se a pasta não tiver um dataset pronto, no formato atual e aprovado na conferência."""
    table, record = folder / "dataset.csv", folder / "execucao.json"
    if not table.is_file() or not record.is_file():
        raise SystemExit(f"{folder} não tem um dataset pronto. {remedy}")
    with table.open(encoding="utf-8") as stream:
        if stream.readline().strip().split(",") != FIELDS:
            raise SystemExit(f"{table} está em um formato antigo. {remedy}")
    executions = read_json(record)["executions"]
    rejected = [execution["run_id"] for execution in executions if execution["status"] != "completed"]
    if rejected:
        raise SystemExit(f"{folder} tem execuções reprovadas na conferência: {', '.join(rejected)}. {remedy}")


def check_version(version):
    check_dataset(REPO / "dataset" / version,
                  f"Use as etapas coleta e organizar: python3 reproduzir.py coleta {version}, depois organizar "
                  f"{version}.")


def modelos(numbers=()):
    """Executa os notebooks pedidos (todos, se nenhum for informado), sempre na ordem."""
    # Os notebooks leem todas as versões: conferir antes evita descobrir a falta depois de horas de execução.
    for version in VERSIONS:
        check_version(version)
    for notebook in sorted((REPO / "modelos").glob("0*.ipynb")):
        if not numbers or notebook.name[:2] in numbers:
            print(f"Executando {notebook.name}")
            run_in_models("jupyter", "nbconvert", "--to", "notebook", "--execute", "--inplace",
                          "--ExecutePreprocessor.timeout=28800", notebook)


def resultados():
    """Organiza todas as versões e executa os notebooks."""
    for version in VERSIONS:
        organizar(version)
    modelos()


def testes():
    """Testes automáticos do projeto, no ambiente dos notebooks. Não usam o simulador nem os datasets publicados."""
    run_in_models("python", "-m", "unittest", "discover", "--start-directory", "testes", "--pattern", "testar_*.py",
                  cwd=REPO, env={**os.environ, "PYTHONPATH": os.pathsep.join(map(str, (REPO, REPO / "modelos")))})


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
        # Troca só estes campos no texto, para manter a formatação do plano.
        for field, value in (("name", json.dumps(folder.name, ensure_ascii=False)),
                             ("seed", random.SystemRandom().randrange(10**7, 10**8)), ("repetitions", NEW_REPETITIONS)):
            text = re.sub(rf'("{field}": )[^,\n]+', lambda m, value=value: f"{m[1]}{value}", text, count=1)
    (folder / "disaster-plan.json").write_text(text, encoding="utf-8")


def scenario_digest(folder):
    """Resumo do plano e dos modelos de uma pasta, para saber se algo mudou."""
    return files_digest(folder, [folder / "disaster-plan.json", *sorted((folder / "modelos").glob("*.json"))])


def cenario(args):
    """Prepara uma pasta com o plano e os modelos para editar."""
    folder = args.folder.resolve()
    if (folder / "disaster-plan.json").exists():
        raise SystemExit(f"{folder} já tem um cenário. Use outra pasta.")
    copy_scenario(args.plan.resolve(), folder, new=True)
    print(f"""Cenário criado em {folder}. Edite:
  disaster-plan.json   sequências de fases, durações, intensidades, sensores, falhas e repetições
  modelos/             valores de cada fase (event-*.json) e do sensor normal (device-model.json)
O que cada campo faz: referencias/documentacao.md, seção 2.7.

Depois:
  python3 reproduzir.py dataset {args.folder}   confere o plano, coleta e gera o dataset
  python3 reproduzir.py avaliar {args.folder}   testa nele os modelos treinados na v3""")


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


def generator_options(args):
    """Opções do gerador de cenários pedidas na etapa dataset."""
    values = {"--repetitions": 1 if args.test else args.repetitions, "--seed": args.seed, "--base-port": args.base_port,
              "--time-scale": TEST_TIME_SCALE if args.test else None}
    return [str(part) for option, value in values.items() if value is not None for part in (option, value)]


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
            run_module("cenarios.v3.gerar_cenarios", "--plan", own_plan, "--output", configs, *options, stdout=output)
    except SystemExit:
        if copied:  # sem a cópia recusada, o mesmo comando serve depois de corrigir o plano original
            own_plan.unlink()
            shutil.rmtree(folder / "modelos")
        raise SystemExit("Nada foi coletado. Corrija o cenário e repita o comando.") from None
    if test:
        select_test_runs(configs)
    print(f"Cenários gerados: {len(list(configs.glob('run-*')))} execuções (detalhes em cenarios.txt)")
    (folder / OPTIONS_FILE).write_text(f"{' '.join(options)}\n{scenario_digest(folder)}\n", encoding="utf-8")


def dataset(args):
    """Gera um dataset novo: cenários -> coleta no simulador -> CSV rotulado."""
    folder, options = args.folder.resolve(), generator_options(args)
    if not (SIMULATOR / ".venv/bin/iot-gw").exists():
        print("Simulador não encontrado; instalando a versão usada no projeto.")
        simulador()
    if (folder / OPTIONS_FILE).exists():
        check_resume(folder, args.plan, options)
        print(f"Retomando {folder}")
    else:
        generate_scenarios(folder, args.plan, options, args.test)

    configs, raw = folder / "configuracoes", folder / "coleta"
    collect_checked(configs, raw, args.batch_size)
    run_module("dataset.organizar_dados", "--configs", configs, "--raw", raw, "--output", folder)
    print(f"Pronto: {folder / 'dataset.csv'}")
    print(f"Arquivos em {folder}: dataset.csv (o dataset), execucao.json (conferência), configuracoes/ (cenários) e "
          "coleta/ (registros brutos).")


def avaliar(args):
    """Testa em um dataset próprio os modelos treinados na v3."""
    folder = args.folder.resolve()
    check_dataset(folder, f"Use a etapa dataset, que refaz só o que falta: python3 reproduzir.py dataset {args.folder}")
    if not (folder / "configuracoes/summary.json").is_file():
        raise SystemExit(f"Falta {folder / 'configuracoes/summary.json'}, gravado pela etapa dataset.")
    check_version("v3")
    run_in_models("python", REPO / "modelos/avaliar_dataset.py", folder)


def per_version(stage, versions_of_all=VERSIONS):
    """Etapa que roda para uma versão ou, com ``todas``, para cada uma de versions_of_all."""
    def stage_function(args):
        for version in versions_of_all if args.version == "todas" else (args.version,):
            stage(version)
    return stage_function


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    stages = parser.add_subparsers(dest="stage", metavar="ETAPA", required=True)

    def add_stage(name, function, help_text, long=False, **options):
        """Uma etapa: ``function`` recebe os argumentos, e ``long`` impede que o computador suspenda."""
        stage = stages.add_parser(name, help=help_text, **options)
        stage.set_defaults(function=function, long=long)
        return stage

    own = add_stage("cenario", cenario, "cria uma pasta com um cenário para editar")
    own.add_argument("folder", type=Path, metavar="PASTA", help="onde criar o cenário; pode ser fora do repositório")
    own.add_argument("--plan", type=Path, default=PLAN, metavar="ARQUIVO", help="plano de partida (padrão: o da v3)")

    new = add_stage("dataset", dataset, "gera um dataset novo em uma pasta à parte, sem mexer nos publicados (opções: "
                    "dataset --help)", long=True,
                    description="Gera um dataset novo: cenários, coleta no simulador e CSV rotulado. Se for "
                                "interrompido, repita o mesmo comando: as execuções já coletadas são mantidas.")
    new.add_argument("folder", type=Path, metavar="PASTA",
                     help="pasta criada por cenario ou uma nova, que recebe um cenário com as regras da v3 e outra "
                          "semente")
    new.add_argument("--plan", type=Path, metavar="ARQUIVO", help="usa este plano em uma pasta nova")
    new.add_argument("--repetitions", type=positive, metavar="N",
                     help="execuções de cada composição (padrão: as do plano; com 1, são 8 execuções em cerca de "
                          "25 min)")
    new.add_argument("--seed", type=int, metavar="S", help="outra semente gera outros cenários (padrão: a do plano)")
    new.add_argument("--test", action="store_true",
                     help="confere a instalação em cerca de 8 min, com duas execuções encurtadas; não serve para "
                          "análise")
    new.add_argument("--base-port", type=positive, metavar="P",
                     help="primeira faixa de portas dos sensores (padrão: a do plano)")
    new.add_argument("--batch-size", type=positive, default=BATCH_SIZE, metavar="N",
                     help="execuções simultâneas (padrão %(default)s); reduza se o computador ficar lento")

    evaluation = add_stage("avaliar", avaliar, "testa em um dataset próprio os modelos treinados na v3")
    evaluation.add_argument("folder", type=Path, metavar="PASTA", help="pasta criada por dataset")

    add_stage("resultados", lambda args: resultados(), "organiza todas as versões e executa os notebooks, a partir das "
              "coletas que já estão em dataset/", long=True)
    add_stage("simulador", lambda args: simulador(), "baixa o IoTEventSim na versão usada e instala seu ambiente")
    for name, function, help_text in (
            # A configuração da v1 foi escrita à mão.
            ("cenarios", per_version(cenarios, VERSIONS[1:]), "gera de novo as configurações (a mesma semente produz "
             "os mesmos arquivos); requer o simulador, o jq e o bc"),
            ("coleta", lambda args: coleta(*(VERSIONS if args.version == "todas" else (args.version,))),
             "executa no simulador as coletas que faltam: cerca de 3h30 na v3 e 2 h na v3_ineditas (requer o Mosquitto "
             "ativo)"),
            ("organizar", per_version(organizar), "transforma as coletas brutas no dataset rotulado")):
        stage = add_stage(name, function, help_text, long=name == "coleta")
        stage.add_argument("version", nargs="?", default="v3", choices=(*VERSIONS, "todas"), metavar="VERSAO")
    notebooks = add_stage("modelos", lambda args: modelos(args.numbers), "executa os notebooks, cerca de 7 h na "
                          "primeira vez; os treinos ficam guardados em modelos/.previsoes/ e não são refeitos se nada "
                          "mudar", long=True)
    notebooks.add_argument("numbers", nargs="*", metavar="NOTEBOOK", choices=NOTEBOOKS,
                           help="só estes, como 05 06 (padrão: todos)")
    add_stage("testes", lambda args: testes(), "confere o código do projeto em menos de 1 min, sem simulador nem "
              "coleta")
    return parser


def main():
    args = build_parser().parse_args()
    if args.long:
        keep_awake()
    args.function(args)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        raise SystemExit(130) from None
