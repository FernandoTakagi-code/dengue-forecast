"""Entrada de hospedagem, com atualização inicial opcional e porta configurável."""

import os
import subprocess
import sys

import uvicorn


def executar() -> None:
    atualizar = os.getenv("ATUALIZAR_AO_INICIAR", "0")
    if atualizar not in {"0", "1"}:
        raise SystemExit("ATUALIZAR_AO_INICIAR deve ser 0 ou 1.")
    if atualizar == "1":
        subprocess.run([sys.executable, "-m", "previsao_dengue", "atualizar"], check=True)
    uvicorn.run("previsao_dengue.api.servidor:aplicacao", host="0.0.0.0",
                port=int(os.getenv("PORT", "8000")))


if __name__ == "__main__":
    executar()
