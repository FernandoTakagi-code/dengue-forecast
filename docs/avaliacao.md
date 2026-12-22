# Avaliação temporal

Variáveis: últimas contagens disponíveis, defasagens de 1 a 51 semanas,
médias móveis de 4, 8 e 12 semanas, variação de quatro semanas e calendário
cíclico. Não há clima futuro nem indicadores revisados de nowcasting nas entradas.

## Experimento inicial preservado

Os primeiros resultados com parâmetros fixos estão em
`relatorios/experimento_inicial/`. Ridge foi selecionado para duas semanas e
floresta aleatória para três e quatro; nenhum dos selecionados venceu o ingênuo
no teste. Esses resultados não foram apagados.

## Experimento atual: Grid Search

Inspirado no projeto de classificação do autor, agora em arquivos `.py`, sem
notebook. Os candidatos são ingênuo, Ridge, Random Forest Regressor, SVR com
kernel RBF e XGBoost Regressor. SVR é a aplicação da SVM à previsão numérica.

`GridSearchCV` testa **todas** as combinações de uma grade explícita em
`aplicacao/ajuste_modelos.py`: quatro para Ridge, oito para Random Forest, seis
para SVR e oito para XGBoost, em cada horizonte. O ingênuo não tem parâmetros.
A busca usa apenas desenvolvimento anterior a 2023, com três divisões
`TimeSeriesSplit` de 52 semanas e intervalo de expurgo igual ao horizonte mais
cinco semanas. Testes verificam a disponibilidade dos alvos em cada divisão.

A normalização de Ridge e SVR é ajustada dentro do treino de cada divisão, em
um `Pipeline`. Grade, melhores parâmetros, número de combinações e tempo de
ajuste ficam no relatório JSON. Valores negativos são truncados em zero, também
no cálculo do MAE usado pela busca.

**O teste de 2025–2026 já foi consultado no experimento inicial.** Esta versão
ampliada é um experimento adicional; o relatório marca `teste_final_intocado=false`.
A busca não usa o teste, mas esse período já não é uma confirmação independente
de todas as decisões de desenvolvimento. Não será apresentado como tal.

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
