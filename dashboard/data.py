"""Serve the local Nile Delta atlas. Source rasters never leave the machine."""
import base64
import io
import json

import numpy as np
import pandas as pd
from PIL import Image
import rasterio as rio
from rasterio.warp import reproject, Resampling, transform
import streamlit as st

from analysis import NAMES, ROOT, STATS, YEARS, load_layers


# GeoNames EG.zip, populated places (CC BY 4.0): ID, Turkish label, longitude, latitude.
# https://download.geonames.org/export/dump/EG.zip
CITIES = [
    (360630, "Kahire", 31.24967, 30.06263),
    (361058, "İskenderiye", 29.91582, 31.20176),
    (360761, "Mansura", 31.38069, 31.03637),
    (347497, "Tanta", 31.00192, 30.78847),
    (358048, "Dimyat", 31.81332, 31.41648),
    (359493, "Zagazig", 31.50200, 30.58768),
]


def city_points(crs):
    ids, labels, lon, lat = zip(*CITIES)
    x, y = transform("EPSG:4326", crs, lon, lat)
    return [dict(id=i, name=name, x=u, y=v) for i, name, u, v in zip(ids, labels, x, y)]


def png(array):
    buffer = io.BytesIO()
    Image.fromarray(array).save(buffer, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode()


def backdrop(profile):
    # Muted 2022 context beyond the study area, on the same projected axes.
    t = profile["transform"]
    width, height = profile["width"], profile["height"]
    dst = np.zeros((900, 1800), dtype="uint8")
    affine = rio.transform.from_bounds(t.c-width*t.a/2, t.f+height*t.e*1.25,
                                       t.c+width*t.a*1.5, t.f-height*t.e/4, 1800, 900)
    for file in sorted((ROOT/"data/raw").glob("*20002022*.tif")):
        with rio.open(file) as src:
            reproject(rio.band(src, 23), dst, dst_transform=affine, dst_crs=profile["crs"],
                      src_nodata=0, init_dest_nodata=False, resampling=Resampling.nearest)
    return png(np.select([dst == 210, dst == 190, dst == 20], [1,2,3], 0).astype("uint8"))


def conversion_count(start, end):
    """Bound temporary Boolean arrays to a few MB, not the entire raster."""
    count = 0
    for row in range(0, len(start), 128):
        section = slice(row, row+128)
        count += np.count_nonzero((start[section] == 1) & (end[section] == 2))
    return count


@st.cache_data(show_spinner=False, max_entries=1)
def atlas(version):
    with rio.Env(GDAL_CACHEMAX=128 * 1024**2):
        return build_atlas()


def build_atlas():
    tables = {p.stem: p.read_text(encoding="utf-8-sig") for p in STATS.glob("*.csv")}
    annual = pd.read_csv(io.StringIO(tables["land_cover_statistics"]))
    periods = pd.read_csv(io.StringIO(tables["change_statistics"]))
    values = {y: annual[annual.year == y].set_index("category").loc[NAMES, "area_km2"].tolist()
              for y in YEARS}
    layers, profile, area = load_layers()
    width, height = profile["width"], profile["height"]
    t = profile["transform"]
    images = {}
    for year, layer in layers.items():
        img = Image.fromarray(layer).resize((width//4, height//4), Image.Resampling.NEAREST)
        images[year] = png(np.asarray(img))

    conversions = {f"{r.start}-{r.end}": r.agriculture_to_built_km2 for r in periods.itertuples()}
    for a in YEARS:
        for b in YEARS:
            key = f"{a}-{b}"
            if a != b and key not in conversions:
                conversions[key] = conversion_count(layers[a], layers[b])*area
    del layers

    cells = json.loads((STATS/"grid_5km.geojson").read_text())["features"]
    # Original equal-area squares, reconstructed from their projected centres.
    matrix = {}
    for unit in ["km2", "row_percent"]:
        df = pd.read_csv(io.StringIO(tables[f"transition_1985_2022_{unit}"]), index_col=0)
        matrix[unit] = df.loc[NAMES, NAMES].values.tolist()
    return json.dumps(dict(years=YEARS, values=values, periods=periods.to_dict("records"),
                           conversions=conversions, images=images, matrix=matrix, csv=tables,
                           cells=[f["properties"] for f in cells], context=backdrop(profile),
                           cities=city_points(profile['crs']), left=t.c, top=t.f, width=width*t.a, height=-height*t.e),
                      allow_nan=False).replace("<", "\\u003c")
