"""Métricas em casos, porcentagem e escala da série."""

import numpy as np
from sklearn.metrics import r2_score


def medir(real, previsto, escala):
    erro = np.asarray(previsto) - np.asarray(real)
    absoluto = np.abs(erro)
    return {
        "n": len(erro),
        "mae": absoluto.mean(),
        "rmse": np.sqrt(np.mean(erro**2)),
        "vies": erro.mean(),
        "r2": r2_score(real, previsto) if len(erro) > 1 and np.ptp(real) > 0 else None,
        "wape": 100 * absoluto.sum() / np.sum(real) if np.sum(real) > 0 else None,
        "mase": absoluto.mean() / escala if escala > 0 else None,
    }
