# /// script
# requires-python = ">=3.12"
# dependencies = ["matplotlib>=3.9,<4"]
# ///
"""Gera gráficos a partir de execuções concluídas de src/run.py."""

import argparse
from collections import Counter, defaultdict
from itertools import accumulate
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt


MODES = {
    "original": ("Original", "#64748b", ":"),
    "no-credits": ("Sem créditos", "#d97706", "--"),
    "credits": ("Com créditos", "#007b83", "-"),
}


def xml_rows(path, tag):
    """Lê os filhos diretos do XML sem manter o documento em memória."""
    events = ET.iterparse(path, events=("start", "end"))
    _, root = next(events)
    depth = 0
    for event, node in events:
        if event == "start":
            depth += 1
            continue
        if depth == 1:
            if node.tag == tag:
                yield node
            root.remove(node)
        depth -= 1


def journal(path):
    with path.open() as source:
        for line in source:
            if line.strip():
                yield json.loads(line)


def signature(metrics):
    return (
        metrics["scenario"], metrics["seed"], metrics["start_s"], metrics["end_s"],
        metrics["simulator"], metrics["parameters"],
    )


def save(fig, directory, name):
    fig.savefig(directory / f"{name}.png", dpi=170)
    plt.close(fig)


def finish(axis, title, ylabel, xlabel="Tempo desde o início (min)"):
    axis.set(title=title, xlabel=xlabel, ylabel=ylabel)
    axis.grid(axis="y", alpha=0.25)
    if axis.get_legend_handles_labels()[0]:
        axis.legend(fontsize="small")


def plot_trips(runs, directory):
    fig, axes = plt.subplots(1, 3, figsize=(14, 4.4), layout="constrained")
    for path, metrics, label, color, style in runs:
        start = metrics["start_s"]
        trips = defaultdict(list)
        for trip in xml_rows(path / "tripinfo.xml", "tripinfo"):
            arrival = float(trip.attrib["arrival"])
            if arrival >= 0:
                trips["arrival"].append((arrival - start) / 60)
                trips["duration"].append(float(trip.attrib["duration"]))
                trips["timeLoss"].append(float(trip.attrib["timeLoss"]))
        tracked = metrics["completed_trips"] + metrics["unfinished_tripinfo"]
        arrival = sorted(trips["arrival"])
        axes[0].step(
            [0, *arrival, (metrics["end_s"] - start) / 60],
            [0, *range(1, len(arrival) + 1), len(arrival)],
            where="post", label=f"{label} ({len(arrival)}/{tracked})", color=color, ls=style,
        )
        for axis, field in zip(axes[1:], ("duration", "timeLoss")):
            values = sorted(trips[field])
            if values:
                fractions = [100 * rank / len(values) for rank in range(1, len(values) + 1)]
                axis.step([0, *values], [0, *fractions], where="post",
                          label=label, color=color, ls=style)
    finish(axes[0], "Chegadas acumuladas", "Viagens concluídas")
    finish(axes[1], "Duração das viagens concluídas", "% das viagens", "Duração (s)")
    finish(axes[2], "Tempo perdido nas viagens concluídas", "% das viagens", "Tempo perdido (s)")
    save(fig, directory, "viagens")


def plot_overload(runs, directory):
    fig, axes = plt.subplots(2, 1, figsize=(9, 7), layout="constrained")
    totals_by_run = []
    for path, metrics, label, color, style in runs:
        start, end = metrics["start_s"], metrics["end_s"]
        intervals = defaultdict(float)
        edges = Counter()
        for row in journal(path / "observed_overload.jsonl"):
            intervals[row["start_s"]] += row["excess"]
            edges[row["edge"]] += row["excess"]
        totals_by_run.append((color, label, edges))
        boundaries = []
        for interval in xml_rows(path / "flow.xml", "interval"):
            begin, stop = float(interval.attrib["begin"]), float(interval.attrib["end"])
            if start <= begin < stop <= end:
                boundaries.append((begin, stop))
        if boundaries:
            x = [(begin - start) / 60 for begin, _ in boundaries]
            y = [intervals[begin] for begin, _ in boundaries]
            axes[0].step([*x, (boundaries[-1][1] - start) / 60], [*y, y[-1]],
                         where="post", label=label, color=color, ls=style)

    # Ordena pela maior sobrecarga da via em qualquer execução do grupo.
    peak = Counter()
    for _, _, edges in totals_by_run:
        peak |= edges
    top = [edge for edge, _ in peak.most_common(10)]
    if top:
        width = 0.8 / len(totals_by_run)
        for i, (color, label, edges) in enumerate(totals_by_run):
            positions = [j - 0.4 + width * (i + 0.5) for j in range(len(top))]
            axes[1].barh(positions, [edges[edge] for edge in top], width,
                         color=color, label=label)
        axes[1].set_yticks(range(len(top)), top)
        axes[1].invert_yaxis()
    else:
        axes[1].text(0.5, 0.5, "Nenhum excesso de fluxo registrado",
                     ha="center", va="center", transform=axes[1].transAxes)
        axes[1].set_yticks([])
    threshold = runs[0][1]["parameters"]["threshold"]
    finish(axes[0], f"Sobrecarga observada por intervalo (limiar de {threshold:.0%})",
           "Veículos acima do limiar")
    finish(axes[1], "Vias com maior excesso acumulado", "ID da via",
           "Soma do excesso nos intervalos")
    save(fig, directory, "sobrecarga")


def plot_decisions(runs, directory):
    controlled = [run for run in runs if run[1]["mode"] != "original"]
    if not controlled:
        return
    fig, axes = plt.subplots(2, 2, figsize=(12, 7.5), layout="constrained")
    for path, metrics, label, color, style in controlled:
        events = defaultdict(list)
        start = metrics["start_s"]
        for row in journal(path / "decisions.jsonl"):
            events[row["event"]].append(row)
        rounds = events["round"]
        threshold = metrics["parameters"]["threshold"]
        x = [(row["time_s"] - start) / 60 for row in rounds]
        before = [
            sum(max(0, cell["before"] - threshold * cell["capacity"]) for cell in row["overload"])
            for row in rounds
        ]
        axes[0, 0].plot(x, before, ls=style, color=color, label=f"{label} · antes")
        axes[0, 0].plot(x, [row["residual"] for row in rounds], ls=style, marker=".",
                        color=color, alpha=0.65, label=f"{label} · depois")
        end = (metrics["end_s"] - start) / 60
        for event, name in (("assigned", "atribuídos"), ("confirmed", "confirmados")):
            times = [(row["time_s"] - start) / 60 for row in events[event]]
            axes[0, 1].step([0, *times, end], [0, *range(1, len(times) + 1), len(times)],
                            where="post", ls=style, color=color,
                            alpha=1 if event == "assigned" else 0.55, label=f"{label} · {name}")
        vehicles = json.loads((path / "vehicles.json").read_text())
        costs = sorted((row["confirmed_cost"] for row in vehicles.values()
                        if row["confirmed"]), reverse=True)
        if costs:
            axes[1, 0].step(range(1, len(costs) + 1), costs, where="mid",
                            ls=style, color=color, marker=".", label=label)
        for direction, name in ((1, "concedidos"), (-1, "usados")):
            balances = [row for row in events["balance"] if direction * row["delta"] > 0]
            times = [(row["time_s"] - start) / 60 for row in balances]
            totals = [0, *accumulate(abs(row["delta"]) for row in balances)]
            axes[1, 1].step([0, *times, end], [*totals, totals[-1]], where="post",
                            ls=style, color=color, alpha=1 if direction > 0 else 0.55,
                            label=f"{label} · {name}")
    if not axes[1, 0].has_data():
        axes[1, 0].text(0.5, 0.5, "Nenhum desvio confirmado",
                        ha="center", va="center", transform=axes[1, 0].transAxes)
    finish(axes[0, 0], "Sobrecarga prevista antes e depois da decisão", "Excesso no horizonte")
    finish(axes[0, 1], "Desvios acumulados", "Desvios")
    finish(axes[1, 0], "Custo estimado dos desvios confirmados", "Custo acumulado por identidade (s)",
           "Identidades ordenadas por custo")
    finish(axes[1, 1], "Movimentação de créditos", "Créditos acumulados")
    save(fig, directory, "decisoes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", metavar="EXECUÇÃO", type=Path, nargs="+")
    parser.add_argument("--out", type=Path, default=Path("output/plots"))
    args = parser.parse_args()

    runs = []
    seen = set()
    for path in args.runs:
        metrics_path = path / "metrics.json"
        if not metrics_path.is_file():
            parser.error(f"execução sem metrics.json: {path}")
        metrics = json.loads(metrics_path.read_text())
        if runs and signature(metrics) != signature(runs[0][1]):
            parser.error(f"cenário, seed, janela, simulador ou parâmetros diferentes: {path}")
        mode = metrics["mode"]
        if mode in seen:
            parser.error(f"selecione uma execução por modo: {mode}")
        seen.add(mode)
        required = ["tripinfo.xml", "flow.xml", "observed_overload.jsonl"]
        if mode != "original":
            required += ["decisions.jsonl", "vehicles.json"]
        for filename in required:
            if not (path / filename).is_file():
                parser.error(f"arquivo de saída ausente: {path / filename}")
        runs.append((path, metrics, *MODES[mode]))

    args.out.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"axes.spines.top": False, "axes.spines.right": False})
    plot_trips(runs, args.out)
    plot_overload(runs, args.out)
    plot_decisions(runs, args.out)
    print(f"Gráficos gerados em {args.out.resolve()}")


if __name__ == "__main__":
    main()
