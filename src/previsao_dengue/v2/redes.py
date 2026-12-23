"""Rede recorrente pequena, com doze semanas disponíveis por amostra."""

import numpy as np
import torch
from sklearn.base import BaseEstimator, RegressorMixin
from torch import nn


class RedeTemporal(RegressorMixin, BaseEstimator):
    def sequencias(self, x):
        return torch.tensor(np.log1p(x.to_numpy()), dtype=torch.float32).unsqueeze(-1)

    def fit(self, x, y):
        torch.set_num_threads(1)
        torch.manual_seed(42)
        self.memoria = nn.LSTM(1, 12, batch_first=True)
        self.saida = nn.Linear(12, 1)
        otimizador = torch.optim.Adam(
            [*self.memoria.parameters(), *self.saida.parameters()], lr=0.025
        )
        alvo = torch.tensor(np.log1p(y.to_numpy()), dtype=torch.float32)
        entradas = self.sequencias(x)
        for _ in range(55):
            otimizador.zero_grad()
            erro = nn.functional.l1_loss(self.calcular(entradas), alvo)
            erro.backward()
            otimizador.step()
        return self

    def calcular(self, x):
        return self.saida(self.memoria(x)[0][:, -1, :]).flatten()

    def predict(self, x):
        with torch.no_grad():
            return np.expm1(self.calcular(self.sequencias(x)).numpy())
