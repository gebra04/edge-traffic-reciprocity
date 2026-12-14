# Coordenação distribuída de rotas urbanas com reciprocidade entre nós de borda

Os veículos são os nós de borda. O coordenador recebe o estado da simulação pelo TraCI, gerencia as atribuições de rota e os saldos individuais e associa trechos às regiões TAZ, quando disponíveis. As regiões são divisões da malha viária. O Seminário VIII descreve a arquitetura usada pelo protótipo.

## Instalação e execução

Use Python 3.12 e uv a partir da raiz do repositório. O lock foi verificado no Linux x86-64 com SUMO e TraCI 1.28.0.

```bash
uv sync --locked
uv run --locked src/run.py --help
```

Baixe o arquivo `sumo_sim_perc_mfd.zip` e extraia a pasta `RIO/` em `dataset/`. Mantenha `meso.sumo.cfg`, `RIO.net.xml`, `trips24h_smoothed.rou.xml`, `additional.add.xml` e `taz.xml` juntos. [Coleção de simulações da ETH Zurich](https://doi.org/10.3929/ethz-b-000584669)

Use `--config` para escolher outro cenário. O TraCI usa uma conexão TCP local entre Python e o SUMO. No Rio, o executor usa a semente publicada `2136` e começa em `14400 s` (04h00). A janela padrão dura 600 segundos simulados.

```bash
uv run --locked src/run.py --mode original --seconds 600
uv run --locked src/run.py --mode no-credits --seconds 600
uv run --locked src/run.py --mode credits --seconds 600
```

O modo `original` mantém o rerroteamento periódico publicado. Os dois modos do coordenador zeram a probabilidade e os períodos de rerroteamento periódico para a simulação inteira e mantêm o cálculo inicial exigido pelas viagens dadas como origem e destino. Ambos usam o mesmo sorteio determinístico de participantes por identidade e a mesma geração de candidatas. Cada rota atribuída é lida de volta quando aplicada e monitorada até a chegada ou o cancelamento.

O cenário publicado usa CH e 15 threads de rerroteamento. Para reproduzir o piloto com menor consumo de memória, execute os modos em sequência com as mesmas opções.

```bash
for mode in original no-credits credits; do
    uv run --locked src/run.py --mode "$mode" --seconds 600 \
        --routing-algorithm dijkstra --rerouting-threads 1 \
        --round-seconds 120 --threshold 0.2
done
```

## Hipóteses da primeira implementação

A ATV06 ainda deixa em discussão os parâmetros e a política de créditos. Os valores abaixo são configuráveis. O piloto usa o limiar de 20% para exercitar a previsão numa janela curta.

| Parâmetro | Padrão | Uso |
| --- | ---: | --- |
| `--begin` | Início definido pelo cenário | Horário de início em segundos após a meia-noite |
| `--seconds` | 600 s | Duração solicitada da simulação, limitada pelo fim do cenário |
| `--participants` | 0,10 | Fração selecionada pelo hash da identidade e da semente |
| `--round-seconds` | 60 s | Frequência das decisões |
| `--horizon` | 300 s | Horizonte da previsão por rodada |
| `--interval` | 60 s | Janela de contagem por trecho |
| `--threshold` | 0,85 | Fração da capacidade acima da qual há sobrecarga |
| `--headway` | `meso-tauff` do cenário ou 1,45 s | Tempo de escoamento aproximado por veículo por faixa |
| `--max-extra`, `--max-fraction` | 600 s, 50% | Orçamento acumulado igual ao menor dos dois limites aplicados à primeira estimativa restante da viagem. Cada desvio também respeita 50% do tempo restante da candidata mais rápida naquele momento |
| `--benefit-tolerance` | 0,05 | A prioridade pode escolher desvios com até 5% menos alívio previsto que o melhor |
| `--credit-award`, `--credit-debit` | 1, 1 | Crédito por desvio positivo confirmado e débito de quem usou a prioridade |
| `--identities` | ID da viagem | JSON opcional que associa viagens distintas a uma identidade persistente |

A previsão usa as rotas em vigor dos veículos ativos, a fração restante do trecho atual e a velocidade média do último passo nas vias ocupadas, limitada pela velocidade da via. Nas demais vias usa a velocidade da rede. Mantém essas estimativas fixas durante a rodada. As candidatas são a rota atual, a mais rápida e, quando viável, a mais rápida que evita o maior gargalo removível na rota atual. O grafo usa as conexões e permissões da classe do veículo.

A capacidade estimada no intervalo é `faixas × duração do intervalo ÷ headway`. Essa aproximação de escoamento ignora semáforos, capacidade de conversão e restrições específicas de faixa. A carga é a contagem de passagens na saída da via. A ocupação física é uma medida distinta. O coordenador subtrai as passagens da rota anterior, soma as da candidata e avalia a diferença no excesso total acima do limiar. Só aplica trocas com alívio líquido positivo. Pode haver aumento de carga em algum trecho, que aparece no registro por trecho e intervalo.

O orçamento acumula o custo previsto das atribuições aceitas durante a viagem. Um veículo com desvio pendente fica fora das novas atribuições até passar pelo trecho divergente e reentrar no sufixo comum. Teletransporte ou troca externa de rota cancela o crédito pendente. Os dois modos calculam saldos para auditoria. Somente `credits` usa o saldo nas decisões e realiza débito. Entre desvios de benefício semelhante, prefere desviar quem tem menor saldo. O débito ocorre ao fim da rodada, se o veículo priorizado tiver sido poupado de um novo desvio. As regiões por trecho vêm da primeira associação TAZ listada na configuração. Trechos sem associação ficam sem região no registro.

## Saídas

Cada execução cria uma pasta própria em `output/`. O executor reescreve os destinos na cópia da configuração, incluindo o `edge_data_RIO.xml` do adicional original. Nos modos coordenados e mesoscópicos, a cópia desativa `vehroute-output.exit-times` porque o exportador de horários por via do SUMO 1.28.0 falhou após uma troca de rota no Rio. As rotas finais e as contagens agregadas por via continuam disponíveis.

| Arquivo | Dados |
| --- | --- |
| `metrics.json` | Janela, semente, versão, viagens completas e em andamento, duração média das completas, rotas atribuídas e confirmadas, checagens e sobrescritas |
| `tripinfo.xml` | Duração e status de cada viagem inserida, incluindo as ainda em andamento |
| `flow.xml`, `observed_overload.jsonl` | Contagem observada de saídas e chegadas por intervalo, e células acima do limiar calculado |
| `decisions.jsonl` | Sobrecarga prevista antes e depois, veículos sem alternativa admissível, atribuições, confirmações e créditos |
| `vehicles.json` | Frequência de desvios, custo adicional estimado acumulado, custo confirmado e saldo por participante |
| `occupied_edges.json` | IDs dos trechos ocupados no último passo |

A duração observada da viagem inclui o efeito do tráfego. O custo do desvio no orçamento e no crédito é a diferença **prevista** em relação ao caminho individual mais rápido encontrado na decisão.

## Verificação de decisões sucessivas

```bash
PYTHONPATH=src uv run --locked python -m unittest discover -s tests -v
```

A rede de teste tem um gargalo, um desvio e duas levas de viagens. A identidade A viaja como `a1` e `a2`, e B como `b1` e `b2`. Os dois modos desviaram `a1` no segundo 1 e confirmaram sua passagem pelo desvio no segundo 19. No segundo 81, a versão sem prioridade desviou `a2` e a versão com prioridade desviou `b2`, debitando um crédito de A. Foram quatro chegadas, dois desvios confirmados, 5,6 s de custo estimado acumulado e nenhuma sobrescrita de rota em cada execução.

## Verificação no Rio

A janela de diagnóstico foi de 14400 a 15000 s, com semente 2136, roteamento Dijkstra e uma thread. A instalação com `uv sync --locked --offline` e o SUMO 1.28.0 foram verificados. O ambiente de execução bloqueou a criação do socket TCP local do TraCI. Para validar a simulação e a lógica de controle, as rodadas foram executadas pela API C++ embarcada do mesmo SUMO, chamada pelo executor Python. Os comandos acima usam TraCI e exigem uma sessão que permita TCP local.

| Modo | Chegadas | Duração média das completas | Veículos ativos no fim | Trechos ocupados no fim | Desvios atribuídos e confirmados |
| --- | ---: | ---: | ---: | ---: | ---: |
| Original com Dijkstra | 590 | 142,60 s | 1559 | 1415 | — |
| Coordenador sem prioridade | 590 | 142,60 s | 1559 | 1415 | 0 / 0 |
| Coordenador com prioridade | 590 | 142,60 s | 1559 | 1415 | 0 / 0 |

As duas execuções do coordenador observaram 229 participantes e cinco rodadas. A previsão não encontrou sobrecarga acima de 20% nessa janela. A contagem observada ficou abaixo do limiar nas três políticas. A diferença entre as políticas de crédito foi exercitada na rede de teste.

As tentativas com a configuração publicada (CH e 15 threads) foram interrompidas pelo monitor de memória, com picos amostrados de 2,42 GiB no executável e 2,46 GiB na API embarcada. A janela com esses parâmetros ficou sem métricas finais. Os resultados acima são do piloto com Dijkstra.

## Gráficos das execuções

Passe os diretórios das execuções concluídas. Para comparar modos, selecione uma
execução por modo com o mesmo cenário, seed, janela, versão do simulador e
parâmetros. O `uv` instala o Matplotlib no ambiente isolado do script.

```bash
uv run --script src/plot_results.py \
    output/no-credits-tsj62y_z output/credits-cx58pi7_ \
    --out output/plots/rio-limiar-4pct
```

- **`viagens.png`** mostra chegadas acumuladas e as distribuições de duração e
  tempo perdido entre as viagens concluídas. A legenda mostra as chegadas sobre
  o total de viagens registradas, incluindo as que ficaram em andamento.
- **`sobrecarga.png`** mostra o excesso de fluxo observado por intervalo e as
  dez vias com maior excesso acumulado. O excesso depende do limiar configurado.
- **`decisoes.png`** mostra a sobrecarga prevista pelo coordenador antes e
  depois de cada rodada, os desvios atribuídos e confirmados, o custo estimado
  dos desvios por identidade e os créditos concedidos e usados. É gerado para
  execuções com coordenador.

### Comparação do Rio com 100% de participação

```bash
bash src/run_rio_comparison.sh
```

O script executa os três modos em sequência, com 600 segundos simulados,
rodadas de 300 segundos e limiar de 50%. Cada lote guarda os dados em uma pasta
`output/rio-100p.*`. Quando os três modos terminam com sucesso, o script usa as
pastas desse lote para atualizar os gráficos em `output/plots/rio-100p`.

Para simular das 06:00 às 07:00, informe o início em segundos após a
meia-noite e a duração em segundos. Os gráficos ficam em
`output/plots/rio-100p-21600-3600`.

```bash
bash src/run_rio_comparison.sh 21600 3600
```
