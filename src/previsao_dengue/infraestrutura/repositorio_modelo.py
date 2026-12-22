"""Leitura controlada do artefato local; nunca recebe caminhos do cliente HTTP."""

from pathlib import Path
from threading import Lock

import joblib

from previsao_dengue.aplicacao.previsao import PrevisaoIndisponivel


class RepositorioModelo:
    def __init__(self, caminho: Path):
        self.caminho = caminho
        self._assinatura = None
        self._artefato = None
        self._trava = Lock()

    def carregar(self) -> dict:
        with self._trava:
            try:
                estado = self.caminho.stat()
                assinatura = (estado.st_mtime_ns, estado.st_size)
                if assinatura != self._assinatura:
                    artefato = joblib.load(self.caminho)
                    if artefato.get("versao") != 1:
                        raise ValueError("Versão de artefato incompatível.")
                    self._artefato = artefato
                    self._assinatura = assinatura
                return self._artefato
            except Exception as erro:
                raise PrevisaoIndisponivel(
                    "Artefato indisponível. Execute a coleta e o treinamento."
                ) from erro
