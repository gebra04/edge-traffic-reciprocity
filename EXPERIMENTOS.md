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
