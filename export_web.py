"""Export the current NileDelta dashboard for GitHub Pages: python export_web.py."""
import base64
import io
import json

import numpy as np
import rasterio as rio
from PIL import Image

from governorate_web import export_governorates
from pressure_web import export_pressure
from dashboard.data import ROOT, build_atlas

DOCS = ROOT / "docs"
WEB = ROOT / "dashboard"
MAPS = DOCS / "assets/maps"
TABLES = ("land_cover_statistics", "change_statistics", "grid_5km", "top10_5km",
          "transition_1985_2022_km2", "transition_1985_2022_row_percent")


def save_layer(name, url):
    """Store class IDs as palette indices. The browser reads the red channel."""
    raw = base64.b64decode(url.split(",", 1)[1], validate=True)
    with Image.open(io.BytesIO(raw)) as src:
        ids = np.asarray(src)
        if src.mode != "L" or ids.max() > 15:
            raise ValueError(f"Unexpected layer format: {name}")
        image = Image.frombytes("P", src.size, ids.tobytes())
        image.putpalette([v for v in range(16) for _ in range(3)])
        path = MAPS / f"{name}.png"
        image.save(path, bits=4, optimize=True)
        with Image.open(path) as result:
            if not np.array_equal(np.asarray(result.convert("RGB"))[:, :, 0], ids):
                raise ValueError(f"Class ID mismatch: {name}")
    return path.relative_to(DOCS).as_posix()


def export():
    if not all(any((ROOT / "data/raw").glob(f"*_20002022_{tile}_*.tif"))
               for tile in ("E25N35", "E30N30", "E30N35")):
        raise SystemExit("Kaynak veriler eksik. Önce python download.py çalıştırın.")
    with rio.Env(GDAL_CACHEMAX=128 * 1024**2):
        data = json.loads(build_atlas())
    export_pressure()
    MAPS.mkdir(parents=True, exist_ok=True)
    data["images"] = {year: save_layer(year, url) for year, url in data["images"].items()}
    data["context"] = save_layer("context", data["context"])
    data["csv"] = {name: data["csv"][name] for name in TABLES}

    # The grid CSV already contains the full GeoJSON property table. Only reuse
    # it when it matches every property and needs no quoted-field parsing.
    grid = data["csv"]["grid_5km"]
    if '"' in grid or "\r" in grid:
        raise ValueError("Unexpected grid CSV format")
    header, *rows = grid.strip().split("\n")
    cells = [dict(zip(header.split(","), [row[0], *[float(v) if v else None for v in row[1:]]]))
             for row in (line.split(",") for line in rows)]
    if cells != data.pop("cells"):
        raise ValueError("Grid CSV and GeoJSON differ. Run python analysis.py.")

    payload = json.dumps(data, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).replace("<", "\\u003c")
    render_dashboard(payload)


def render_dashboard(payload):
    export_governorates()
    css = (WEB / "style.css").read_text(encoding="utf-8-sig")
    scripts = "\n".join(p.read_text(encoding="utf-8-sig") for p in sorted(WEB.glob("*.js")))
    html = f"""<!doctype html>
<html lang="tr">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,">
<title>NileDelta · Arazi Değişim Analizi</title>
<style>{css}</style>
</head>
<body>
<aside></aside><main></main>
<noscript>Haritalar ve grafikler için JavaScript’i etkinleştirin.</noscript>
<script>
const D={payload}
const [header, ...rows] = D.csv.grid_5km.trim().split('\\n')
const columns = header.split(',')
D.cells = rows.map(row => Object.fromEntries(row.split(',').map((v,i) =>
  [columns[i], i === 0 ? v : (v === '' ? null : Number(v))])))
{scripts}
show(0)
</script>
</body>
</html>
"""
    (DOCS / "index.html").write_text(html, encoding="utf-8", newline="\n")
    (DOCS / ".nojekyll").touch()
    files = [DOCS / "index.html", DOCS/"assets/governorates.json", *MAPS.glob("*.png"), *(DOCS/"assets/pressure").glob("*")]
    print("Static site (bytes):", sum(p.stat().st_size for p in files))


if __name__ == "__main__":
    import sys
    if "--dashboard-only" in sys.argv:
        html = (DOCS/"index.html").read_text(encoding="utf8")
        payload = html.split("const D=", 1)[1].split("\nconst [header,", 1)[0]
        json.loads(payload)
        render_dashboard(payload)
    else:
        export()
