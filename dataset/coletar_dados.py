"""Coleta execuções no IoTEventSim com os comandos do manual do simulador (referencias/Manual_IoTEventSim.pdf).

Cada programa do simulador roda como em um terminal próprio: sensores em lote (iot-sim-batch), um iot-gw por gateway e o
ev-man com o agendamento. Este script só os inicia na ordem certa, registra t0 e os encerra com Ctrl+C quando a última
fase termina. As execuções já coletadas são puladas: depois de uma interrupção, basta repetir o comando.

O broker MQTT precisa estar ativo em localhost:1883. O intervalo entre consultas e o aquecimento vêm do summary.json das
configurações.

Uso, na raiz do repositório:
    python3 -m dataset.coletar_dados cenarios/v3/configuracoes dataset/v3/coleta
"""

import argparse
import csv
import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
BIN = REPO / "iot-sim-main/.venv/bin"
BATCH_SIZE = 8
CONFIG_DIGEST = "configuracao_sha256.txt"  # resumo do que definiu cada coleta
PARTIAL = ".parcial"  # sufixo da pasta de uma execução ainda não terminada
RUN_SPACING_S = 5  # entre o início de duas execuções do mesmo lote
GATEWAY_SPACING_S = 2  # o nome do CSV do iot-gw usa o segundo atual
EXTRA_S = 20  # sensores e gateways continuam ligados depois do fim da última fase
SHUTDOWN_TIMEOUT_S = 60


class CollectionError(Exception):
    """Uma execução não pôde ser coletada."""


class RunsFailed(SystemExit):
    """Parte das execuções falhou; repetir a coleta refaz só essas."""


class Interrupted(Exception):
    """A coleta foi interrompida."""


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def files_digest(folder, paths):
    """Resumo SHA-256 dos nomes e do conteúdo de arquivos de folder, para saber se algum mudou."""
    digest = hashlib.sha256()
    for path in paths:
        digest.update(f"{path.relative_to(folder).as_posix()}\0".encode() + path.read_bytes() + b"\0")
    return digest.hexdigest()


def collection_timing(configs):
    """Intervalo entre consultas (ms) e aquecimento (s) da coleta, gravados no summary.json das configurações."""
    summary = read_json(configs / "summary.json")
    return summary["request_interval_ms"], summary["warmup_s"]


def config_digest(config):
    """Resumo do que define a coleta de uma execução: os arquivos dela, o intervalo entre consultas e o aquecimento."""
    files = files_digest(config, sorted(path for path in config.rglob("*") if path.is_file()))
    interval_ms, warmup_s = collection_timing(config.parent)
    return hashlib.sha256(f"{files} {interval_ms} {warmup_s}".encode()).hexdigest()


def check_same_configs(configs, raw):
    """Recusa coletas feitas com outra configuração de mesmo nome, que seriam rotuladas errado, ou com outros tempos."""
    def collected_with(config):
        path = raw / config.name / CONFIG_DIGEST
        return path.read_text(encoding="utf-8").strip() if path.exists() else None

    changed = [config.name for config in configs
               if (raw / config.name).is_dir() and collected_with(config) != config_digest(config)]
    if changed:
        raise SystemExit("As configurações, o intervalo entre consultas ou o aquecimento mudaram depois da coleta de "
                         f"{', '.join(changed)}. Apague essas pastas em {raw} para coletá-las de novo, ou volte às "
                         "configurações que elas usaram.")


def run_duration(config):
    """Segundos entre t0 e o fim da última fase."""
    with (config / "phases.csv").open(encoding="utf-8", newline="") as stream:
        return int(list(csv.DictReader(stream))[-1]["end_s"])


def shut_down(programs):
    """Envia Ctrl+C (SIGINT) aos programas e espera que terminem. Devolve os que precisaram ser forçados."""
    for program in programs:
        if program.poll() is None:
            program.send_signal(signal.SIGINT)
    forced = []
    for program in programs:
        try:
            program.wait(timeout=SHUTDOWN_TIMEOUT_S)
        except subprocess.TimeoutExpired:
            program.kill()
            program.wait()
            forced.append(Path(program.args[0]).name)
    return forced


def collect_run(config, folder, interval_ms, warmup_s, stop):
    """Coleta uma execução em folder. `stop` é o evento que pede a interrupção."""
    run, duration = config.name, run_duration(config)
    folder.mkdir(parents=True)
    (folder / CONFIG_DIGEST).write_text(config_digest(config) + "\n", encoding="utf-8")
    devices, gateways, event_manager = [], [], []

    def start(program, *arguments, log):
        # Uma sessão própria impede que o Ctrl+C do terminal chegue direto ao programa: quem o encerra é shut_down.
        with (folder / log).open("wb") as output:
            return subprocess.Popen([BIN / program, *arguments], cwd=folder, stdout=output, stderr=subprocess.STDOUT,
                                    env={**os.environ, "PYTHONUNBUFFERED": "1"}, start_new_session=True)

    def wait(seconds):
        end = time.monotonic() + seconds
        while (remaining := end - time.monotonic()) > 0:
            if stop.wait(min(1, remaining)):
                raise Interrupted
            for program in devices + gateways:
                if program.poll() is not None:
                    raise CollectionError(f"{Path(program.args[0]).name} terminou antes da hora; ver os .log em "
                                          f"{folder}")

    try:
        # Terminal 1: sensores
        devices.append(start("iot-sim-batch", "--config-dir", config / "devices", "--log-level", "INFO",
                             log="batch.log"))
        wait(3)

        # Terminais 2 e 3: um gateway por lista. O tópico tem um só nível depois de /gw/, para o mapa do simulador
        # (iot-sim-main/web/index.html, tópico /gw/+/) mostrar a coleta.
        for device_list in sorted(config.glob("devices-*.json")):
            number = f"{int(device_list.stem.removeprefix('devices-')):03d}"
            gateways.append(start("iot-gw", "-i", str(interval_ms), "-d", device_list, "-b", "localhost:1883",
                                  "-t", f"/gw/{run}-{number}/", log=f"gw-{number}.log"))
            wait(GATEWAY_SPACING_S)

        # Aquecimento: o gateway só grava um sensor depois da primeira resposta válida. Com 1% de perda no estado
        # normal, a primeira consulta pode terminar em timeout (15 s) e não ser gravada; a espera deixa essas perdas
        # fora do ciclo.
        wait(warmup_s)

        # Terminal 4: instante zero e coordenador de eventos
        (folder / "t0_ns.txt").write_text(f"{time.time_ns()}\n", encoding="utf-8")
        event_manager.append(start("ev-man", config / "schedule.json", log="evman.log"))
        print(f"[{run}] t0 registrado; coleta de {duration} s", flush=True)
        wait(duration + EXTRA_S)
    finally:
        # Os gateways primeiro, para completarem os CSVs com os sensores ainda ligados.
        forced = [name for programs in (gateways, devices, event_manager) for name in shut_down(programs)]
    if forced:
        raise CollectionError(f"não encerrou com Ctrl+C: {', '.join(forced)}")


def check_environment():
    """Para com uma explicação se faltar o simulador ou o broker."""
    if not (BIN / "iot-gw").exists():
        raise SystemExit("Simulador não encontrado. Instale com: python3 reproduzir.py simulador")
    try:
        socket.create_connection(("127.0.0.1", 1883), timeout=3).close()
    except OSError:
        raise SystemExit("Inicie o broker antes: sudo systemctl start mosquitto") from None


def collect_all(configs, raw, batch_size=BATCH_SIZE):
    """Coleta, em lotes, as execuções de configs que ainda não estão em raw."""
    configs, raw = Path(configs).resolve(), Path(raw).resolve()
    runs = sorted(p for p in configs.glob("run-*") if p.is_dir())
    if not runs:
        raise SystemExit(f"Nenhuma execução em {configs}.")
    summary = read_json(configs / "summary.json")
    interval_ms, warmup_s = summary["request_interval_ms"], summary["warmup_s"]
    check_same_configs(runs, raw)
    pending = [c for c in runs if not (raw / c.name).exists()]
    if not pending:
        print(f"As {len(runs)} execuções já estão em {raw}.")
        return
    check_environment()
    for leftover in raw.glob(f"run-*{PARTIAL}"):
        shutil.rmtree(leftover)

    stop, errors = threading.Event(), {}

    def collect(config):
        partial = raw / (config.name + PARTIAL)
        try:
            collect_run(config, partial, interval_ms, warmup_s, stop)
            partial.rename(raw / config.name)  # só recebe o nome definitivo quando termina
            print(f"[{config.name}] coleta encerrada", flush=True)
        except Interrupted:
            pass
        except Exception as error:
            errors[config.name] = error
            print(f"[{config.name}] FALHOU: {error}", flush=True)

    def interrupt(*_):
        raise KeyboardInterrupt

    # Com um tratamento próprio, os programas iniciados aqui recebem o Ctrl+C mesmo que esta coleta rode em segundo
    # plano, situação em que o shell manda ignorar o sinal.
    previous = {s: signal.signal(s, interrupt) for s in (signal.SIGINT, signal.SIGTERM)}
    batches = [pending[i:i + batch_size] for i in range(0, len(pending), batch_size)]
    minutes = [(max(map(run_duration, batch)) + warmup_s + EXTRA_S + 10 + RUN_SPACING_S * len(batch)) // 60 + 1
               for batch in batches]
    print(f"{len(pending)} execuções para coletar, cerca de {sum(minutes) // 60}h{sum(minutes) % 60:02d}. "
          "Ctrl+C interrompe; repetir o comando continua de onde parou.", flush=True)
    try:
        for number, batch in enumerate(batches, 1):
            print(f"Lote {number} de {len(batches)}: {len(batch)} execuções, cerca de {minutes[number - 1]} min",
                  flush=True)
            with ThreadPoolExecutor(len(batch)) as pool:
                try:
                    futures = []
                    for config in batch:
                        futures.append(pool.submit(collect, config))
                        time.sleep(RUN_SPACING_S)
                    for future in futures:
                        future.result()
                except KeyboardInterrupt:
                    for s in previous:
                        signal.signal(s, lambda *_: None)  # um segundo Ctrl+C não atrapalha o encerramento
                    print("\nInterrompendo: encerrando os programas do simulador.", flush=True)
                    stop.set()
                    raise
    except KeyboardInterrupt:
        print("Interrompido. Para continuar de onde parou, repita o mesmo comando.")
        raise SystemExit(130) from None
    finally:
        for s, handler in previous.items():
            signal.signal(s, handler)
    if errors:
        raise RunsFailed(f"Coleta não concluída: {', '.join(sorted(errors))}. Repita o mesmo comando para refazê-la.")
    print(f"{len(pending)} execuções coletadas em {raw}.")


def positive(text):
    """Tipo de argumento: inteiro a partir de 1."""
    value = int(text)
    if value < 1:
        raise argparse.ArgumentTypeError("deve ser pelo menos 1")
    return value


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("configs", type=Path, help="Pasta com as execuções (run-01, run-02, ...) e o summary.json")
    parser.add_argument("raw", type=Path, help="Onde ficam os registros brutos, com uma subpasta para cada execução")
    parser.add_argument("--batch-size", type=positive, default=BATCH_SIZE,
                        help="Execuções simultâneas (padrão: %(default)s)")
    args = parser.parse_args()
    collect_all(args.configs, args.raw, args.batch_size)


if __name__ == "__main__":
    main()
