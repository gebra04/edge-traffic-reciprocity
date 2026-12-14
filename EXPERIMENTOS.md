# Registro de experimentos

## Cenário do Rio de Janeiro

Os pilotos concluídos usaram seed 2136, Dijkstra e uma thread de rerroteamento.
A previsão do coordenador usou horizonte de 300 s, dividido em intervalos de
60 s. A participação indica a fração de veículos elegíveis a desvios nos modos
com coordenador.

| Janela simulada | Limiar de sobrecarga | Participação | Intervalo entre rodadas | Modos | Status | Sobrecarga | Desvios |
| --------------- | -------------------: | -----------: | ----------------------: | ------------------------------------- | --------- | ---: | ---: |
| 04:00–04:10 | 20% | 10% | 120 s | original | Concluído | 0 | 0 |
| 04:00–04:10 | 4% | 10% | 120 s | sem/com créditos | Concluído | 380,59 | 7 |
| 04:00–04:10 | 85% | 50% | 120 s | original | Concluído | 0 | 0 |
| 04:00–04:10 | 85% | 100% | 120 s | original | Concluído | 0 | 0 |
| 04:00–04:10 | 50% | 100% | 300 s | original | Concluído | 0 | 0 |
| 06:00–07:00 | 50% | 100% | 300 s | original | Concluído | 3297,21 | 0 |
| 06:00–07:00 | 50% | 100% | 300 s | sem créditos | Concluído | 1973,97 | 544 |
| 06:00–07:00 | 50% | 100% | 300 s | com créditos | Concluído | 1973,97 | 544 |

Nas linhas das 04:00 às 04:10, `original` resume o lote com os três modos. Sobrecarga é
a soma do excesso observado nos intervalos e Desvios conta os confirmados
por execução. No teste com limiar de 4%, foram atribuídos 54 desvios por
execução e houve um uso de crédito para prioridade no modo com créditos.

| Configuração (limiar / participação) | Pastas em `output/`                                                                    |
| ------------------------------------ | -------------------------------------------------------------------------------------- |
| 20% / 10%                            | `original-xtn302zv`, `no-credits-2c547xm2`, `credits-qsj3sllk`                         |
| 4% / 10%                             | `no-credits-tsj62y_z`, `credits-cx58pi7_`, `credits-6g1xh9yo` (repetição com créditos) |
| 85% / 50%                            | `original-f4f44trb`, `no-credits-zas3krc1`, `credits-5akfkjn_`                         |
| 85% / 100%                           | `original-s66l55k9`, `no-credits-0qsj6tnh`, `credits-sqcjuj2t`                         |
| 50% / 100%, 04:00–04:10              | `original-vlb84vt3`, `no-credits-9464ntw1`, `credits-0hscasxf`                         |

As tentativas com CH e 15 threads foram interrompidas pelo monitor de memória,
conforme o [README](README.md).

### Lote das 06:00 às 07:00

O lote `output/rio-100p.cNPv3Ui7` contém `original-kf0s6ea0`,
`no-credits-6c4x9ny3` e `credits-zngbvkbp`. Os tempos reais estimados pela
criação das pastas e gravação de `metrics.json` foram 33 min 51 s, 1 h 08 min 08 s
e 57 min 57 s, respectivamente. Os gráficos estão em
`output/plots/rio-100p-21600-3600`.

O coordenador atribuiu 1845 desvios sem créditos e 1846 com créditos. Ambos
confirmaram 544 desvios e tiveram 58391 chegadas. O modo com créditos concedeu
431 créditos e registrou dois usos de prioridade, ambos na última rodada,
às 07:00. Entre os créditos concedidos, 328 foram emitidos a partir de 06:50. O maior
número de concessões por intervalo ocorreu entre 06:55 e 07:00 (189),
quando a sobrecarga observada também atingiu o maior valor por intervalo
de cinco minutos (674,62).

### Como configurar a janela

- `--begin` define o início simulado em segundos após a meia-noite.
- `--seconds` define a duração simulada em segundos.
- `--horizon` define quantos segundos à frente o coordenador prevê em cada
  rodada e `--interval` divide essa previsão em janelas de contagem de fluxo.
- `--round-seconds` define o intervalo entre rodadas do coordenador.

Para o lote das 06:00 às 07:00, com Dijkstra e uma thread:

```bash
bash src/run_rio_comparison.sh 21600 3600
```

## Rede de teste de prioridades

O cenário pequeno usou seed 23423, participação de 100%, limiar de 100%,
rodadas a cada 1 s, horizonte de 45 s e intervalos de contagem de 20 s.

| Janela efetiva | Pastas em `output/priority/`              | Resultado                                                                                       |
| -------------- | ----------------------------------------- | ----------------------------------------------------------------------------------------------- |
| 0–104 s        | `no-credits-abjd_3ko`, `credits-vzj2ywjz` | Dois desvios confirmados em cada modo e um uso de crédito para prioridade no modo com créditos. |
| 0–120 s        | `credits-q2o0pbn9`                        | Dois desvios confirmados.                                                                       |

### Validação do setup local

Concluído na rede de teste de prioridades, com SUMO/TraCI 1.28.0 e janela
efetiva de 0 a 120 s em cada execução. Os modos `original`, `no-credits` e `credits`
usam seed 23423, participação de 100%, limiar de 100%, rodadas de 1 s,
horizonte de 45 s, intervalos de 20 s e headway de 20 s. As saídas da
verificação via CLI ficaram em `output/setup/priority/`.

| Modo | Pasta | Chegadas | Desvios atribuídos e confirmados | Excesso observado |
| --- | --- | ---: | ---: | ---: |
| Original | `original-68t0lfg0` | 4 | 0 / 0 | 2 |
| Sem créditos | `no-credits-ze44ca1q` | 4 | 2 / 2 | 0 |
| Com créditos | `credits-3lx4v1iv` | 4 | 2 / 2 | 0 |

O teste automatizado passou com TCP local fora do sandbox, após uma tentativa
interrompida pelo bloqueio do socket no sandbox, antes de iniciar o SUMO.
Nos registros do modo com créditos, A recebeu um crédito aos 19 s e usou um
crédito aos 81 s, quando a prioridade alterou o segundo desvio de `a2` para
`b2`. Os gráficos ficaram em `output/setup/priority-plots/`.

### Validação do lote do Rio no setup local

Planejado para a janela de 04:00 a 04:10 (14400–15000 s), modos
`original`, `no-credits` e `credits`, com os parâmetros padrão de
`src/run_rio_comparison.sh`. Seed 2136, Dijkstra, uma thread de
rerroteamento, participação de 100%, limiar de 50%, rodadas de 300 s,
horizonte de 300 s, intervalos de 60 s e headway de 1,45 s.
O lote fica em `output/rio-100p.kL2EAQCA` e os gráficos em
`output/plots/rio-100p`.

### Validação do comando padrão no Rio

Planejado para o modo `original`, janela de 14400 a 15000 s, seed 2136,
roteamento CH e 15 threads da configuração publicada. Demais parâmetros
padrão do executor, com saída em `output/setup/rio-default/original-is90qhjn/`.

As duas validações do Rio acima foram interrompidas antes de gravar
`metrics.json`. O lote Dijkstra chegou a registrar o passo de 14750 s em
`stats.xml`, e o comando padrão CH ficou na inicialização. A comparação
abaixo usa a configuração específica solicitada posteriormente.

### Comparação de tempo no Rio com limiar de 4%

Planejada para 04:00–04:10 (14400–15000 s), seed 2136, participação de
10%, limiar de 4%, rodadas de 120 s, horizonte de 300 s, intervalos de 60 s
e headway de 1,45 s. Modos `no-credits` e `credits`, com SUMO/TraCI 1.28.0.
As combinações CH (15 threads publicadas) e Dijkstra (uma thread, como no
piloto) serão medidas em sequência pelo tempo de parede de cada comando.
As saídas e os tempos ficam em `output/rio-4pct-comparacao/`.

A primeira tentativa com CH, no modo `no-credits`, foi interrompida após
o congelamento do WSL relatado pelo usuário. O último passo gravado em
`output/rio-4pct-comparacao/CH/no-credits-wyuyhmsh/stats.xml` foi 14576 s
(04:02:56). Não houve `metrics.json` nem tempo de parede final. As demais
combinações ficaram planejadas. O usuário pediu para executar a próxima
tentativa manualmente.

### Bateria de uso de créditos no Rio, 07:00–08:00

Planejada para execução manual. Janela de 25200 a 28800 s no cenário
`dataset/RIO/meso.sumo.cfg`. Seed 2136, Dijkstra, uma thread de rerroteamento,
participação de 100%, limiar de 50%, rodadas a cada 300 s, horizonte de 300 s,
intervalos de 60 s e headway de 1,45 s. Orçamento de 600 s e 50%, concessão
e débito de uma unidade, com identidade baseada no ID da viagem e saldo
inicial zero em cada execução.

| Etapa | Modos | Tolerância de benefício | Status | Pasta de saída prevista |
| --- | --- | --- | --- | --- |
| Comparação principal | `original`, `no-credits`, `credits` | 5% | Concluída | `output/rio-0700-0800/base/lote.EwzcwJkc/` |
| Sensibilidade, se a etapa principal não mostrar uso reproduzível | `no-credits`, `credits` | 10% | Condição não acionada | `output/rio-0700-0800/tolerancia-10pct/` |

Use `bash src/run_rio_credit_tests.sh` para a comparação principal ou
`bash src/run_rio_credit_tests.sh sensibilidade` para a etapa condicional.

Executar em sequência e medir externamente o tempo de parede por modo, com
logs e tempos nas respectivas pastas. O arquivo de demanda contém 118721
partidas programadas das 06:00 às 07:00 e 227509 das 07:00 às 08:00, em
intervalos fechados à esquerda e abertos à direita. O lote de referência
levou cerca de 2 h 40 min no total. A extrapolação proporcional às partidas
dá cerca de 5 h 07 min para a etapa principal e 4 h 02 min adicionais
para a etapa condicional. São referências de planejamento. O tempo pode
variar com a quantidade de veículos ativos e de alternativas avaliadas.

Conferir a janela efetiva em `metrics.json`. Em `decisions.jsonl`, rastrear
o desvio oneroso confirmado, a concessão e o débito `priority_used` da
mesma identidade. Comparar as atribuições da rodada com `no-credits`,
identificar quem foi poupado e quem recebeu o desvio e procurar a primeira
divergência entre as políticas para distinguir efeitos de decisões
anteriores. Reportar separadamente eventos na rodada final. Comparar
sobrecarga observada, chegadas, desvios confirmados e custo previsto dos
desvios, incluindo sua distribuição entre participantes.

#### Resultado parcial da comparação principal

No lote `output/rio-0700-0800/base/lote.EwzcwJkc/`, o modo `original`
foi concluído em `original-svkt10ub/`. A janela efetiva foi 25200–28800 s
e o tempo de parede foi 18406,59 s (5 h 06 min 47 s). Foram 108258 chegadas,
53298 veículos ativos no fim e duração média de 495,19 s entre as viagens
concluídas. O excesso observado foi 33639,45, dos quais 21898,66 (65,1%)
se concentraram entre 07:45 e 08:00. O maior bloco de cinco minutos foi
07:55–08:00, com 8061,14. O `decisions.jsonl` do `original` está vazio.
Na leitura parcial, `no-credits` estava em execução em `no-credits-a_iuc4ch/`,
e `credits` ainda estava planejado no mesmo lote.

#### Resultado final da comparação principal

Os três modos concluíram a janela efetiva 25200–28800 s. Os tempos de parede
somaram 64969,62 s (18 h 02 min 50 s). A execução final terminou em
12/12/2026, às 04:50, no horário local.

| Modo | Pasta no lote | Tempo de parede | Chegadas | Excesso observado | Desvios atribuídos / confirmados |
| --- | --- | --- | ---: | ---: | ---: |
| `original` | `original-svkt10ub` | 5 h 06 min 47 s | 108258 | 33639,45 | 0 / 0 |
| `no-credits` | `no-credits-a_iuc4ch` | 6 h 41 min 47 s | 108514 | 15734,41 | 14238 / 4714 |
| `credits` | `credits-_7127cts` | 6 h 14 min 16 s | 108588 | 17851,31 | 15189 / 4857 |

Em `decisions.jsonl`, `credits` concedeu 3854 créditos e registrou 51 débitos
`priority_used`: 36 antes das 08:00 e 15 na rodada final. A primeira
divergência nas atribuições foi às 07:30. Os veículos 172633 e 428180,
que já tinham recebido um crédito cada após confirmar desvios iniciados
às 07:25, foram desviados novamente em `no-credits` e poupados em
`credits`, com débito de um crédito cada. Os dois modos atribuíram 702
desvios nessa rodada, com dois veículos diferentes em cada modo.

Em relação ao `original`, o excesso observado caiu 53,2% em `no-credits`
e 46,9% em `credits`. Entre os modos do coordenador, `credits` teve
13,5% mais excesso observado, 74 chegadas adicionais e 5,7% menos custo
previsto acumulado dos desvios confirmados. A análise confirma o uso de
crédito para mudar atribuições; a etapa condicional ficou dispensada.

Os arquivos `ranking-prejuizo-no-credits.csv` e
`ranking-prejuizo-credits.csv`, na pasta do lote, ordenam os veículos pelo
custo previsto acumulado dos desvios confirmados, conferido em
`vehicles.json` e `decisions.jsonl`. Entraram no ranking 3682 veículos
em `no-credits` e 3798 em `credits`. Os maiores custos individuais foram
495,35 s para o veículo 181619 em `no-credits` e 569,76 s para o veículo
505917 em `credits`. Os CSVs incluem o custo do mesmo veículo no outro modo.

Em `ranking-prejuizo-credits-ajustado.csv`, o custo líquido estimado é o
custo confirmado em `credits` menos o custo previsto dos desvios
atribuídos em `no-credits` ao mesmo veículo na mesma rodada de um débito
`priority_used`, antes das 08:00. Dos 36 débitos anteriores ao fim da janela,
11 tiveram uma atribuição correspondente, somando 615,98 s de vantagem
estimada. Os 25 sem correspondência e os 15 da rodada final aparecem no
CSV sem desconto. O custo total ajustado foi 252167,86 s.

A pasta `figuras-comparativas/` no lote reúne quatro figuras e os CSVs
agregados de sobrecarga, chegadas e duração, custo dos desvios e uso de
créditos. Entre os 106910 veículos que chegaram nos três modos, a
duração mediana foi 320 s em cada modo. No custo confirmado por veículo
com desvio oneroso, a mediana foi 46,64 s em `no-credits` e 44,09 s em
`credits`, ou 43,91 s após o desconto estimado.

### Repetição no Rio com limiar de 80%

Executada manualmente nos modos `original`, `no-credits` e
`credits`, na mesma janela de 07:00–08:00 (25200–28800 s). Limiar de fluxo
de 80%, tolerância de benefício de 5%, seed 2136, Dijkstra, uma thread,
participação de 100%, rodadas e horizonte de 300 s, intervalos de 60 s e
headway de 1,45 s. Orçamento de 600 s e 50%, concessão e débito de uma
unidade e saldo inicial zero por ID de viagem. Saídas e tempos em
`output/rio-0700-0800/limiar-80pct/lote.*/`.

```bash
bash src/run_rio_credit_tests.sh limiar-80
```

Concluída no lote `output/rio-0700-0800/limiar-80pct/lote.IYC6onEs/`.
Os três arquivos `metrics.json` confirmam a janela efetiva de 25200 a 28800 s.
O tempo de parede somado foi de 9 h 20 min 09 s.

| Modo | Pasta | Tempo de parede | Chegadas | Excesso a 80% | Desvios atribuídos / confirmados |
| --- | --- | --- | ---: | ---: | ---: |
| `original` | `original-ja6wa29d` | 1 h 12 min 51 s | 108258 | 212,79 | 0 / 0 |
| `no-credits` | `no-credits-glklqdoe` | 3 h 49 min 26 s | 108291 | 192,31 | 3595 / 805 |
| `credits` | `credits-9k0n44gb` | 4 h 17 min 52 s | 108322 | 161,55 | 3517 / 775 |

O `decisions.jsonl` de `credits` registra 448 concessões e quatro débitos
de prioridade, às 07:35, 07:45 e duas vezes às 08:00. A primeira
divergência nas atribuições ocorreu às 07:35. O veículo 270408 recebeu
crédito às 07:34:28 após confirmar um desvio de custo previsto de 28,43 s.
Foi poupado na rodada seguinte com débito de um crédito. No modo sem
créditos, recebeu nessa rodada um desvio com custo previsto de 10,50 s.
Esse foi o único débito antes das 08:00 com desvio comparável na mesma rodada.

As figuras e os CSVs estão em `figuras-comparativas/`. Entre os 107247
veículos que chegaram nos três modos deste lote, a mediana de duração foi
322 s em cada modo. A mediana do custo individual entre veículos com
desvio oneroso foi 40,52 s sem créditos e 38,07 s com créditos. Entre os
655 veículos pareados com custo em ao menos um modo, houve 260 reduções,
129 empates e 266 aumentos, tanto antes como após o desconto estimado.

A comparação entre lotes recalculou o excesso com os mesmos limiares de
avaliação. A 50%, os excessos de `no-credits` e `credits` no lote de 80%
foram 34189,41 e 35185,76, acima de 15734,41 e 17851,31 no lote de 50%.
A 80%, os valores foram 192,31 e 161,55 no lote de 80%, ante 48,17 e
48,90 no lote de 50%. O `original` reproduziu as mesmas chegadas e o
mesmo excesso em ambas as avaliações. A configuração mesoscópica do
cenário usa `meso-jam-threshold=-0.9` nos dois lotes.

### Comparação individual dos efeitos do crédito

Figuras e CSVs em `output/rio-0700-0800/efeito-individual/`. A comparação
observada usa somente veículos que chegaram nos dois modos do coordenador
em cada limiar. Para 50%, 107841 veículos pareados tiveram diferença média
de −0,09 m e −0,25 s em `credits` em relação a `no-credits`. Para 80%,
107890 veículos tiveram média de −0,22 m e −0,04 s. As medianas foram zero.

O gráfico da compensação desconta o desvio atribuído ao mesmo veículo na
mesma rodada sem créditos quando há um débito comparável antes das 08:00.
Houve 11 veículos comparáveis a 50%, dos quais cinco tiveram saldo líquido
negativo; o saldo médio foi 36,46 s de custo. A 80%, houve um veículo
comparável, com saldo de 17,93 s de custo após o desconto estimado.
