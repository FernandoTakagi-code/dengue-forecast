"""Ajuste de parâmetros com validação temporal somente no desenvolvimento."""

from time import perf_counter

import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import make_scorer, mean_absolute_error
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from xgboost import XGBRegressor

from previsao_dengue.aplicacao.preparacao import COLUNAS_ENTRADA
from previsao_dengue.dominio.modelo_ingenuo import ModeloIngenuo


def criar_modelos() -> dict:
    return {
        "ingenuo": ModeloIngenuo(),
        "ridge": Pipeline([("normalizacao", StandardScaler()), ("regressor", Ridge())]),
        "floresta_aleatoria": RandomForestRegressor(random_state=42, n_jobs=1),
        "svr": Pipeline([("normalizacao", StandardScaler()), ("regressor", SVR(kernel="rbf"))]),
        "xgboost": XGBRegressor(
            objective="reg:squarederror", tree_method="hist", random_state=42, n_jobs=1
        ),
    }


def criar_divisoes_temporais(exemplos, horizonte: int) -> list:
    divisao = TimeSeriesSplit(n_splits=3, test_size=52, gap=horizonte + 5)
    divisoes = list(divisao.split(exemplos))
    for indices_treino, indices_validacao in divisoes:
        ultima_disponibilidade = exemplos.iloc[indices_treino]["alvo_disponivel_em"].max()
        primeira_emissao = exemplos.index[indices_validacao[0]]
        if ultima_disponibilidade > primeira_emissao:
            raise ValueError("A divisão permitiria alvo ainda indisponível no treino.")
    return divisoes


def calcular_mae_nao_negativo(observados, previstos) -> float:
    return float(mean_absolute_error(observados, np.maximum(0.0, previstos)))


def ajustar_modelos(desenvolvimento, horizonte: int) -> tuple[dict, list]:
    espacos_parametros = {
        "ridge": {"regressor__alpha": [1.0, 10.0, 100.0, 1000.0]},
        "floresta_aleatoria": {
            "n_estimators": [100], "max_depth": [4, None],
            "min_samples_leaf": [3, 10], "max_features": [0.8, 1.0],
        },
        "svr": {
            "regressor__C": [10.0, 100.0, 1000.0],
            "regressor__gamma": ["scale", 0.01], "regressor__epsilon": [1.0],
        },
        "xgboost": {
            "n_estimators": [100], "max_depth": [2, 4],
            "learning_rate": [0.03, 0.1], "subsample": [0.8, 1.0],
            "colsample_bytree": [0.8], "reg_lambda": [10.0],
        },
    }
    modelos = criar_modelos()
    auditoria = []
    divisoes = criar_divisoes_temporais(desenvolvimento, horizonte)
    for nome, parametros in espacos_parametros.items():
        inicio = perf_counter()
        busca = GridSearchCV(
            modelos[nome], parametros, cv=divisoes,
            scoring=make_scorer(calcular_mae_nao_negativo, greater_is_better=False),
            n_jobs=1, error_score="raise", refit=True,
        )
        busca.fit(desenvolvimento[COLUNAS_ENTRADA], desenvolvimento["alvo"])
        modelos[nome] = busca.best_estimator_
        auditoria.append({
            "horizonte_semanas": horizonte, "modelo": nome,
            "melhores_parametros": busca.best_params_,
            "mae_validacao_interna": float(-busca.best_score_),
            "tempo_ajuste_segundos": round(perf_counter() - inicio, 3),
            "combinacoes_avaliadas": len(busca.cv_results_["params"]), "janelas_internas": 3,
            "metodo": "GridSearchCV",
            "ultima_emissao_desenvolvimento": str(desenvolvimento.index.max().date()),
            "ultimo_alvo_disponivel_em": str(desenvolvimento["alvo_disponivel_em"].max().date()),
        })
    return modelos, auditoria
