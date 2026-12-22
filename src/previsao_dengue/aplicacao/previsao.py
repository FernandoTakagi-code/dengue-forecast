"""Previsão operacional com contagens elegíveis e identificação da limitação."""

from datetime import UTC, datetime, timedelta

import numpy as np
import pandas as pd

from previsao_dengue.aplicacao.preparacao import COLUNAS_ENTRADA, preparar_entradas
from previsao_dengue.dominio.modelo_ingenuo import ModeloIngenuo
from previsao_dengue.dominio.semanas import inicio_semana


class PrevisaoIndisponivel(Exception):
    """Erro esperado: dados ou artefato ainda não estão aptos a prever."""


def gerar_previsao(artefato: dict, horizontes: list[int], modo: str,
                   instante: datetime | None = None) -> dict:
    agora = instante or datetime.now(UTC)
    coleta = datetime.fromisoformat(artefato["metadados_fonte"]["coletado_em"])
    if coleta > agora:
        raise PrevisaoIndisponivel("A coleta está no futuro em relação à emissão.")
    if agora - coleta > timedelta(days=14):
        raise PrevisaoIndisponivel("A coleta tem mais de 14 dias; atualize os dados e o modelo.")
    emissao = inicio_semana(agora.date())
    entradas = preparar_entradas(artefato["historico"], pd.DatetimeIndex([emissao]))
    if entradas[COLUNAS_ENTRADA].isna().any().any():
        raise PrevisaoIndisponivel("Histórico insuficiente ou sem a última semana elegível.")
    previsoes = []
    for horizonte in horizontes:
        escolhido = artefato["modelos"][horizonte]
        modelo = ModeloIngenuo() if modo == "referencia" else escolhido["modelo"]
        nome = "ingenuo" if modo == "referencia" else escolhido["nome"]
        casos = float(np.maximum(0.0, modelo.predict(entradas[COLUNAS_ENTRADA]))[0])
        if not np.isfinite(casos):
            raise PrevisaoIndisponivel("O modelo não produziu uma contagem finita.")
        semana_alvo = emissao + timedelta(weeks=horizonte)
        previsoes.append({
            "horizonte_semanas": horizonte, "semana_inicio": semana_alvo.isoformat(),
            "semana_fim": (semana_alvo + timedelta(days=6)).isoformat(),
            "casos_previstos": round(casos, 2), "modelo": nome,
        })
    return {
        "codigo_ibge": 3530607, "municipio": "Mogi das Cruzes", "emitido_em": agora.isoformat(),
        "semana_emissao": emissao.isoformat(), "coletado_em": coleta.isoformat(),
        "ultima_semana_entrada": str(entradas["ultima_semana_entrada"].iloc[0].date()),
        "versao_modelo": artefato["criado_em"], "modo": modo, "atraso_semanas": 4,
        "disponibilidade_historica_comprovada": False,
        "aviso": (
            "Estimativas pontuais sem intervalo de confiança. Avaliação histórica exploratória "
            "em série revisada; superioridade em tempo real não comprovada."
        ),
        "previsoes": previsoes,
    }
