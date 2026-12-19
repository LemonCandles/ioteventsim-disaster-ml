"""Avalia um dataset próprio, gerado por ``python3 reproduzir.py dataset PASTA``.

Os modelos treinados na v3 preveem as execuções do dataset, que eles nunca viram. Se houver execuções suficientes, o
resultado é comparado com o de modelos treinados no próprio dataset, sempre testando em execuções de fora. Os atributos,
as janelas, o treino e os intervalos de confiança são os dos notebooks (``comum.py`` e ``janelas.py``). A etapa
``avaliar`` confere antes se os datasets estão prontos.

Uso: python3 reproduzir.py avaliar PASTA
"""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, precision_recall_fscore_support
from sklearn.model_selection import LeaveOneGroupOut

from classificadores import MODELOS, prever
from comum import (CLASSES, NOMES_CLASSES, REDE, SENSORES, TAXA_BATERIA, Saidas, aplicar_estilo, desenhar_matriz,
                   intervalos_f1, ler_json, ler_resumo)
from janelas import JANELAS_FINAIS, carregar_com_janelas, colunas_janela

COLUNAS = SENSORES + REDE + TAXA_BATERIA + [c for s in JANELAS_FINAIS for c in colunas_janela(s)]
ESCOLHIDOS = ["Random Forest", "SVM"]  # os dois melhores do notebook 04
MINIMO_TREINO = 8  # execuções para treinar no próprio dataset
MAXIMO_RODADAS = 24  # acima disso, deixa uma repetição de fora por vez, e não uma execução


def avisos(resumo, presentes, n_execucoes):
    """Condições que mudam a leitura do resultado."""
    sementes_v3 = {e["seed"] for e in ler_resumo("v3")}
    repetidas = sum(e["seed"] in sementes_v3 for e in resumo["runs"])
    if resumo["time_scale"] != 1:
        yield "As fases foram encurtadas (--test): serve para conferir a instalação, e não para análise."
    if repetidas:
        yield (f"{repetidas} execuções usam sementes da v3, com que os modelos foram treinados. Use outra semente no "
               "plano.")
    if faltam := [NOMES_CLASSES[c] for c in CLASSES if c not in presentes]:
        yield f"Sem exemplos de: {', '.join(faltam)}. O F1 macro é a média só das fases presentes."
    if n_execucoes < MINIMO_TREINO:
        yield (f"Execuções no dataset: {n_execucoes}. Com menos de {MINIMO_TREINO}, o resultado depende muito dos "
               "cenários sorteados: não há intervalo de 95% nem treino no próprio dataset.")


def rodadas_proprias(dados, resumo):
    """Divisões para treinar no próprio dataset, ou None se faltar alguma fase em um dos treinos."""
    repeticao = dados["run"].map({e["run"]: e["repetition"] for e in resumo["runs"]})
    grupo = dados["run"] if dados["run"].nunique() <= MAXIMO_RODADAS or repeticao.nunique() < 2 else repeticao
    rodadas = list(LeaveOneGroupOut().split(dados, groups=grupo))
    completas = all(dados["y"].iloc[treino].nunique() == dados["y"].nunique() for treino, _ in rodadas)
    return rodadas if completas and dados["y"].nunique() > 1 else None


def medir(previsoes, dados, presentes):
    """Tabelas com as medidas gerais e as de cada fase, para cada par (treino, modelo)."""
    real, normal = dados["y"], dados["y"] == "normal"
    gerais = intervalos_f1(real, previsoes, dados["run"], classes=presentes)
    if dados["run"].nunique() < MINIMO_TREINO:
        gerais[["de", "até"]] = np.nan  # com poucas execuções, o sorteio não representa a variação entre elas
    linhas = []
    for (treino, modelo), prev in previsoes.items():
        gerais.loc[(treino, modelo), "acurácia"] = accuracy_score(real, prev)
        gerais.loc[(treino, modelo), "alarmes falsos"] = (prev[normal] != "normal").mean()
        gerais.loc[(treino, modelo), "crise prevista como normal"] = (prev[~normal] == "normal").mean()
        valores = precision_recall_fscore_support(real, prev, labels=presentes, zero_division=0)
        linhas += [{"treino": treino, "modelo": modelo, "fase": NOMES_CLASSES[c], "precisão": p, "revocação": r,
                    "F1": f, "consultas": n} for c, p, r, f, n in zip(presentes, *valores)]
    return gerais.rename_axis(["treino", "modelo"]), pd.DataFrame(linhas)


def desenhar_matrizes(previsoes, real, saida):
    fig, eixos = plt.subplots(1, len(previsoes), figsize=(4.6 * len(previsoes), 4.6), squeeze=False)
    for ax, ((treino, modelo), prev) in zip(eixos[0], previsoes.items()):
        desenhar_matriz(ax, real, prev, f"{modelo}\ntreino: {treino}")
    fig.tight_layout()
    saida.figura(fig, "matrizes_confusao")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("pasta", type=Path, help="pasta criada pela etapa dataset")
    pasta = parser.parse_args().pasta.resolve()
    resumo = ler_json(pasta / "configuracoes/summary.json")

    aplicar_estilo()
    saida = Saidas(pasta / "resultados")
    print("Preparando os dados e as janelas.", flush=True)
    v3, dados = (carregar_com_janelas(origem, JANELAS_FINAIS) for origem in ("v3", pasta))
    presentes = [c for c in CLASSES if (dados["y"] == c).any()]
    n_execucoes = dados["run"].nunique()
    alertas = list(avisos(resumo, presentes, n_execucoes))

    treinos = {"v3": (v3, [(np.arange(len(v3)), np.arange(len(dados)))], dados)}
    if n_execucoes >= MINIMO_TREINO:
        rodadas = rodadas_proprias(dados, resumo)
        if rodadas:
            treinos["próprio dataset"] = (dados, rodadas, None)
        else:
            alertas.append("O treino no próprio dataset foi pulado: alguma fase só aparece em uma execução, ou só há "
                           "uma fase.")
    previsoes = {}
    for treino, (base, rodadas, teste) in treinos.items():
        for nome in ESCOLHIDOS:
            print(f"Treino: {treino}; modelo: {nome}", flush=True)
            previsoes[(treino, nome)] = prever(MODELOS[nome], base, COLUNAS, rodadas, teste)

    gerais, por_fase = medir(previsoes, dados, presentes)
    gerais.to_csv(saida.tabela("metricas_por_modelo"), float_format="%.4f")
    por_fase.to_csv(saida.tabela("metricas_por_fase"), index=False, float_format="%.4f")
    desenhar_matrizes(previsoes, dados["y"], saida)

    pd.set_option("display.width", 200)
    janelas = " + ".join(f"{s} s" for s in JANELAS_FINAIS)
    f1_por_fase = por_fase.pivot(index=["treino", "modelo"], columns="fase", values="F1")
    print(f"\n{resumo['scenario_id']}: {n_execucoes} execuções, {len(dados)} consultas; janelas de {janelas}")
    print("\nResultado geral (de, até: intervalo de 95% do F1 macro)")
    print(gerais.round(3).to_string(na_rep="—"))
    print("\nF1 de cada fase")
    print(f1_por_fase[[NOMES_CLASSES[c] for c in presentes]].round(3).to_string())
    for alerta in alertas:
        print(f"\nAtenção: {alerta}")
    print(f"\nTabelas e figura em {saida.pasta}")


if __name__ == "__main__":
    main()
