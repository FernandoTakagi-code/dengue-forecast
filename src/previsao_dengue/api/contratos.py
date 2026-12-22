"""Contrato público em português, com validação estrita e sem campos extras."""

from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class PedidoPrevisao(BaseModel):
    model_config = ConfigDict(extra="forbid")
    codigo_ibge: Literal[3530607] = 3530607
    horizontes: list[Literal[2, 3, 4]] = Field(default_factory=lambda: [2, 3, 4], min_length=1)
    modo: Literal["referencia", "exploratorio"] = "referencia"

    @field_validator("horizontes", mode="before")
    @classmethod
    def validar_horizontes(cls, valor):
        if not isinstance(valor, list) or any(type(item) is not int for item in valor):
            raise ValueError("Informe uma lista de inteiros: 2, 3 e/ou 4.")
        if len(valor) != len(set(valor)):
            raise ValueError("Os horizontes não podem se repetir.")
        return valor


class SemanaPrevista(BaseModel):
    horizonte_semanas: Literal[2, 3, 4]
    semana_inicio: date
    semana_fim: date
    casos_previstos: float = Field(ge=0, allow_inf_nan=False)
    modelo: str


class RespostaPrevisao(BaseModel):
    codigo_ibge: Literal[3530607]
    municipio: str
    emitido_em: datetime
    semana_emissao: date
    coletado_em: datetime
    ultima_semana_entrada: date
    versao_modelo: str
    modo: Literal["referencia", "exploratorio"]
    atraso_semanas: int
    disponibilidade_historica_comprovada: bool
    aviso: str
    previsoes: list[SemanaPrevista]
