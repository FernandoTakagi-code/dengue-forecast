"""Grades explícitas e candidatos para previsão direta."""

import numpy as np
from catboost import CatBoostRegressor
from lightgbm import LGBMRegressor
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import ExtraTreesRegressor, RandomForestRegressor
from sklearn.linear_model import PoissonRegressor, QuantileRegressor, Ridge
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from xgboost import XGBRegressor


def grades():
    arvores = {"n_estimators": 60, "n_jobs": 1, "random_state": 42}
    grade_arvores = {
        "max_depth": [5, None],
        "min_samples_leaf": [2, 5, 10],
        "max_features": [0.7, 1.0],
    }
    return {
        "ridge": (
            make_pipeline(StandardScaler(), Ridge()),
            {"ridge__alpha": [1, 10, 100, 1000, 10000]},
        ),
        "svr": (
            make_pipeline(StandardScaler(), SVR()),
            {"svr__C": [1, 10, 100, 1000], "svr__gamma": ["scale", 0.01, 0.1]},
        ),
        "floresta": (RandomForestRegressor(**arvores), grade_arvores),
        "extra": (ExtraTreesRegressor(**arvores), {"min_samples_leaf": [2, 8]}),
        "xgboost": (
            XGBRegressor(**arvores),
            {"max_depth": [2, 4, 6], "learning_rate": [0.03, 0.1], "subsample": [0.8, 1.0]},
        ),
        "catboost": (
            CatBoostRegressor(
                iterations=60,
                verbose=False,
                allow_writing_files=False,
                thread_count=1,
                random_seed=42,
            ),
            {"depth": [3, 5]},
        ),
        "lightgbm": (LGBMRegressor(**arvores, verbosity=-1), {"num_leaves": [7, 15]}),
        "poisson": (
            make_pipeline(StandardScaler(), PoissonRegressor(max_iter=3000)),
            {"poissonregressor__alpha": [1, 10, 100]},
        ),
        "mediana": (
            make_pipeline(StandardScaler(), QuantileRegressor(quantile=0.5)),
            {"quantileregressor__alpha": [0.01, 0.1]},
        ),
    }


def pontuar(modelo, x, y):
    return -np.abs(y - np.maximum(0, modelo.predict(x))).mean()


def buscar(x, y, h):
    cortes = TimeSeriesSplit(n_splits=3, test_size=52, gap=h + 5)
    for nome, (modelo, grade) in grades().items():
        busca = GridSearchCV(
            modelo, grade, cv=cortes, scoring=pontuar, refit=False, error_score="raise"
        )
        busca.fit(x, y)
        yield (
            nome,
            modelo.set_params(**busca.best_params_),
            {
                "parametros": busca.best_params_,
                "mae": -busca.best_score_,
                "combinacoes": len(busca.cv_results_["params"]),
            },
        )


def logaritmico(modelo):
    return TransformedTargetRegressor(regressor=modelo, func=np.log1p, inverse_func=np.expm1)
