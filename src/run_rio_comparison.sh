#!/usr/bin/env bash
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
if (( $# != 0 && $# != 2 )); then
    printf 'Uso: bash src/run_rio_comparison.sh [INÍCIO_EM_SEGUNDOS DURAÇÃO_EM_SEGUNDOS]\n' >&2
    exit 2
fi

timing=(--seconds 600)
plots=output/plots/rio-100p
if (( $# == 2 )); then
    if [[ ! $1 =~ ^[0-9]+$ || ! $2 =~ ^[1-9][0-9]*$ ]]; then
        printf 'Informe o início e a duração em segundos inteiros, com duração positiva.\n' >&2
        exit 2
    fi
    timing=(--begin "$1" --seconds "$2")
    plots="output/plots/rio-100p-${1}-${2}"
fi

mkdir -p output
batch=$(mktemp -d output/rio-100p.XXXXXXXX)
runs=()

for mode in original no-credits credits; do
    uv run --locked src/run.py --mode "$mode" --output "$batch" "${timing[@]}" \
        --routing-algorithm dijkstra --rerouting-threads 1 \
        --round-seconds 300 --threshold 0.5 \
        --participants 1

    matches=("$batch/$mode"-*)
    if [[ ${#matches[@]} -ne 1 || ! -f "${matches[0]}/metrics.json" ]]; then
        printf 'Esperava uma execução concluída para %s em %s\n' "$mode" "$batch" >&2
        exit 1
    fi
    runs+=("${matches[0]}")
done

uv run --script src/plot_results.py "${runs[@]}" --out "$plots"
