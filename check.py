"""The project's check: the evidence recomputed in plain Python (csv module) from the raw CMS file, then spec.py's checks.

    ./venv/bin/python check.py
"""
import csv
import statistics
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path

import pandas as pd
import yaml

import spec as S

HERE = Path(__file__).parent
R = HERE / "results"


def main():
    rows = [r for r in csv.DictReader(open(HERE / "data/raw/Timely_and_Effective_Care-Hospital.csv", encoding="utf-8-sig"))
            if r["Condition"] == "Emergency Department"]
    by = defaultdict(dict)
    for r in rows:
        by[r["Facility ID"]][r["Measure ID"]] = r
    num = lambda r: float(r["Score"]) if r and r["Score"] not in ("Not Available", "") and r["Score"].replace(".", "", 1).isdigit() else None

    cov = pd.read_csv(R / "coverage.csv").set_index("measure")
    for m in ["OP_18b", "OP_18c", "OP_22", "OP_23"]:
        vals = [num(h.get(m)) for h in by.values() if m in h]
        assert sum(v is not None for v in vals) == cov.loc[m, "with_a_number"], m
        assert sum(h[m]["Score"] == "Not Available" for h in by.values() if m in h) == cov.loc[m, "not_available"], m

    vol = pd.read_csv(R / "by_volume.csv").set_index("volume")["median_minutes_op18b"]
    groups = defaultdict(list)
    for h in by.values():
        if h.get("EDV") and h["EDV"]["Score"] != "Not Available" and num(h.get("OP_18b")) is not None:
            groups[h["EDV"]["Score"]].append(num(h["OP_18b"]))
    for v, xs in groups.items():
        assert statistics.median(xs) == vol[v], (v, statistics.median(xs), vol[v])

    gaps = [num(h["OP_18c"]) - num(h["OP_18b"]) for h in by.values() if num(h.get("OP_18c")) is not None and num(h.get("OP_18b")) is not None]
    pg = pd.read_csv(R / "psych_gap.csv").iloc[0]
    assert len(gaps) == pg["hospitals_with_both"] and statistics.median(gaps) == pg["median_extra_minutes"]

    lat = pd.read_csv(R / "latency.csv").set_index("measure")
    end = max(datetime.strptime(h["OP_18b"]["End Date"], "%m/%d/%Y").date() for h in by.values() if "OP_18b" in h)
    assert (date(2026, 7, 22) - end).days == lat.loc["OP_18b", "days_from_period_end_to_release"]

    S.validate(yaml.safe_load((HERE / "requirements.yaml").read_text()))
    print(f"OK: {len(by):,} hospitals; coverage of 4 measures, medians by volume, the psychiatric gap ({len(gaps):,} hospitals) "
          f"and the release lag recompute in plain Python; every requirement's evidence matches")


if __name__ == "__main__":
    main()
