"""Step 4: charts.   ./venv/bin/python charts.py -> charts/01_latency.png, 02_volume.png, 03_psych.png, 04_missing.png, 05_traceability.png"""
import shutil
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).parent
R = HERE / "results"
INK, DIM, GRID, BG, BLUE, ORANGE, GRAY = "#f2f2f0", "#8a8a87", "#1d1d1d", "#0b0b0b", "#3987e5", "#d95926", "#9a9a96"
plt.rcParams.update({"figure.facecolor": BG, "axes.facecolor": BG, "savefig.facecolor": BG, "text.color": INK,
                     "axes.edgecolor": "#3a3a3a", "axes.labelcolor": DIM, "xtick.color": DIM, "ytick.color": DIM,
                     "axes.grid": True, "axes.axisbelow": True, "grid.color": GRID, "grid.linewidth": 1,
                     "axes.spines.top": False, "axes.spines.right": False,
                     "font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 11, "axes.titlesize": 13,
                     "axes.titlelocation": "left", "axes.titlepad": 12})
DOT = shutil.which("dot") or str(Path.home() / "micromamba" / "envs" / "analyst" / "bin" / "dot")
NAMES = {"OP_18b": "median ED stay (OP-18b)", "OP_18c": "psychiatric ED stay (OP-18c)", "OP_22": "left without being seen (OP-22)", "EDV": "ED volume (EDV)"}


def save(fig, name):
    fig.tight_layout(); fig.savefig(HERE / "charts" / name, dpi=150); plt.close(fig)


def main():
    (HERE / "charts").mkdir(exist_ok=True)
    lat = pd.read_csv(R / "latency.csv", parse_dates=["period_start", "period_end", "released"]).iloc[::-1].reset_index(drop=True)
    today = pd.Timestamp("2026-10-01")
    fig, ax = plt.subplots(figsize=(10, 3.4))
    for i, r in lat.iterrows():
        ax.barh(i, (r["period_end"] - r["period_start"]).days, left=r["period_start"], color=BLUE, height=0.45)
        ax.barh(i, (r["released"] - r["period_end"]).days, left=r["period_end"], color=GRAY, height=0.45)
        ax.text(r["released"] + pd.Timedelta(days=12), i, f"{r['days_from_period_end_to_release']} days to publish", va="center", color=INK, fontsize=9)
    ax.axvline(today, color=ORANGE, linewidth=2)
    ax.text(today, -0.75, " today (1 Oct 2026)", color=ORANGE, fontsize=9)
    ax.set_yticks(range(len(lat)), [NAMES[m] for m in lat["measure"]])
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7])); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.set_xlim(pd.Timestamp("2023-12-01"), pd.Timestamp("2027-04-01")); ax.set_ylim(-0.9, len(lat) - 0.5)
    ax.grid(axis="y", visible=False)
    ax.set_title("What the newest CMS release measures (blue) and how long it took to publish (gray)")
    save(fig, "01_latency.png")

    v = pd.read_csv(R / "by_volume.csv")
    fig, ax = plt.subplots(figsize=(10, 3.4))
    ax.bar(v["volume"], v["median_minutes_op18b"], color=BLUE, width=0.55)
    for i, (m, n) in enumerate(zip(v["median_minutes_op18b"], v["hospitals"])):
        ax.text(i, m + 4, f"{m:g} min", ha="center", color=INK, fontsize=10)
        ax.text(i, 8, f"{n:,} hospitals", ha="center", color=BG, fontsize=8.5)
    ax.set_ylabel("median ED stay, patients sent home"); ax.set_ylim(0, 230); ax.grid(axis="x", visible=False)
    ax.set_xlabel("CMS emergency department volume category")
    ax.set_title("Bigger EDs keep patients longer, so compare like with like")
    save(fig, "02_volume.png")

    d = pd.read_csv(R / "distribution.csv").set_index("measure")
    fig, ax = plt.subplots(figsize=(10, 3.2))
    for i, (m, col) in enumerate([("OP_18b", BLUE), ("OP_18c", ORANGE)]):
        r = d.loc[m]
        ax.plot([r["p10"], r["p90"]], [i, i], color=col, linewidth=2)
        ax.plot([r["p25"], r["p75"]], [i, i], color=col, linewidth=9, solid_capstyle="butt")
        ax.plot([r["median"]], [i], "o", color=INK, markersize=7)
        ax.text(r["p90"] + 6, i, f"median {r['median']:g} min", va="center", color=INK, fontsize=10)
    ax.set_yticks([0, 1], ["all patients sent home", "psychiatric patients"]); ax.set_ylim(-0.6, 1.6); ax.set_xlim(0, 520)
    ax.set_xlabel("minutes in the ED, across hospitals (thin: 10th-90th percentile, thick: 25th-75th)")
    pg = pd.read_csv(R / "psych_gap.csv").iloc[0]
    ax.set_title(f"Psychiatric patients wait a median {pg['median_extra_minutes']:g} minutes longer at the same hospital")
    save(fig, "03_psych.png")

    mr = pd.read_csv(R / "missing_reasons.csv")
    cov = pd.read_csv(R / "coverage.csv").set_index("measure")
    short = {"Results are not available for this reporting period.": "not available this period",
             "The number of cases/patients is too few to report.": "too few patients",
             "Data are shown only for hospitals that participate in the Inpatient Quality Reporting (IQR) and Outpatient Quality Reporting (OQR) programs.": "not in the CMS reporting programmes"}
    mr["why"] = mr["reason"].map(short).fillna("other")
    piv = mr.pivot_table(index="measure", columns="why", values="hospitals", aggfunc="sum", fill_value=0).loc[["OP_18b", "OP_22", "OP_18c"]]
    fig, ax = plt.subplots(figsize=(10, 3.8))
    left = np.zeros(len(piv))
    ax.barh(range(len(piv)), cov.loc[piv.index, "with_a_number"], color=BLUE, height=0.5, label="has a value")
    left += cov.loc[piv.index, "with_a_number"].values
    for why, col in [("too few patients", ORANGE), ("not available this period", GRAY), ("not in the CMS reporting programmes", "#5b5b58"), ("other", "#3a3a38")]:
        if why in piv:
            ax.barh(range(len(piv)), piv[why], left=left, color=col, height=0.5, label=why)
            left += piv[why].values
    ax.set_yticks(range(len(piv)), [NAMES[m] for m in piv.index]); ax.invert_yaxis(); ax.grid(axis="y", visible=False)
    ax.set_xlabel("hospitals in the release (4,658)"); ax.legend(frameon=False, labelcolor=INK, fontsize=8.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.38))
    ax.set_title("Missing values and why: a blank must say which")
    save(fig, "04_missing.png")

    spec = yaml.safe_load((HERE / "requirements.yaml").read_text())
    lines = ['digraph T {', '  graph [bgcolor="#0b0b0b", rankdir=LR, nodesep=0.12, ranksep=1.6];',
             '  node [shape=box, style="rounded,filled", fontname="Helvetica", fontsize=12, fontcolor="#f2f2f0", color="#3a3a3a"];',
             '  edge [color="#5a5a58", arrowhead=none];']
    color = {"Must": "#4a2414", "Should": "#1f3b5c", "Could": "#2a2a2a"}
    files = set()
    for req in spec["requirements"]:
        title = req["title"].replace('"', "'")
        lines.append(f'  "{req["id"]}" [label="{req["id"]}  {req["priority"]}\\n{title}", fillcolor="{color[req["priority"]]}"];')
        for f in dict.fromkeys(ev["file"] for ev in req["evidence"]):
            files.add(f); lines.append(f'  "{req["id"]}" -> "{f}";')
    for f in sorted(files):
        lines.append(f'  "{f}" [label="results/{f}", fillcolor="#141414", fontname="Menlo", fontsize=11];')
    lines.append("}")
    (HERE / "charts" / "traceability.dot").write_text("\n".join(lines) + "\n")
    subprocess.run([DOT, "-Tpng", "-Gdpi=130", str(HERE / "charts" / "traceability.dot"), "-o", str(HERE / "charts" / "05_traceability.png")], check=True)
    print("charts written")


if __name__ == "__main__":
    main()
