"""FastAPI sem dependência de banco, e-mail ou acesso à fonte por requisição."""

import logging
import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from previsao_dengue.api.contratos import PedidoPrevisao, RespostaPrevisao
from previsao_dengue.aplicacao.previsao import PrevisaoIndisponivel, gerar_previsao
from previsao_dengue.infraestrutura.repositorio_modelo import RepositorioModelo

registrador = logging.getLogger(__name__)


def criar_aplicacao(caminho_modelo: Path | None = None) -> FastAPI:
    aplicacao = FastAPI(
        title="Previsão de Dengue — Mogi das Cruzes", version="0.1.0",
        description="Horizontes de 2, 3 e 4 semanas. Dados municipais reais do InfoDengue.",
    )
    repositorio = RepositorioModelo(
        caminho_modelo or Path(os.getenv("CAMINHO_MODELO", "artifacts/previsao.joblib"))
    )
    aplicacao.state.repositorio = repositorio

    @aplicacao.exception_handler(RequestValidationError)
    async def entrada_invalida(_requisicao: Request, erro: RequestValidationError):
        return JSONResponse(status_code=422, content={
            "erro": "Entrada inválida. Confira município, modo e horizontes de 2, 3 ou 4 semanas.",
            "campos": [list(falha["loc"]) for falha in erro.errors()],
        })

    @aplicacao.exception_handler(PrevisaoIndisponivel)
    async def previsao_indisponivel(_requisicao: Request, erro: PrevisaoIndisponivel):
        registrador.warning("Previsão indisponível: %s", erro)
        return JSONResponse(status_code=503, headers={"Retry-After": "60"}, content={
            "erro": str(erro), "codigo": "PREVISAO_INDISPONIVEL",
        })

    @aplicacao.get("/health", summary="Verificar se o processo está funcionando", tags=["Saúde"])
    def verificar_processo():
        return {"situacao": "ativo"}

    @aplicacao.get("/ready", summary="Verificar modelo e atualização dos dados", tags=["Saúde"])
    def verificar_prontidao():
        resposta = gerar_previsao(repositorio.carregar(), [2], "referencia")
        return {"situacao": "pronto", "coletado_em": resposta["coletado_em"]}

    @aplicacao.post("/predict", response_model=RespostaPrevisao,
                    summary="Prever casos notificados nas próximas semanas", tags=["Previsão"])
    def prever(pedido: PedidoPrevisao):
        return gerar_previsao(repositorio.carregar(), pedido.horizontes, pedido.modo)

    @aplicacao.get("/modelos", summary="Consultar métricas e limitações da avaliação", tags=["Previsão"])
    def consultar_modelos():
        return repositorio.carregar()["relatorio"]

    return aplicacao


aplicacao = criar_aplicacao()
