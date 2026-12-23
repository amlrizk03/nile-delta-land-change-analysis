"""Post-classification comparison on the five-year intersection of valid pixels."""
import json

import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.warp import transform

from preprocess import BANDS, CRS, OUT, ROOT, grid
from validate import CODES
from previews import GROUPS

STATS = ROOT / "outputs/statistics"
MAPS = ROOT / "outputs/change_maps"
YEARS = list(BANDS)
PERIODS = list(zip(YEARS, YEARS[1:])) + [(1985, 2022)]
NAMES = ["Agricultural Land", "Built-up Areas", "Water Bodies",
         "Natural Vegetation", "Bare Land", "Other"]


def class_lookup():
    # https://zenodo.org/records/15063683, User Guides p. 2
    agriculture, built, water, wetlands, bare = [set(g[2]) for g in GROUPS[:5]]
    vegetation = {code for code in CODES if 51 <= code <= 153}
    groups = [agriculture, built, water, vegetation, bare, wetlands | {220}]
    assert set.union(*groups) == CODES and sum(map(len, groups)) == len(CODES)
    lookup = np.zeros(256, dtype=np.uint8)
    for index, codes in enumerate(groups, 1):
        lookup[list(codes)] = index
    return lookup


def load_layers():
    affine, inside = grid()
    common = inside.copy()
    lookup = class_lookup()
    layers = {}
    for year in YEARS:
        with rio.open(OUT / f"nile_delta_{year}.tif") as ds:
            if (ds.crs != CRS or ds.shape != inside.shape or ds.transform != affine
                    or ds.res != (30, 30) or ds.count != 1 or ds.nodata != 0
                    or ds.dtypes[0] != "uint8" or int(ds.tags()["year"]) != year):
                raise ValueError(f"Unexpected grid or metadata: {year}")
            data = ds.read(1, masked=True).filled(0)
            data[data == 250] = 0
            codes = set(np.flatnonzero(np.bincount(data.ravel()))) - {0}
            if not codes <= CODES or data[~inside].any():
                raise ValueError(f"Unexpected class or footprint: {year}")
            common &= data != 0
            layers[year] = lookup[data]
            profile = ds.profile.copy()
    if not common.any():
        raise ValueError("No common pixels")
    for layer in layers.values():
        layer[~common] = 0
    km2 = abs(profile["transform"].determinant) / 1_000_000
    print("Common pixels:", common.sum(), "Excluded:", inside.sum()-common.sum(), flush=True)
    return layers, profile, km2


def annual_statistics(layers, km2):
    rows = []
    for year, layer in layers.items():
        counts = np.bincount(layer.ravel(), minlength=7)[1:]
        for name, count in zip(NAMES, counts):
            rows.append([year, name, count, count*km2, count*km2*100, 100*count/counts.sum()])
    table = pd.DataFrame(rows, columns=["year", "category", "pixels", "area_km2",
                                        "area_ha", "percent_common_area"])
    assert np.allclose(table.groupby("year").percent_common_area.sum(), 100)
    table.to_csv(STATS / "land_cover_statistics.csv", index=False, float_format="%.8f")
    print(table.pivot(index="year", columns="category", values="area_km2").to_string())

if __name__ == "__main__":
    STATS.mkdir(parents=True, exist_ok=True)
    layers, profile, km2 = load_layers()
    annual_statistics(layers, km2)
