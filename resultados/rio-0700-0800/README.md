# Rio de Janeiro · 07:00–08:00

Resultados dos lotes `lote.EwzcwJkc` (limiar de 50%) e `lote.IYC6onEs` (80%), com SUMO 1.28.0 e seed 2136.

- [Tempo de relógio em CSV](tempo-de-relogio.csv), [tabela em PNG](tabela-tempo-de-relogio.png) e [tabela em LaTeX](tabela-tempo-de-relogio.tex).
- [Tabela de resultados em PNG](tabela-resultados.png) e [em LaTeX](tabela-resultados.tex).
- [Dados do lote de 50%](limiar-50/dados) e [seus gráficos](limiar-50/graficos).
- [Dados do lote de 80%](limiar-80/dados) e [seus gráficos](limiar-80/graficos).
- [Índice de figuras e tabelas para o artigo](FIGURAS-E-TABELAS.md).
- [Relatório LaTeX](relatorio.tex) com as tabelas e os gráficos PNG incluídos por [`figuras.tex`](figuras.tex).

O tempo de relógio vem do campo `real` dos arquivos `.time`, que guardam a saída original do medidor. Os CSVs agregados sustentam as figuras. Os JSONs preservam as métricas por execução e usam um caminho relativo para o cenário. Os rankings individuais disponíveis são do lote de 50%. As figuras e tabelas descrevem uma execução por combinação de modo e limiar.

Para compilar, entre nesta pasta e rode `pdflatex relatorio.tex`.

## Efeito individual dos créditos

- Variação de distância e duração da viagem em [50%](efeito-individual/01-variacao-rota-e-duracao-50.png) e [80%](efeito-individual/01-variacao-rota-e-duracao-80.png) e [resumo por limiar](efeito-individual/01-resumo-variacao.csv).
- Compensação por veículo em [50%](efeito-individual/02-compensacao-individual-50.png) e [80%](efeito-individual/02-compensacao-individual-80.png), [saldos comparáveis](efeito-individual/02-saldo-individual.csv) e [todos os débitos](efeito-individual/02-debitos-individuais.csv).
- [Variações pareadas por veículo](efeito-individual/01-variacao-por-veiculo.csv).

As diferenças observadas são calculadas como com créditos menos sem créditos para veículos que chegaram nos dois modos. A vantagem estimada usa débitos antes das 08:00 com uma atribuição comparável ao mesmo veículo na mesma rodada sem créditos.
