"""Comandos reproduzíveis; execute python -m previsao_dengue --help."""

import argparse
from pathlib import Path

from previsao_dengue.aplicacao.referencia import avaliar_referencia
from previsao_dengue.infraestrutura.fonte_infodengue import coletar_historico, explorar_historico


def executar() -> None:
    analisador = argparse.ArgumentParser(description="Previsão de dengue — Mogi das Cruzes")
    comandos = analisador.add_subparsers(dest="comando", required=True)
    coleta = comandos.add_parser("coletar", help="Baixar e inspecionar o histórico oficial")
    coleta.add_argument("--pasta-dados", type=Path, default=Path("data"))
    coleta.add_argument("--pasta-relatorios", type=Path, default=Path("relatorios"))
    coleta.add_argument("--ano-inicial", type=int, default=2010)
    referencia = comandos.add_parser("referencia", help="Avaliar a repetição do último valor")
    referencia.add_argument("--copia", type=Path, required=True)
    referencia.add_argument("--pasta-relatorios", type=Path, default=Path("relatorios"))
    argumentos = analisador.parse_args()
    if argumentos.comando == "coletar":
        pasta = coletar_historico(argumentos.pasta_dados, argumentos.ano_inicial)
        resumo = explorar_historico(pasta, argumentos.pasta_relatorios)
        print(f"Cópia salva em: {pasta}")
        print(f"Semanas: {resumo['registros']}; período: "
              f"{resumo['semana_inicial']} a {resumo['semana_final']}")
        print(f"Última semana utilizável: {resumo['ultima_semana_utilizavel']}")
    elif argumentos.comando == "referencia":
        print(avaliar_referencia(argumentos.copia, argumentos.pasta_relatorios))


if __name__ == "__main__":
    executar()
