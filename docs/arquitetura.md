# Arquitetura e decisões

## Responsabilidades

O serviço Python é independente do banco da API Node. Ele coleta dados agregados
oficiais, calcula previsões e publica um contrato HTTP. A API Node continua a
gerenciar histórico, banco, análise de risco e e-mail. Uma falha na previsão
não pode impedir as demais rotas.

```mermaid
flowchart LR
    F[InfoDengue oficial] --> C[Coleta e cópias datadas]
    C --> D[Validação das semanas e disponibilidade]
    D --> T[Experimentos temporais]
    T --> A[Artefato e relatório]
    A --> P[FastAPI: previsão e painel]
    N[API Node: histórico e alertas] -->|HTTP com tempo limite| P
```

- `dominio/`: regras de dados, defasagem de notificação e referências temporais.
- `aplicacao/`: organiza preparação, avaliação e previsão.
- `infraestrutura/`: comunicação com InfoDengue e persistência em arquivos.
- `api/`: recebe HTTP, valida entrada e traduz erros em respostas.
- `interface/`: painel visual em português, sem dados fictícios.
- `tests/`: verifica regras e comportamento observável.
- `relatorios/`: evidências publicáveis, sem chaves ou dados pessoais.

O domínio não conhece FastAPI. A aplicação não envia e-mails nem acessa o banco
Node. Não há necessidade de filas ou múltiplos bancos neste primeiro serviço.

## Vocabulário e estilo

Nomes criados pelo projeto ficam em português, sem acentos nos identificadores
para facilitar portabilidade. Textos exibidos mantêm acentuação. Identificadores
de bibliotecas, campos originais da fonte e `/predict` seguem seus contratos.

## Critérios de aceitação

1. Dados reais do município 3530607, origem e data de coleta rastreáveis.
2. Entradas sem semanas futuras; semanas recentes excluídas por regra explícita.
3. Seleção de modelos sem consultar o período de teste.
4. Resultado exploratório com revisões identificado em cada previsão.
5. Indisponibilidade e dados antigos produzem erros controlados, nunca números inventados.
6. Testes e instruções reproduzíveis; integração Node em branch separada.
