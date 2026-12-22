"""Comandos reproduzíveis; execute python -m previsao_dengue --help."""

import argparse
from pathlib import Path

from previsao_dengue.aplicacao.referencia import avaliar_referencia
from previsao_dengue.aplicacao.treinamento import treinar_e_comparar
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
    treino = comandos.add_parser("treinar", help="Comparar modelos e salvar o selecionado")
    treino.add_argument("--copia", type=Path, required=True)
    treino.add_argument("--pasta-relatorios", type=Path, default=Path("relatorios"))
    treino.add_argument("--pasta-artefatos", type=Path, default=Path("artifacts"))
    atualizar = comandos.add_parser("atualizar", help="Coletar, avaliar referência e treinar")
    atualizar.add_argument("--pasta-dados", type=Path, default=Path("data"))
    atualizar.add_argument("--pasta-relatorios", type=Path, default=Path("relatorios"))
    atualizar.add_argument("--pasta-artefatos", type=Path, default=Path("artifacts"))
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
    elif argumentos.comando == "treinar":
        resultado = treinar_e_comparar(
            argumentos.copia, argumentos.pasta_relatorios, argumentos.pasta_artefatos
        )
        for linha in resultado["resultados"]:
            print(f"{linha['horizonte_semanas']} semanas | {linha['modelo']} | "
                  f"MAE teste: {linha['mae_teste']:.2f}")
    elif argumentos.comando == "atualizar":
        pasta = coletar_historico(argumentos.pasta_dados)
        explorar_historico(pasta, argumentos.pasta_relatorios)
        avaliar_referencia(pasta, argumentos.pasta_relatorios)
        treinar_e_comparar(pasta, argumentos.pasta_relatorios, argumentos.pasta_artefatos)
        print("Dados e artefato atualizados. Modelos avançados continuam exploratórios.")


if __name__ == "__main__":
    executar()
