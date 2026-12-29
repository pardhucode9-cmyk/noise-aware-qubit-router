"""Tables and chart for the check-up prototype. All numbers come from the two CSV files."""

import csv
import statistics as st
from collections import defaultdict

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from qrouter.report import GRID, INK, MUTED, mean_interval

from .model import histories
from .strategies import MEASUREMENT, STRATEGIES

BEGIN, END = "<!-- checkup:begin (generated, do not edit) -->", "<!-- checkup:end -->"
COLORS = {"perfect": "#8a8a8a", "ignored": "#f47230", "reference": "#257de0"}


def read(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def rates(rows, measurement, skip=()):
    """{(strategy, shots): (share of bad connections found, false alarms per chip)}, chips weighted equally."""
    rows = [r for r in rows if r["measurement"] == measurement and r["machine"] not in skip]
    cells = defaultdict(lambda: defaultdict(list))
    for r in rows:
        cells[r["strategy"], int(r["shots"])][r["machine"]].append((int(r["found"]) / int(r["bad"]), int(r["false_alarms"])))
    return {key: tuple(st.mean(st.mean(x[i] for x in runs) for runs in chips.values()) for i in (0, 1))
            for key, chips in cells.items()}


def table_of(rows, columns):
    """Markdown table. `columns` is {heading: (measurement, strategy)}."""
    data = {name: rates(rows, m) for name, (m, _) in columns.items()}
    shots = sorted({s for _, s in next(iter(data.values()))})
    lines = ["| Total shots | " + " | ".join(columns) + " |", "|---|" + "---|" * len(columns)]
    for s in shots:
        cells = [data[name][k, s] for name, (_, k) in columns.items()]
        lines.append(f"| {s} | " + " | ".join(f"{100 * f:.0f}% / {a:.1f}" for f, a in cells) + " |")
    return lines


def text(detection, routing):
    machines = {r["machine"]: int(r["bad"]) for r in detection}
    lines = [
        f"{len(machines)} chips, {sum(machines.values())} bad connections in total. Each cell: share of bad connections "
        "found / false alarms per chip.\n",
        "**What measurement errors do** (testing everything, starting from old data)\n",
        *table_of(detection, {label: (m, "screen+old") for m, label in MEASUREMENT.items()}),
        "\n**Which way of testing is best?** (real measurement errors, with reference batch)\n",
        *table_of(detection, {label: ("reference", k) for k, label in STRATEGIES.items()}),
        "\n**The same with perfect measurement** (the first version of this prototype)\n",
        *table_of(detection, {label: ("perfect", k) for k, label in STRATEGIES.items()}),
        "\n**Chip by chip at 320 shots** (testing everything, starting from old data)\n",
        "| Chip | Qubits misread over 10% of the time | " + " | ".join(MEASUREMENT.values()) + " |",
        "|---|---|" + "---|" * len(MEASUREMENT),
    ]
    for h in histories():
        others = [x for x in machines if x != h.machine]
        cells = [rates(detection, m, others)["screen+old", 320] for m in MEASUREMENT]
        lines.append(f"| {h.machine} | {int((h.new_readout > 0.1).sum())} of {len(h.new_readout)} | "
                     + " | ".join(f"{100 * f:.0f}% / {a:.1f}" for f, a in cells) + " |")
    names = [k for k in routing[0] if k not in ("machine", "case", "seed")]
    lines += [f"\n**Does it help the router?** {len(routing)} patches of 6 qubits, each with at least one bad connection, 4-qubit QFT.\n",
              "| What the router knows | Mean fidelity | Gain over fewest SWAPs | 95% interval |", "|---|---|---|---|"]
    base = [float(r["fewest SWAPs"]) for r in routing]
    for name in names:
        v = [float(r[name]) for r in routing]
        d = [a - b for a, b in zip(v, base)]
        if name == "fewest SWAPs":
            lines.append(f"| nothing (fewest SWAPs) | {st.mean(v):.3f} | - | - |")
        else:
            lo, hi = mean_interval(d)
            lines.append(f"| {name} | {st.mean(v):.3f} | {st.mean(d):+.3f} | {lo:+.3f} to {hi:+.3f} |")
    return "\n".join(lines) + "\n"


def chart(detection, path):
    tables = {m: rates(detection, m) for m in MEASUREMENT}
    shots = sorted({s for _, s in tables["perfect"]})
    fig, axes = plt.subplots(1, 2, figsize=(9.4, 3.7))
    for i, (ax, title) in enumerate(zip(axes, ("Bad connections found (%)", "False alarms per chip"))):
        for k, label in MEASUREMENT.items():
            y = [tables[k]["screen+old", s][i] * (100 if i == 0 else 1) for s in shots]
            ax.plot(range(len(shots)), y, color=COLORS[k], linewidth=2, marker="o", markersize=6, markeredgecolor="white", label=label)
        ax.set_xticks(range(len(shots)), shots)
        ax.set_ylim(bottom=0, top=103 if i == 0 else None)
        ax.set_title(title, loc="left", fontsize=10.5, color=INK)
        ax.set_xlabel("Total shots spent on the whole chip", fontsize=9, color=MUTED)
        ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
        ax.grid(axis="y", color=GRID, linewidth=0.8)
        ax.tick_params(length=0, colors=MUTED, labelsize=9)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center", ncols=3, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, -0.08))
    fig.tight_layout()
    fig.savefig(path, dpi=160, facecolor="white", bbox_inches="tight")
    plt.close(fig)


def write_report(folder, readme):
    detection, routing = read(folder / "detection.csv"), read(folder / "routing.csv")
    body = text(detection, routing)
    (folder / "summary.md").write_text(body, encoding="utf-8", newline="\n")
    chart(detection, folder / "chart_checkup.png")
    if readme.exists():
        head, rest = readme.read_text(encoding="utf-8").split(BEGIN)
        readme.write_text(f"{head}{BEGIN}\n{body}{END}{rest.split(END)[1]}", encoding="utf-8", newline="\n")
