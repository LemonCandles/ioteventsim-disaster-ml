"""Atributos de janela temporal por sensor e por gateway.

Cada consulta é decidida no instante em que seu resultado fica conhecido: na chegada da resposta, se ela foi
válida, ou ao fim do timeout de 15 s, se falhou (um limite conservador, porque uma resposta 5.03 chega antes).
Os atributos de janela resumem apenas as consultas cujo resultado já era conhecido nesse instante, em uma janela
anterior (60 s na configuração principal; outros tamanhos podem ser pedidos), do mesmo sensor e de todos
os sensores do mesmo gateway. Nenhuma informação posterior à decisão é usada.
"""

import numpy as np
import pandas as pd

from comum import carregar_dados, ler_registro, ler_resumo, nome_execucao

JANELAS_FINAIS = (60,)  # janelas, em segundos, da configuração recomendada; usadas por avaliar_dataset.py
TIMEOUT_S = 15  # DEVICE_TIMEOUT do iot-gw (iot-sim-main/src/iot_sim/gw.py)

# Atributos da janela de 60 s, a principal, separados pelos mesmos grupos usados nas comparações.
JANELA_SENSORES = ["temp_media_60s", "gw_temp_media_60s", "gw_temp_max_60s"]
JANELA_REDE = ["latencia_media_60s", "disponibilidade_60s", "gw_latencia_mediana_60s", "gw_falhas_60s"]
JANELA_BATERIA = ["gw_taxa_bateria_media_60s"]

POR_SENSOR = {"temp_media": ("temperature", "mean"), "latencia_media": ("latency_ms", "mean"),
              "disponibilidade": ("available", "mean")}
POR_GATEWAY = {"gw_temp_media": ("temperature", "mean"), "gw_temp_max": ("temperature", "max"),
               "gw_latencia_mediana": ("latency_ms", "median"), "gw_falhas": ("falha", "mean"),
               "gw_taxa_bateria_media": ("battery_rate_pp_min", "mean")}


def colunas_janela(segundos):
    """Nomes dos atributos de uma janela de ``segundos``, na ordem de JANELA_SENSORES + JANELA_REDE + JANELA_BATERIA."""
    return [coluna.replace("_60s", f"_{segundos}s") for coluna in JANELA_SENSORES + JANELA_REDE + JANELA_BATERIA]


def instante_decisao(dados):
    """Instante (ns) em que o resultado da consulta fica conhecido."""
    limite = dados["sent_time"].astype("int64") + TIMEOUT_S * 1_000_000_000
    return dados["receipt_time"].astype("Float64").fillna(limite.astype("Float64")).astype("int64")


def _rolar(grupo, calculos, segundos):
    """Aplica as agregações na janela (t - segundos, t], na ordem do instante de decisão."""
    ordenado = grupo.sort_values("decisao")
    serie = ordenado.set_index(pd.to_datetime(ordenado["decisao"]))
    janela = serie.rolling(f"{segundos}s", closed="right")
    valores = {f"{nome}_{segundos}s": getattr(janela[coluna], funcao)().to_numpy()
               for nome, (coluna, funcao) in calculos.items()}
    return pd.DataFrame(valores, index=ordenado.index)


# Medidas de mudança: média na janela recente (t - s, t] menos a média na janela anterior (t - 2s, t - s].
MUDANCA_SENSOR = {"mudanca_temp": "temperature", "mudanca_latencia": "latency_ms"}
MUDANCA_GATEWAY = {"gw_mudanca_temp": "temperature", "gw_mudanca_latencia": "latency_ms", "gw_mudanca_falhas": "falha"}


def colunas_mudanca(segundos):
    """Nomes das medidas de mudança para uma janela de ``segundos``."""
    return [f"{nome}_{segundos}s" for nome in [*MUDANCA_SENSOR, *MUDANCA_GATEWAY]]


def _mudanca(grupo, calculos, segundos):
    """Diferença entre a média de (t - s, t] e a de (t - 2s, t - s], com as somas e contagens das duas janelas."""
    ordenado = grupo.sort_values("decisao")
    serie = ordenado.set_index(pd.to_datetime(ordenado["decisao"]))
    recente, dupla = (serie.rolling(f"{s}s", closed="right") for s in (segundos, 2 * segundos))
    valores = {}
    for nome, coluna in calculos.items():
        soma, n = recente[coluna].sum().to_numpy(), recente[coluna].count().to_numpy()
        soma2, n2 = dupla[coluna].sum().to_numpy(), dupla[coluna].count().to_numpy()
        with np.errstate(invalid="ignore", divide="ignore"):
            mudanca = soma / n - (soma2 - soma) / (n2 - n)
        valores[f"{nome}_{segundos}s"] = np.where((n > 0) & (n2 > n), mudanca, np.nan)
    return pd.DataFrame(valores, index=ordenado.index)


def adicionar_atributos_janela(dados, segundos=(60,), mudanca=()):
    """Devolve uma cópia de ``dados`` com os atributos de janela por sensor e por gateway, para cada tamanho em
    ``segundos``, e as medidas de mudança para cada tamanho em ``mudanca``."""
    dados = dados.copy()
    dados["decisao"] = instante_decisao(dados)
    dados["falha"] = 1.0 - dados["available"]
    por_sensor, por_gateway = (dados.groupby(["run_id", chave], sort=False) for chave in ("device_id", "gateway_id"))
    partes = []
    for tamanhos, calcular, do_sensor, do_gateway in ((segundos, _rolar, POR_SENSOR, POR_GATEWAY),
                                                      (mudanca, _mudanca, MUDANCA_SENSOR, MUDANCA_GATEWAY)):
        for s in tamanhos:
            for grupos, calculos in ((por_sensor, do_sensor), (por_gateway, do_gateway)):
                partes.append(pd.concat(calcular(grupo, calculos, s) for _, grupo in grupos))
    return pd.concat([dados.drop(columns=["decisao", "falha"]), *partes], axis=1)


def carregar_com_janelas(versao, segundos=(60,), mudanca=()):
    """Lê ``dataset/<versao>``, calcula os atributos de janela com todas as respostas e só então retira as que
    cruzaram uma fronteira de fase (``crossed_phase = 1``).

    Essas respostas ficam fora do treino e do teste, como pede a rotulação, mas um gateway real as usaria nas
    janelas das consultas seguintes; por isso elas entram no cálculo das janelas. Acrescenta ``run`` (o nome da
    execução, para separar treino e teste) e ``y`` (o rótulo como texto).
    """
    dados = adicionar_atributos_janela(carregar_dados(versao, incluir_cruzamentos=True), segundos, mudanca)
    dados = dados[dados["crossed_phase"] == 0].reset_index(drop=True)
    return dados.assign(run=nome_execucao(dados["run_id"]), y=dados["label"].astype(str))


def carregar_com_roteiro(versao, segundos=(60,), mudanca=()):
    """``carregar_com_janelas`` com colunas do roteiro, só para dividir as execuções e analisar os erros.

    ``ordem_fase`` é a posição da fase na execução, a partir de 0, e ``desde_inicio_s``, o tempo desde o início dela. Na
    v3 entram também ``composition``, ``repetition``, ``intensity`` e ``intensity_level``. Nenhuma pode ser atributo:
    ``comum.conferir_atributos`` recusa.
    """
    dados = carregar_com_janelas(versao, segundos, mudanca)
    resumo = ler_resumo(versao)
    for campo in ("composition", "repetition", "intensity", "intensity_level"):
        if campo in resumo[0]:
            dados[campo] = dados["run"].map({execucao["run"]: execucao[campo] for execucao in resumo})
    for execucao in ler_registro(versao)["executions"]:
        for ordem, (_, inicio, fim) in enumerate(execucao["phase_sequence"]):
            nesta = (dados["run_id"] == execucao["run_id"]) & dados["elapsed_s"].between(inicio, fim, inclusive="left")
            dados.loc[nesta, "ordem_fase"] = ordem
            dados.loc[nesta, "desde_inicio_s"] = dados.loc[nesta, "elapsed_s"] - inicio
    assert dados["ordem_fase"].notna().all(), "há consultas fora das fases do roteiro"
    return dados
