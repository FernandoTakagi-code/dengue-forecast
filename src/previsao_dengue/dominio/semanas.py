"""Validação do histórico e limites de disponibilidade das semanas."""

from datetime import date, timedelta

import numpy as np
import pandas as pd


def inicio_semana(data: date) -> date:
    """Semanas epidemiológicas do InfoDengue começam no domingo."""
    return data - timedelta(days=(data.weekday() + 1) % 7)


def ultima_semana_utilizavel(data_referencia: date, atraso_semanas: int = 4) -> date:
    """Exige semana encerrada e mais quatro semanas de maturação por padrão."""
    if atraso_semanas < 0:
        raise ValueError("O atraso não pode ser negativo.")
    return inicio_semana(data_referencia) - timedelta(weeks=atraso_semanas + 1)


def validar_historico(dados: pd.DataFrame) -> pd.DataFrame:
    obrigatorios = {"data_iniSE", "SE", "casos", "municipio_nome", "Localidade_id"}
    ausentes = obrigatorios - set(dados.columns)
    if ausentes:
        raise ValueError(f"Campos obrigatórios ausentes na fonte: {sorted(ausentes)}")
    if dados.empty:
        raise ValueError("A fonte não retornou registros.")
    if not dados["municipio_nome"].eq("Mogi das Cruzes").all():
        raise ValueError("A fonte contém outro município.")
    if not dados["Localidade_id"].eq(0).all():
        raise ValueError("Subdivisões municipais exigem agregação explícita.")
    resultado = dados.copy()
    resultado["semana"] = pd.to_datetime(resultado["data_iniSE"], errors="raise").dt.normalize()
    resultado["casos"] = pd.to_numeric(resultado["casos"], errors="raise")
    if not np.isfinite(resultado["casos"]).all() or (resultado["casos"] < 0).any():
        raise ValueError("Casos devem ser números finitos e não negativos.")
    if (resultado["casos"] % 1 != 0).any():
        raise ValueError("Casos notificados devem ser contagens inteiras.")
    if resultado["semana"].duplicated().any():
        raise ValueError("Semanas duplicadas no histórico.")
    if not resultado["semana"].dt.dayofweek.eq(6).all():
        raise ValueError("Semanas devem começar no domingo.")
    resultado = resultado.sort_values("semana").reset_index(drop=True)
    if not resultado["semana"].diff().dropna().dt.days.eq(7).all():
        raise ValueError("Há lacunas semanais; valores ausentes não serão tratados como zero.")
    return resultado
