# Roteiro para apresentar o projeto

## Fluxo completo

1. Consultar dados agregados reais de Mogi das Cruzes no InfoDengue.
2. Conferir campos e preservar uma cópia datada, com origem e integridade.
3. Validar contagens e continuidade das semanas; nunca inventar zero para uma lacuna.
4. Excluir a semana em curso e respeitar quatro semanas adicionais de atraso.
5. Calcular variáveis históricas e sazonais disponíveis até o corte.
6. Ajustar parâmetros com Grid Search temporal apenas no desenvolvimento.
7. Selecionar por validação em quatro janelas e comparar com o ingênuo.
8. Avaliar o período de teste, preservar resultados desfavoráveis e declarar limitações.
9. Salvar o artefato e responder por FastAPI, com contrato e erros controlados.
10. Consultar pelo Node com tempo limite; isolar falhas para preservar as demais rotas.

## Cinco perguntas e respostas

### 1. Por que SVR em vez de SVC?

SVC classifica categorias, como sobrevivente ou não sobrevivente. O projeto
precisa prever uma quantidade de casos. SVR aplica a ideia de máquinas de
vetores de suporte à regressão, isto é, à previsão numérica.

### 2. Como você evita vazamento de dados?

Sem embaralhamento; variáveis calculadas apenas até o corte; normalização
ajustada dentro de cada treino; alvos ainda não maturados são expurgados antes
da validação; Grid Search anterior a 2023. Testes alteram semanas posteriores
ao corte e verificam que as entradas não mudam. Porém a série pública contém
revisões: sem versões históricas, não posso afirmar que os valores eram conhecidos
naquela época. Por isso identifico essa avaliação como exploratória e guardo
cópias datadas para avaliação prospectiva.

### 3. Qual foi o melhor modelo?

Na primeira comparação, Ridge foi selecionado para duas semanas e Random Forest
para três e quatro. Com Grid Search, Ridge foi selecionado para os três horizontes.
Os modelos selecionados perderam para o ingênuo no período de teste. Outros
candidatos tiveram erros menores em alguns horizontes, mas promover um deles
depois de ver o teste usaria o teste para escolher. O serviço usa o ingênuo como
padrão e oferece os modelos selecionados apenas em modo exploratório.

### 4. Por que MAE e não acurácia ou ROC-AUC?

O alvo é uma contagem, não uma categoria. MAE é a média do erro absoluto,
expressa em casos, fácil de explicar. O projeto mede cada horizonte separadamente,
inclui erros por ano e analisa semanas altas. Uma média agregada isolada pode
esconder erros durante surtos.

### 5. Como o sistema se comporta se o Python cair?

O Node limita a duração da chamada, valida a resposta e devolve 503 com uma
mensagem em português e orientação de nova tentativa. Não inventa uma previsão.
As demais rotas não esperam o Python. A integração foi testada com timeout,
conexão recusada, JSON inválido e município incorreto. O Python também recusa
artefato ausente, coleta antiga ou histórico insuficiente.

## O que o projeto demonstra no portfólio

Engenharia e modelagem trabalhando juntas: fonte verificável, avaliação temporal,
comparação honesta, código em camadas, testes independentes, contrato entre
serviços, construção Docker e integração contínua. O valor demonstrado não é
uma alegação de acerto garantido nem de impacto epidemiológico ainda não medido.

## Próximos passos mensuráveis

Arquivar previsões na emissão, acumular semanas prospectivas e definir antes da
avaliação o critério de promoção de modelos. Avaliar versões históricas oficiais
se disponíveis, estudar a sensibilidade ao atraso e estimar incerteza com
validação apropriada. Somente depois associar previsões aos alertas existentes.
