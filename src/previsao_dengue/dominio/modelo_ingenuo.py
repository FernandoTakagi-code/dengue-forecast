"""Referência mínima: repetir a última contagem elegível, sem ajuste."""

import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, RegressorMixin


class ModeloIngenuo(RegressorMixin, BaseEstimator):
    def fit(self, entradas: pd.DataFrame, alvos=None):
        return self

    def predict(self, entradas: pd.DataFrame) -> np.ndarray:
        return entradas["casos_atraso_0"].to_numpy(dtype=float)
