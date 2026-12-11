import os
from pathlib import Path
import requests
import rasterio

print("script started")

def load_key(path=".secrets"):
    for line in Path(path).read_text().splitlines():
        if line.startswith("DATAFORDELER_KEY="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError(f"DATAFORDELER_KEY not found in {path}")

KEY = load_key()
BASE= "https://api.datafordeler.dk/FileDownloads"

r = requests.get(f"{BASE}/v1.0/GetAvailableRasterFileDownloads",
                 params={"Version": 1, "apiKey": KEY}, timeout=60)
print(r.status_code)
print(r.text[:2000])

BOX = dict(minx=539820, miny=6214920, maxx=544800, maxy=6219900)

for dataset in ("overflade", "terraen"):
    r = requests.get(f"{BASE}/GetRasterMultipleSize",
                     params={**BOX, "register": "dhm", "version": 1,
                             "datasetname": dataset, "apiKey": KEY},
                     timeout=60)
    print(dataset, r.status_code, r.text[:500])

Path("data/raw").mkdir(parents=True, exist_ok=True)

for dataset in ("overflade", "terraen"):
    out = Path(f"data/raw/dhm_{dataset}.zip")
    if out.exists():
        print("already have", out)
        continue
    with requests.get(f"{BASE}/GetRasterMultipleFiles",
                      params={**BOX, "register": "dhm", "version": 1,
                              "datasetname": dataset, "apiKey": KEY},
                      stream=True, timeout=600) as r:
        r.raise_for_status()
        with open(out, "wb") as f:
            for chunk in r.iter_content(chunk_size=1 << 20):
                f.write(chunk)
    print("saved", out, out.stat().st_size // 1_000_000, "MB")

with rasterio.open("data/raw/<tilename>.tif") as src:
    print(src.crs, src.shape, src.res, src.nodata, src.dtypes)