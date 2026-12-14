#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

threshold=0.5
case "${1:-base}" in
    base)
        phase=base
        tolerance=0.05
        modes=(original no-credits credits)
        ;;
    limiar-80)
        phase=limiar-80pct
        threshold=0.8
        tolerance=0.05
        modes=(original no-credits credits)
        ;;
    sensibilidade)
        phase=tolerancia-10pct
        tolerance=0.10
        modes=(no-credits credits)
        ;;
    *)
        printf 'Uso: bash src/run_rio_credit_tests.sh [base|limiar-80|sensibilidade]\n' >&2
        exit 2
        ;;
esac

if [[ -x .venv/bin/python && -x .venv/bin/sumo ]]; then
    export PATH="$PWD/.venv/bin:$PATH"
    runner=(.venv/bin/python)
else
    runner=(uv run --locked python)
fi

destination="output/rio-0700-0800/$phase"
mkdir -p "$destination"
batch=$(mktemp -d "$destination/lote.XXXXXXXX")
printf 'Saídas em %s\n' "$batch"

for mode in "${modes[@]}"; do
    log="$batch/$mode.log"
    printf 'Rodando %s. Acompanhe em %s\n' "$mode" "$log"
    if ! /usr/bin/time -p -o "$batch/$mode.time" "${runner[@]}" src/run.py \
        --mode "$mode" --output "$batch" --begin 25200 --seconds 3600 \
        --seed 2136 --routing-algorithm dijkstra --rerouting-threads 1 \
        --participants 1 --threshold "$threshold" --round-seconds 300 \
        --horizon 300 --interval 60 --headway 1.45 \
        --max-extra 600 --max-fraction 0.5 --credit-award 1 --credit-debit 1 \
        --benefit-tolerance "$tolerance" >"$log" 2>&1; then
        printf 'Execução interrompida em %s. Consulte %s\n' "$mode" "$log" >&2
        exit 1
    fi

    metrics=("$batch/$mode"-*/metrics.json)
    if [[ ${#metrics[@]} -ne 1 || ! -f "${metrics[0]}" ]]; then
        printf 'Métricas ausentes ou ambíguas para %s em %s\n' "$mode" "$batch" >&2
        exit 1
    fi
    printf 'Concluído: %s\n' "${metrics[0]}"
done
