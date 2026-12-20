"""Modelos dos notebooks 02 a 06 e de ``avaliar_dataset.py``, com os mesmos hiperparâmetros e preparo.

``MODELOS`` tem os sete classificadores; ``INICIAIS``, os quatro usados desde o notebook 02; e ``REGRA``, a referência
sem modelo: três limiares sobre ``COLUNAS_REGRA``.
"""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin, clone
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier
from xgboost import XGBClassifier

from comum import CLASSES, prever_rodadas

SEMENTE = 42
# Janelas do gateway usadas pela regra, na ordem em que ela as recebe.
COLUNAS_REGRA = ["gw_taxa_bateria_media_60s", "gw_temp_max_60s", "gw_falhas_60s"]


class FlorestaReproduzivel(RandomForestClassifier):
    """Random Forest que prevê com um núcleo, para o resultado sair sempre igual.

    Com vários, as árvores são somadas em uma ordem que muda a cada vez, e o arredondamento pode inverter um empate
    entre duas classes. O treino não tem esse problema e continua usando todos os núcleos.
    """

    def predict_proba(self, X):
        nucleos, self.n_jobs = self.n_jobs, 1
        try:
            return super().predict_proba(X)
        finally:
            self.n_jobs = nucleos


class ComRotulosInteiros(BaseEstimator, ClassifierMixin):
    """Adapta classificadores que exigem rótulos 0..k-1 (XGBoost) para rótulos de texto."""

    def __init__(self, estimador):
        self.estimador = estimador

    def fit(self, X, y):
        self.classes_ = np.array(CLASSES)
        codigo = pd.Series(y).map({c: i for i, c in enumerate(CLASSES)}).to_numpy()
        self.estimador_ = clone(self.estimador).fit(X, codigo)
        return self

    def predict(self, X):
        return self.classes_[self.estimador_.predict(X).astype(int)]

    def predict_proba(self, X):
        return self.estimador_.predict_proba(X)


class RegraLimiares(BaseEstimator, ClassifierMixin):
    """Referência sem modelo: três perguntas fixas, respondidas com as janelas do gateway (``COLUNAS_REGRA``).

    1. A descarga média da bateria chegou ao limiar? Desastre.
    2. Senão, a temperatura máxima ficou abaixo do limiar? Normal.
    3. Senão, a fração de falhas chegou ao limiar? Pós-desastre (sensores sem energia não voltam); se não, pré-desastre.

    A forma vem dos valores configurados para cada fase e não muda. O treino só escolhe os três limiares: os de maior F1
    macro entre ``candidatos`` quantis de cada coluna.
    """

    def __init__(self, candidatos=49):
        self.candidatos = candidatos

    def fit(self, X, y):
        X = np.asarray(X, dtype=float)
        codigo = pd.Series(np.asarray(y)).map({c: i for i, c in enumerate(CLASSES)}).to_numpy()
        self.classes_ = np.array(CLASSES)
        cortes = [np.unique(np.quantile(coluna, np.linspace(0.02, 0.98, self.candidatos))) for coluna in X.T]
        # Contagem por classe e por faixa entre cortes. Acumulada, dá a matriz de confusão de todas as combinações.
        faixas = [np.searchsorted(c, coluna, side="right") for c, coluna in zip(cortes, X.T)]
        contagem = np.zeros((len(CLASSES), *(len(c) + 1 for c in cortes)))
        np.add.at(contagem, (codigo, *faixas), 1)
        acumulada = contagem.cumsum(1).cumsum(2).cumsum(3)
        total = acumulada[:, -1, -1, -1]
        abaixo = acumulada[:, :-1]  # descarga abaixo do limiar
        normal = abaixo[:, :, :-1, -1:]
        pre = abaixo[:, :, -1:, :-1] - abaixo[:, :, :-1, :-1]
        pos = abaixo[:, :, -1:, -1:] - normal - pre
        desastre = total[:, None, None, None] - abaixo[:, :, -1:, -1:]
        f1 = 0
        for i, previstas in enumerate((normal, pre, desastre, pos)):  # na ordem de CLASSES
            f1 = f1 + 2 * previstas[i] / np.maximum(previstas.sum(axis=0) + total[i], 1)
        melhor = np.unravel_index(np.argmax(f1), f1.shape)
        self.limiares_ = np.array([c[i] for c, i in zip(cortes, melhor)])
        return self

    def predict(self, X):
        descarga, temperatura, falhas = (np.asarray(X, dtype=float) >= self.limiares_).T
        fase = np.select([descarga, ~temperatura, falhas], ["disaster", "normal", "post_disaster"], "pre_disaster")
        return fase.astype(object)

    def predict_proba(self, X):
        return (self.predict(X)[:, None] == self.classes_).astype(float)


MODELOS = {
    "Árvore de Decisão": DecisionTreeClassifier(min_samples_leaf=5, random_state=SEMENTE),
    "Random Forest": FlorestaReproduzivel(n_estimators=300, random_state=SEMENTE, n_jobs=-1),
    "Regressão Logística": LogisticRegression(max_iter=5000),
    "KNN": KNeighborsClassifier(n_neighbors=15),
    "SVM": SVC(kernel="rbf", C=1.0, gamma="scale"),
    "Gradient Boosting": HistGradientBoostingClassifier(random_state=SEMENTE),
    "XGBoost": ComRotulosInteiros(XGBClassifier(n_estimators=300, max_depth=6, learning_rate=0.1, subsample=0.8,
                                                colsample_bytree=0.8, tree_method="hist", n_jobs=-1,
                                                random_state=SEMENTE)),
}
INICIAIS = ["Árvore de Decisão", "Random Forest", "Regressão Logística", "KNN"]
REGRA = RegraLimiares()
USAM_TODOS_OS_NUCLEOS = ("Random Forest", "Gradient Boosting", "XGBoost")


def montar(modelo):
    """Modelo com imputação pela mediana e padronização, ajustadas só no treino.

    A regra dispensa a padronização, para os limiares ficarem nas unidades originais.
    """
    passos = [("imputacao", SimpleImputer(strategy="median")), ("padronizacao", StandardScaler()),
              ("modelo", clone(modelo))]
    return Pipeline([p for p in passos if not (isinstance(modelo, RegraLimiares) and p[0] == "padronizacao")])


def prever(modelo, treino, colunas, rodadas, teste=None, notas=False):
    """Treina e prevê cada rodada (``comum.prever_rodadas``). Só os modelos de um núcleo têm rodadas em paralelo."""
    ocupa_tudo = any(type(modelo) is type(MODELOS[nome]) for nome in USAM_TODOS_OS_NUCLEOS)
    return prever_rodadas(montar(modelo), treino[colunas], treino["y"], rodadas,
                          None if teste is None else teste[colunas], paralelo=1 if ocupa_tudo else 4, notas=notas)
