"""Tempo até reconhecer cada fase e alarmes falsos por hora, a partir das previsões.

**Reconhecer uma fase.** Um sensor reconhece a fase quando três consultas seguidas dele, dentro dela, são previstas
corretamente. O atraso vai do início da fase até o resultado da terceira consulta ser conhecido (a resposta ou o
timeout). Com uma consulta a cada 5 s, o menor valor possível fica entre 10 e 15 s. Só contam fases que começam depois
de uma mudança. Uma fase que nunca é reconhecida não é descartada: entra na mediana como maior que todas as outras e tem
a própria porcentagem.

**Alarme falso.** Três ou mais consultas seguidas de um sensor, na fase normal, previstas como outra fase: cada
sequência é um alarme, qualquer que seja a duração. Na volta ao normal depois de um alerta, só conta o que vem depois do
reconhecimento, porque a demora até ele já está no atraso.

``dados`` vem de ``janelas.carregar_com_roteiro``.
"""

import numpy as np
import pandas as pd

from janelas import instante_decisao

SEGUIDAS = 3
CHAVE = ["run_id", "device_id", "ordem_fase"]


def _ordenar(dados, prev):
    """Consultas de cada sensor e fase em ordem de envio, com o instante em que o resultado ficou conhecido."""
    d = dados[[*CHAVE, "y", "desde_inicio_s", "sent_time"]].copy()
    d["conhecida_s"] = d["desde_inicio_s"] + (instante_decisao(dados) - dados["sent_time"].astype("int64")) / 1e9
    d["prev"] = prev.loc[dados.index]
    d = d.sort_values([*CHAVE, "sent_time"])
    d["grupo"] = d.groupby(CHAVE, sort=False).ngroup()
    return d


def _completa_sequencia(condicao, grupo):
    """Verdadeiro em cada consulta que fecha ``SEGUIDAS`` consultas seguidas, do mesmo grupo, que atendem à condição."""
    inicio_sequencia = (condicao != condicao.shift()) | (grupo != grupo.shift())
    return condicao & (condicao.groupby(inicio_sequencia.cumsum()).cumcount() >= SEGUIDAS - 1)


def atrasos(dados, prev):
    """Uma linha por sensor e fase iniciada por uma mudança, com ``atraso_s`` (vazio se a fase não foi reconhecida)."""
    d = _ordenar(dados, prev)
    d = d[d["ordem_fase"] > 0]
    fases = d.groupby("grupo")[[*CHAVE, "y"]].first()
    fechou = _completa_sequencia(d["prev"] == d["y"], d["grupo"])
    fases["atraso_s"] = d[fechou].groupby("grupo")["conhecida_s"].first()
    return fases.rename(columns={"y": "fase"})


def alarmes_falsos(dados, prev):
    """Quantidade de alarmes falsos e horas de observação, somando todos os sensores na fase normal."""
    d = _ordenar(dados, prev)
    d = d[d["y"] == "normal"]
    volta = atrasos(dados, prev)["atraso_s"]
    d = d[(d["ordem_fase"] == 0) | (d["conhecida_s"] > d["grupo"].map(volta))]  # sem reconhecimento, a volta toda sai
    fechou = _completa_sequencia(d["prev"] != "normal", d["grupo"])
    anterior = fechou.shift(fill_value=False) & (d["grupo"] == d["grupo"].shift())
    horas = d.groupby("grupo")["desde_inicio_s"].agg(np.ptp).sum() / 3600
    return int((fechou & ~anterior).sum()), horas


def resumir_atrasos(atraso):
    """Medidas de um conjunto de atrasos. A mediana é infinita se mais da metade das fases não foi reconhecida."""
    return {"atraso mediano (s)": atraso.fillna(np.inf).median(), "reconhecidas em 60 s": (atraso <= 60).mean(),
            "nunca reconhecidas": atraso.isna().mean()}


def medir_deteccao(dados, prev):
    """Atraso em todas as mudanças de fase e alarmes falsos por hora de sensor."""
    alarmes, horas = alarmes_falsos(dados, prev)
    return {**resumir_atrasos(atrasos(dados, prev)["atraso_s"]),
            "alarmes falsos por hora": alarmes / horas if horas else np.nan}


def atrasos_por_fase(dados, previsoes):
    """Medidas de atraso de cada fase para cada previsão de ``previsoes``, um dicionário {nome: série}."""
    linhas = []
    for nome, prev in previsoes.items():
        for fase, grupo in atrasos(dados, prev).groupby("fase"):
            linhas.append({"previsão": nome, "fase": fase, "mudanças": len(grupo),
                           **resumir_atrasos(grupo["atraso_s"])})
    return pd.DataFrame(linhas).set_index(["previsão", "fase"])
