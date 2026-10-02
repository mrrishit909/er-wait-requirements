"""Step 1: CMS Timely and Effective Care - Hospital (yv7e-xc69, July 2026 release) and the Footnote Crosswalk (y9us-9xdf).

    ./venv/bin/python download.py   -> data/raw/*.csv (not committed)
"""
import json
import urllib.request
from pathlib import Path

RAW = Path(__file__).parent / "data" / "raw"
META = "https://data.cms.gov/provider-data/api/1/metastore/schemas/dataset/items/{}"

if __name__ == "__main__":
    RAW.mkdir(parents=True, exist_ok=True)
    for ident, name in [("yv7e-xc69", "Timely_and_Effective_Care-Hospital.csv"), ("y9us-9xdf", "Footnote_Crosswalk.csv")]:
        meta = json.loads(urllib.request.urlopen(META.format(ident), timeout=60).read())
        (RAW / name).write_bytes(urllib.request.urlopen(meta["distribution"][0]["downloadURL"], timeout=600).read())
        print(name, meta.get("modified"))
