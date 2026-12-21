"""Definições compartilhadas pelos notebooks de análise e modelagem.

Centraliza a leitura das versões do dataset (dataset/v1, v2, v3 e v3_ineditas), os grupos de atributos, o treino por
rodadas com os resultados guardados e o estilo dos gráficos, para que os notebooks usem exatamente as mesmas regras.
"""

import hashlib
import json
import re
import sys
from functools import partial
from importlib.metadata import version
from pathlib import Path
from types import CodeType, FunctionType, ModuleType

import joblib
import matplotlib as mpl
import numpy as np
import pandas as pd
from joblib import Parallel, delayed
from sklearn.base import clone
from sklearn.metrics import confusion_matrix

PASTA = Path(__file__).resolve().parent
REPO = PASTA.parent
DATASETS = REPO / "dataset"
RESULTADOS = PASTA / "resultados"
GUARDADOS = PASTA / ".previsoes"  # treinos já feitos, fora do git
TEM_DOCSTRING = 0x4000000  # marca do Python 3.13 em co_flags: a primeira constante da função é a docstring

# Ordem cronológica das fases; usada em tabelas, gráficos e matrizes de confusão. Os valores do dataset seguem a
# nomenclatura do simulador, em inglês; os nomes mostrados nos gráficos ficam em português.
CLASSES = ["normal", "pre_disaster", "disaster", "post_disaster"]
NOMES_CLASSES = {
    "normal": "Normal",
    "pre_disaster": "Pré-desastre",
    "disaster": "Desastre",
    "post_disaster": "Pós-desastre",
}
NOMES_CURTOS = ["Normal", "Pré", "Desastre", "Pós"]  # na ordem de CLASSES, para figuras com muitos painéis

# Papéis dos sensores (coluna device_role, só para auditoria).
PAPEIS = {
    "energy_failure": "Falha energética",
    "network_failure": "Falha de rede",
    "degradation": "Degradação",
    "control": "Controle",
}
ORDEM_PAPEIS = list(PAPEIS.values())

# Atributos observáveis permitidos por referencias/documentacao.md, seção 6.5 (sem tempo, eventos ou identificadores).
SENSORES = ["temperature", "pressure"]
BATERIA = ["battery"]
REDE = ["latency_ms", "available", "drop_rate"]
# Alternativa ao nível de bateria: taxa de descarga observada nos últimos 60 s ou mais.
TAXA_BATERIA = ["battery_rate_pp_min"]
ISOLADOS = SENSORES + REDE + TAXA_BATERIA  # tudo o que uma consulta traz sozinha, sem janelas
# Atributos de janela, calculados em janelas.py: a coluna de origem e o cálculo de cada um. O tamanho completa o nome.
POR_SENSOR = {"temp_media": ("temperature", "mean"), "latencia_media": ("latency_ms", "mean"),
              "disponibilidade": ("available", "mean")}
POR_GATEWAY = {"gw_temp_media": ("temperature", "mean"), "gw_temp_max": ("temperature", "max"),
               "gw_latencia_mediana": ("latency_ms", "median"), "gw_falhas": ("falha", "mean"),
               "gw_taxa_bateria_media": ("battery_rate_pp_min", "mean")}
# Medidas de mudança: média na janela recente (t - s, t] menos a média na janela anterior (t - 2s, t - s].
MUDANCA_SENSOR = {"mudanca_temp": "temperature", "mudanca_latencia": "latency_ms"}
MUDANCA_GATEWAY = {"gw_mudanca_temp": "temperature", "gw_mudanca_latencia": "latency_ms", "gw_mudanca_falhas": "falha"}

# Paleta categórica de referência (validada para daltonismo nos quatro primeiros slots adjacentes).
SUPERFICIE = "#fcfcfb"
TEXTO = "#0b0b0b"
TEXTO_SEC = "#52514e"
GRADE = "#e4e3df"
CATEGORICA = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#e87ba4"]
COR_CLASSE = dict(zip(CLASSES, CATEGORICA))
COR_PAPEL = dict(zip(ORDEM_PAPEIS, CATEGORICA))
SEQUENCIAL = "Blues"


def carregar_dados(versao="v1", incluir_cruzamentos=False):
    """Lê dataset/<versao>/dataset.csv preservando ausências e acrescenta o papel legível do sensor.

    Por padrão remove as respostas com ``crossed_phase = 1``, como pede a rotulação.
    """
    dados = pd.read_csv(DATASETS / versao / "dataset.csv", dtype={"sent_time": "Int64", "receipt_time": "Int64"})
    dados["timestamp"] = pd.to_datetime(dados["timestamp"], utc=True)
    dados["label"] = pd.Categorical(dados["label"], categories=CLASSES, ordered=True)
    dados["papel"] = dados["device_role"].map(PAPEIS)
    if not incluir_cruzamentos:
        dados = dados[dados["crossed_phase"] == 0].reset_index(drop=True)
    return dados


def ler_json(caminho):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def ler_resumo(versao):
    """O que foi sorteado em cada execução da versão (lista ``runs`` do summary.json dos cenários)."""
    return ler_json(REPO / "cenarios" / versao / "configuracoes/summary.json")["runs"]


def ler_registro(versao):
    """Registro da organização da versão (execucao.json), só se todas as execuções passaram na conferência."""
    registro = ler_json(DATASETS / versao / "execucao.json")
    assert registro["status"] == "completed", f"a {versao} tem execuções reprovadas na conferência"
    return registro


def conferir_atributos(colunas):
    """Para se houver um atributo que um gateway real não teria, como tempo, evento, papel, identificador ou composição.

    Valem as medições da consulta e os atributos de janela, que têm o tamanho no fim do nome (``gw_falhas_60s``).
    """
    observaveis = {*SENSORES, *BATERIA, *REDE, *TAXA_BATERIA}
    de_janela = "|".join([*POR_SENSOR, *POR_GATEWAY, *MUDANCA_SENSOR, *MUDANCA_GATEWAY])
    proibidos = [c for c in colunas if c not in observaveis and not re.fullmatch(rf"({de_janela})_\d+s", c)]
    if proibidos:
        raise ValueError(f"Atributos que um gateway real não teria: {', '.join(proibidos)}")


def nome_execucao(run_id):
    """Nome da execução, como ``run-01``, sem o instante inicial que completa o ``run_id``."""
    return run_id.str.rsplit("-", n=1).str[0]


def _resumir(valor, resumo):
    """Acrescenta ``valor`` a ``resumo`` pelo conteúdo: dados, parâmetros de um modelo, listas ou valores simples."""
    if isinstance(valor, (pd.DataFrame, pd.Series)):
        resumo.update(repr(list(valor.columns) if isinstance(valor, pd.DataFrame) else valor.name).encode())
        resumo.update(pd.util.hash_pandas_object(valor).to_numpy().tobytes())
    elif isinstance(valor, np.ndarray):
        resumo.update(f"{valor.dtype}{valor.shape}".encode() + np.ascontiguousarray(valor).tobytes())
    elif hasattr(valor, "get_params") and not isinstance(valor, type):
        resumo.update(type(valor).__qualname__.encode())
        if _do_projeto(type(valor)):
            _resumir(_codigo(type(valor)), resumo)
        _resumir(sorted(valor.get_params(deep=False).items()), resumo)
    elif isinstance(valor, dict):
        _resumir(list(valor.items()), resumo)
    elif isinstance(valor, (list, tuple)):
        resumo.update(f"[{len(valor)}".encode())
        for item in valor:
            _resumir(item, resumo)
    elif valor is None or isinstance(valor, (str, int, float, np.generic)):
        resumo.update(f"{type(valor).__name__}:{valor!r};".encode())
    else:
        raise TypeError(f"Não sei resumir {type(valor)}: a chave precisa identificar o treino.")


def _do_projeto(objeto):
    """Função, classe ou módulo de ``modelos/`` ou do próprio notebook, e não de uma biblioteca."""
    if not isinstance(objeto, (FunctionType, type, ModuleType)):
        return False
    modulo = objeto if isinstance(objeto, ModuleType) else sys.modules.get(objeto.__module__)
    arquivo = getattr(modulo, "__file__", None)
    return (getattr(modulo, "__name__", None) == "__main__"
            or (arquivo is not None and Path(arquivo).resolve().parent == PASTA))


def _recusar_codigo_escondido(nome, valor):
    """Para se ``valor`` levar a um código que a chave não veria: uma mudança nele reaproveitaria um treino antigo."""
    if isinstance(valor, ModuleType) and _do_projeto(valor):
        raise TypeError(f"O treino usa o módulo {valor.__name__}. Importe o que ele usa pelo nome: "
                        f"from {valor.__name__} import ...")
    if isinstance(valor, partial) or not isinstance(valor, FunctionType) and _do_projeto(
            getattr(valor, "__wrapped__", None)):
        raise TypeError(f"O treino usa {nome}, que esconde a função que executa (partial ou cache). Use def.")


def _instrucoes(codigo):
    """Instruções e constantes de um código compilado e os nomes que ele usa, incluindo as funções internas."""
    partes, nomes = [codigo.co_code.hex(), codigo.co_names, codigo.co_varnames, codigo.co_freevars], {*codigo.co_names}
    for constante in codigo.co_consts[1:] if codigo.co_flags & TEM_DOCSTRING else codigo.co_consts:
        if isinstance(constante, CodeType):
            internas, usados = _instrucoes(constante)
            partes.append(internas)
            nomes |= usados
        else:  # a ordem de um conjunto muda de um processo para outro
            partes.append(repr(sorted(map(repr, constante)) if isinstance(constante, frozenset) else constante))
    return partes, nomes


def _codigo(objeto, vistos=None):
    """O código que um treino executa: o de ``objeto``, uma função ou classe, e o de tudo do projeto que ele usa.

    Vem do código já carregado, e não do arquivo: comentários, formatação e o texto das docstrings não contam, e editar
    um arquivo durante uma execução longa não troca a chave. Entram também as constantes globais usadas. Os valores
    recebidos de fora da função, como os dados, ficam por conta de quem chama ``guardar``. Para nada ficar de fora, o
    treino precisa chamar o código do projeto pelo nome: outras formas são recusadas com ``TypeError``.
    """
    vistos = set() if vistos is None else vistos
    if objeto in vistos:
        return []
    vistos.add(objeto)
    if isinstance(objeto, type):
        partes = [_codigo(base, vistos) for base in objeto.__bases__ if _do_projeto(base)]
        for nome, valor in sorted(vars(objeto).items()):
            # Métodos comuns, estáticos e de classe e propriedades.
            for funcao in (valor, *(getattr(valor, parte, None) for parte in ("__func__", "fget", "fset"))):
                if isinstance(funcao, FunctionType):
                    partes.append([nome, _codigo(funcao, vistos)])
        return partes
    partes, nomes = _instrucoes(objeto.__code__)
    partes.append(repr((objeto.__defaults__, objeto.__kwdefaults__)))
    internas = dict(zip(objeto.__code__.co_freevars, (celula.cell_contents for celula in objeto.__closure__ or ())))
    for nome in sorted({*nomes, *internas}):
        valor = internas.get(nome, objeto.__globals__.get(nome))
        _recusar_codigo_escondido(nome, valor)
        if _do_projeto(valor):
            partes.append([nome, _codigo(valor, vistos)])
        elif nome not in internas and isinstance(valor, (str, int, float, list, tuple, dict)):
            partes.append([nome, valor])
    return partes


def guardar(calcular, *chave):
    """Devolve o resultado já gravado para ``chave`` ou executa ``calcular`` e grava em ``modelos/.previsoes/``.

    ``chave`` reúne os valores de que o resultado depende: dados, modelo e divisão. O código do treino e as versões das
    bibliotecas entram sozinhos. Se algo mudar, o resultado é calculado de novo; se só mudar um gráfico, uma tabela ou
    um texto, o notebook inteiro roda em minutos. Também é o que permite retomar uma execução interrompida.
    """
    resumo = hashlib.sha256()
    _resumir(_codigo(calcular), resumo)
    _resumir([version(pacote) for pacote in ("numpy", "pandas", "scikit-learn", "xgboost")], resumo)
    _resumir(chave, resumo)
    arquivo = GUARDADOS / f"{resumo.hexdigest()[:24]}.joblib"
    if not arquivo.exists():
        resultado = calcular()
        GUARDADOS.mkdir(exist_ok=True)
        joblib.dump(resultado, arquivo.with_suffix(".parcial"), compress=3)
        arquivo.with_suffix(".parcial").rename(arquivo)
    return joblib.load(arquivo)


def prever_rodadas(modelo, X, y, rodadas, X_teste=None, paralelo=1, notas=False):
    """Treina e prevê em cada rodada e reúne as previsões, na ordem das linhas.

    ``rodadas`` traz pares de posições (treino, teste). As de teste se referem a ``X_teste`` ou, sem ele, a ``X``. O
    arquivo guardado tem também a nota de cada classe (probabilidade ou função de decisão); com ``notas``, o resultado é
    a tabela com elas e a coluna ``previsto``. ``X`` só pode ter atributos observáveis (``conferir_atributos``).
    """
    conferir_atributos(X.columns)
    rodadas = [(np.asarray(treino), np.asarray(teste)) for treino, teste in rodadas]
    destino = X if X_teste is None else X_teste

    def rodada(treino, teste):
        ajustado, alvo = clone(modelo).fit(X.iloc[treino], y.iloc[treino]), destino.iloc[teste]
        valores = (ajustado.predict_proba(alvo) if hasattr(ajustado, "predict_proba")
                   else ajustado.decision_function(alvo))
        return pd.DataFrame(valores, index=alvo.index, columns=ajustado.classes_, dtype="float32").assign(
            previsto=ajustado.predict(alvo))

    def calcular():
        return pd.concat(Parallel(n_jobs=paralelo, prefer="threads")(delayed(rodada)(*r) for r in rodadas)).sort_index()

    tabela = guardar(calcular, "previsões", modelo, X, y, rodadas, X_teste)
    return tabela if notas else tabela["previsto"]


def _f1_macro(confusao, usadas):
    """F1 macro de matrizes de confusão (..., classe real, classe prevista); classe sem acertos vale zero."""
    acertos = np.diagonal(confusao, axis1=-2, axis2=-1)
    total = confusao.sum(axis=-1) + confusao.sum(axis=-2)
    return np.divide(2 * acertos, total, out=np.zeros(acertos.shape), where=total > 0)[..., usadas].mean(axis=-1)


def _f1_sorteado(real, previsoes, execucao, estrato, classes, sorteios, semente):
    """F1 macro de cada previsão e o F1 em cada sorteio de execuções inteiras, os mesmos sorteios para todas."""
    usadas = [CLASSES.index(c) for c in classes or CLASSES]
    codigo = {c: i for i, c in enumerate(CLASSES)}
    real, execucao = pd.Series(real).map(codigo), pd.Series(execucao)
    nomes, posicao = np.unique(execucao, return_inverse=True)
    confusoes = {}
    for nome, prev in previsoes.items():
        prev = prev.loc[real.index].map(codigo)
        confusoes[nome] = np.zeros((len(nomes), len(CLASSES), len(CLASSES)))
        np.add.at(confusoes[nome], (posicao, real.to_numpy(), prev.to_numpy()), 1)

    grupo = np.zeros(len(nomes)) if estrato is None else pd.Series(estrato).groupby(posicao).first().to_numpy()
    rng = np.random.default_rng(semente)
    vezes = np.zeros((sorteios, len(nomes)))
    for g in pd.unique(grupo):
        membros = np.flatnonzero(grupo == g)
        vezes[:, membros] = rng.multinomial(len(membros), np.full(len(membros), 1 / len(membros)), size=sorteios)

    valor = {nome: _f1_macro(c.sum(axis=0), usadas) for nome, c in confusoes.items()}
    sorteado = {nome: _f1_macro(np.tensordot(vezes, c, axes=1), usadas) for nome, c in confusoes.items()}
    return valor, sorteado


def intervalos_f1(real, previsoes, execucao, referencia=None, estrato=None, classes=None, sorteios=10_000, semente=42):
    """F1 macro com intervalo de 95% por bootstrap de execuções inteiras, e diferença para ``referencia``.

    ``previsoes`` é um dicionário {nome: série de previsões}. Cada sorteio escolhe execuções com repetição, as mesmas
    para todas as previsões, então a diferença entre duas delas é pareada. Com ``estrato`` (a composição, na v3), o
    sorteio mantém a quantidade de execuções de cada grupo. Os modelos não são treinados de novo: o intervalo mede a
    variação entre execuções de teste, e não a do treino. ``classes`` limita a média às classes presentes nos dados.
    """
    valor, sorteado = _f1_sorteado(real, previsoes, execucao, estrato, classes, sorteios, semente)
    linhas = {}
    for nome in previsoes:
        linhas[nome] = {"F1 (macro)": valor[nome]}
        linhas[nome]["de"], linhas[nome]["até"] = np.percentile(sorteado[nome], [2.5, 97.5])
        if referencia is not None and nome != referencia:
            diferenca = sorteado[nome] - sorteado[referencia]
            linhas[nome]["diferença"] = valor[nome] - valor[referencia]
            linhas[nome]["dif. de"], linhas[nome]["dif. até"] = np.percentile(diferenca, [2.5, 97.5])
    return pd.DataFrame(linhas).T


def estabilidade_escolha(real, previsoes, execucao, estrato=None, sorteios=10_000, semente=42):
    """Fração dos sorteios de execuções em que cada configuração seria a escolhida, por regra de escolha.

    ``previsoes`` é um dicionário {(avaliação, configuração): série de previsões}, com as mesmas consultas em todas as
    avaliações. Cada sorteio é o de ``intervalos_f1`` e vale para todas as previsões. As regras: a maior nota em cada
    avaliação, a maior média das avaliações e o maior pior caso (a menor nota entre as avaliações). Uma fração alta
    mostra uma escolha estável; frações divididas entre várias configurações, um empate que os dados não desfazem.
    """
    _, sorteado = _f1_sorteado(real, previsoes, execucao, estrato, None, sorteios, semente)
    avaliacoes = list(dict.fromkeys(av for av, _ in previsoes))
    configuracoes = list(dict.fromkeys(c for _, c in previsoes))
    notas = np.stack([np.stack([sorteado[(av, c)] for c in configuracoes], axis=1) for av in avaliacoes])
    regras = {av: notas[i] for i, av in enumerate(avaliacoes)}
    regras |= {"média": notas.mean(axis=0), "pior caso": notas.min(axis=0)}
    frequencia = {regra: np.bincount(n.argmax(axis=1), minlength=len(configuracoes)) / sorteios
                  for regra, n in regras.items()}
    return pd.DataFrame(frequencia, index=pd.Index(configuracoes, name="configuração"))


def recorte_transicoes(real, previsoes, em_transicao):
    """Acerto durante e fora das transições, e quanto dos erros acontece nelas, para cada previsão."""
    em_transicao = em_transicao.astype(bool)
    linhas = {}
    for nome, prev in previsoes.items():
        certo = prev.loc[real.index] == real
        linhas[nome] = {"consultas em transição": em_transicao.mean(),
                        "acerto em transição": certo[em_transicao].mean(),
                        "acerto fora": certo[~em_transicao].mean(),
                        "erros em transição": em_transicao[~certo].mean()}
    return pd.DataFrame(linhas).T


def aplicar_estilo():
    """Estilo discreto: grade recessiva, linhas finas e texto em tons neutros."""
    mpl.rcParams.update({
        "figure.facecolor": SUPERFICIE,
        "axes.facecolor": SUPERFICIE,
        "savefig.facecolor": SUPERFICIE,
        "figure.dpi": 110,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
        "font.size": 10,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.labelcolor": TEXTO_SEC,
        "axes.edgecolor": GRADE,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.axisbelow": True,
        "grid.color": GRADE,
        "grid.linewidth": 0.6,
        "xtick.color": TEXTO_SEC,
        "ytick.color": TEXTO_SEC,
        "text.color": TEXTO,
        "lines.linewidth": 1.5,
        "legend.frameon": False,
    })


def desenhar_matriz(ax, real, prev, titulo, compacta=False):
    """Matriz de confusão com a quantidade e a porcentagem de cada classe real. Classe ausente fica com a linha vazia.

    ``compacta`` mostra só a porcentagem, com nomes curtos e sem os títulos dos eixos, para figuras com muitos painéis.
    """
    cm = confusion_matrix(real, prev, labels=CLASSES)
    total = cm.sum(axis=1, keepdims=True)
    taxa = np.divide(cm, total, out=np.full(cm.shape, np.nan), where=total > 0)
    ax.imshow(taxa, cmap=SEQUENCIAL, vmin=0, vmax=1)
    for i in np.flatnonzero(total[:, 0]):
        for j in range(len(CLASSES)):
            percentual = f"{100 * taxa[i, j]:.0f}%"
            ax.text(j, i, percentual if compacta else f"{cm[i, j]}\n{percentual}", ha="center", va="center",
                    fontsize=9 if compacta else 8.5, color="white" if taxa[i, j] > 0.55 else TEXTO)
    posicoes = range(len(CLASSES))
    if compacta:
        ax.set_xticks(posicoes, NOMES_CURTOS, fontsize=8)
        ax.set_yticks(posicoes, NOMES_CURTOS, fontsize=8)
    else:
        nomes = [NOMES_CLASSES[c] for c in CLASSES]
        ax.set_xticks(posicoes, nomes, rotation=25, ha="right", fontsize=8.5)
        ax.set_yticks(posicoes, nomes, fontsize=8.5)
        ax.set_xlabel("Classe prevista")
        ax.set_ylabel("Classe real")
    ax.grid(False)
    ax.set_title(titulo, fontsize=9.5 if compacta else 10)


class Saidas:
    """Pastas de saída de um notebook: resultados/<notebook>/figuras e resultados/<notebook>/tabelas.

    Os nomes dizem o que o arquivo mostra e não repetem o notebook, que já está na pasta.
    """

    def __init__(self, notebook):
        self.pasta = RESULTADOS / notebook

    def _caminho(self, tipo, nome, extensao):
        pasta = self.pasta / tipo
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta / f"{nome}.{extensao}"

    def figura(self, fig, nome):
        """Grava a figura em figuras/<nome>.png."""
        fig.savefig(self._caminho("figuras", nome, "png"))

    def tabela(self, nome):
        """Caminho de tabelas/<nome>.csv, para usar em to_csv ou read_csv."""
        return self._caminho("tabelas", nome, "csv")
