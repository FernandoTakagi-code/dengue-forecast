# Dados e disponibilidade temporal

Fonte primária: [API pública do InfoDengue](https://info.dengue.mat.br/services/api).
Consulta: `geocode=3530607`, `disease=dengue`, `format=csv`, todas as semanas
desde 2010. A coleta exige resposta válida, município correto, contagens finitas
e não negativas, semanas únicas, consecutivas e iniciadas no domingo.
Não preenche lacunas com zero. Os campos são conferidos no CSV real.

`casos` é o alvo: notificações por semana de início dos sintomas, não necessariamente
confirmadas. `casos_est` é estimativa do nowcasting da fonte e sofre revisões.
O modelo não recebe `casos_est`, Rt, clima futuro nem alertas retrospectivos.

## Semanas incompletas

Por padrão, somente semanas encerradas há pelo menos quatro semanas entram nas
variáveis de previsão. Essa margem é uma hipótese conservadora, não uma garantia
de consolidação. Exemplo: emissão na semana iniciada em 2026-12-20 usa contagens
até 2026-11-15. Os alvos de 2, 3 e 4 semanas são relativos à **semana de emissão**,
e não à última contagem disponível. Isso evita chamar de previsão futura uma
estimativa que já está no passado.

## Limitação que não pode ser escondida

O histórico atual não informa qual era a contagem publicada em cada data passada.
Mesmo `casos` pode receber notificações atrasadas. Um teste com série revisada e
defasagem é exploratório: não prova ausência de informação futura nas revisões.

Cada coleta cria uma pasta imutável com `historico.csv` e `metadados.json`, incluindo
instante UTC, URL, município, cobertura e resumo de integridade SHA-256.
`selecionar_copia_disponivel` só permite cópias coletadas até a emissão, e recusa
datas históricas sem cópia. Dessa forma, o sistema não inventa dados disponíveis
no passado. Para avaliação estrita futura, guardar previsões emitidas e avaliar
seus alvos após maturação; obter um arquivo oficial de versões históricas seria
necessário para reconstruir o passado.

## Reproduzir

```powershell
.venv/Scripts/python -m previsao_dengue coletar
```

`relatorios/exploracao.json` publica cobertura, campos, nulos, pico e totais anuais.
`data/raw/` fica fora do Git. A versão exata da coleta pode ser identificada pelo
resumo SHA-256; novas execuções consultam a versão vigente da fonte.
