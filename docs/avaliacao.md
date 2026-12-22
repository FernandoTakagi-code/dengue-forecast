# Avaliação temporal

Variáveis: últimas contagens disponíveis, defasagens de 1 a 51 semanas,
médias móveis de 4, 8 e 12 semanas, variação de quatro semanas e calendário
cíclico. Não há clima futuro nem indicadores revisados de nowcasting nas entradas.

Modelos fixados: ingênuo, Ridge com normalização e alpha=10, floresta aleatória
com 200 árvores e folhas de no mínimo cinco amostras, SVR RBF com normalização,
C=100 e epsilon=1. A normalização é ajustada dentro do treino de cada janela.
Não há escolha de parâmetros com dados de teste. Valores negativos são truncados
em zero igualmente para todos os modelos.

Validação com quatro janelas semestrais em 2023 e 2024. Cada janela usa treino
expansivo anterior, com expurgo de alvos que ainda não teriam maturado pelo
atraso assumido. O modelo com menor MAE agregado é escolhido por horizonte,
incluindo o ingênuo como candidato. O teste começa em 05/01/2025, usa o mesmo
modelo fixo durante todo o período e termina quando todos os horizontes possuem
alvo maturado na coleta. Não há embaralhamento.

Após congelar as métricas, os modelos selecionados são reajustados com os alvos
maturados até a coleta para gerar o artefato operacional. Esse reajuste não é
usado para recalcular as métricas de teste.

As saídas incluem MAE por horizonte, por ano e em semanas altas (limiar definido
pelo percentil 90 do treino, sem usar a distribuição do teste). Também incluem
previsões individuais e auditoria das datas de cada janela.

**Limite:** todas essas comparações históricas usam a versão revisada coletada
hoje. O expurgo evita sobreposição temporal no código, mas não desfaz revisões
retrospectivas. Não é possível afirmar disponibilidade histórica comprovada.
Por isso, a referência é o padrão do serviço; a seleção treinada é explicitamente
exploratória. O próximo critério de promoção deve ser um protocolo prospectivo
fixado antes de observar seus resultados, com previsões arquivadas na emissão.
