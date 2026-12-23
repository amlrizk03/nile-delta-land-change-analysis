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
            # Avoid a full-size int64 copy of the raster for a histogram.
            grouped = lookup[data]
            if np.any((data != 0) & ((grouped == 0) | ~inside)):
                raise ValueError(f"Unexpected class or footprint: {year}")
            common &= data != 0
            layers[year] = grouped
            profile = ds.profile.copy()
    if not common.any():
        raise ValueError("No common pixels")
    missing = inside & ~common
    for layer in layers.values():
        layer[missing] = 0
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

CHANGE_NAMES = ["Stable agriculture", "Agriculture to built-up", "Agriculture to other",
                "New agriculture", "New built-up from non-agricultural land",
                "Stable built-up", "Other changes", "Other stable land"]


def change_code(start, end):
    if start == 1:
        return 1 if end == 1 else 2 if end == 2 else 3
    if end == 1:
        return 4
    if end == 2:
        return 6 if start == 2 else 5
    return 8 if start == end else 7


def percent(delta, initial):
    return 100 * delta / initial if initial else None


def compare(layers, profile, km2):
    MAPS.mkdir(parents=True, exist_ok=True)
    legend = {str(i): name for i, name in enumerate(CHANGE_NAMES, 1)}
    lookup = np.zeros(49, dtype=np.uint8)
    for i in range(1, 7):
        for j in range(1, 7):
            lookup[7*i+j] = change_code(i, j)
    rows = []
    for start, end in PERIODS:
        pairs = layers[start]*7 + layers[end]
        matrix = np.bincount(pairs.ravel(), minlength=49).reshape(7, 7)[1:, 1:]
        changes = lookup[pairs]
        path = MAPS / f"change_{start}_{end}.tif"
        with rio.open(path, "w", **profile) as dst:
            dst.write(changes, 1)
            dst.update_tags(start=start, end=end, legend=json.dumps(legend))
        initial, final = matrix.sum(axis=1), matrix.sum(axis=0)
        ag, built = (final-initial)[:2]
        gain = final[0] - matrix[0, 0]
        loss = initial[0] - matrix[0, 0]
        assert gain-loss == ag and matrix[0, 1] <= loss
        years = end-start
        rows.append(dict(start=start, end=end, years=years,
                         agriculture_net_km2=ag*km2, agriculture_pct=percent(ag, initial[0]),
                         built_net_km2=built*km2, built_pct=percent(built, initial[1]),
                         agriculture_to_built_km2=matrix[0, 1]*km2,
                         agriculture_gain_km2=gain*km2, agriculture_loss_km2=loss*km2,
                         agriculture_net_km2_per_year=ag*km2/years,
                         built_net_km2_per_year=built*km2/years,
                         conversion_km2_per_year=matrix[0, 1]*km2/years))
        if (start, end) == (1985, 2022):
            save_matrix(matrix, km2)
    table = pd.DataFrame(rows)
    table.to_csv(STATS / "change_statistics.csv", index=False, float_format="%.8f")
    print(table.round(5).to_string(index=False))


def save_matrix(matrix, km2):
    counts = pd.DataFrame(matrix, index=NAMES, columns=NAMES)
    shares = counts.div(counts.sum(axis=1).replace(0, np.nan), axis=0)*100
    assert np.allclose(shares.dropna().sum(axis=1), 100)
    for unit, table in [("km2", counts*km2), ("row_percent", shares)]:
        table.to_csv(STATS / f"transition_1985_2022_{unit}.csv",
                     index_label="1985_to_2022", float_format="%.8f")


def intervals(length, resolution):
    """Pixel slices and exact overlap lengths from the raster's NW corner."""
    for offset in range(0, length*resolution, 5000):
        stop = min(offset+5000, length*resolution)
        first, last = offset//resolution, (stop+resolution-1)//resolution
        edges = np.arange(first, last+1)*resolution
        yield offset, slice(first, last), np.diff(edges.clip(offset, stop))


def density(layers, profile):
    t = profile["transform"]
    rows = []
    for dy, r, heights in intervals(profile["height"], int(-t.e)):
        for dx, c, widths in intervals(profile["width"], int(t.a)):
            start, end = layers[1985][r, c], layers[2022][r, c]
            if not start.any():
                continue
            weights = np.outer(heights, widths)
            valid = weights[start != 0].sum()
            initial = weights[start == 1].sum()
            converted = weights[(start == 1) & (end == 2)].sum()
            assert 0 <= converted <= initial <= valid <= 25_000_000
            rows.append(dict(cell_id=f"R{dy//5000+1:02}C{dx//5000+1:02}",
                             x_m=t.c+dx+2500, y_m=t.f-dy-2500,
                             valid_km2=valid/1e6, agriculture_1985_km2=initial/1e6,
                             converted_km2=converted/1e6,
                             conversion_pct=percent(converted, initial)))
    cells = pd.DataFrame(rows).sort_values(["converted_km2", "cell_id"], ascending=[False, True], ignore_index=True)
    cells["rank"] = range(1, len(cells)+1)
    cells["longitude"], cells["latitude"] = transform(CRS, "EPSG:4326", cells.x_m.to_numpy(), cells.y_m.to_numpy())
    cells = cells.round(8)
    # Full squares in WGS84. Areas and rates only include common valid pixels.
    offsets = np.array([[-1,-1], [1,-1], [1,1], [-1,1], [-1,-1]])*2500
    corners = cells[["x_m", "y_m"]].to_numpy()[:, None, :] + offsets
    lon, lat = transform(CRS, "EPSG:4326", *corners.reshape(-1, 2).T)
    rings = np.column_stack([lon, lat]).round(8).reshape(-1, 5, 2)
    features = []
    for props, ring in zip(json.loads(cells.to_json(orient="records")), rings):
        features.append(dict(type="Feature", properties=props,
                             geometry=dict(type="Polygon", coordinates=[ring.tolist()])))
    for name, n in [("grid_5km", len(cells)), ("top10_5km", 10)]:
        cells.head(n).to_csv(STATS / f"{name}.csv", index=False)
        collection = dict(type="FeatureCollection", features=features[:n])
        (STATS / f"{name}.geojson").write_text(json.dumps(collection, separators=(",", ":")))
    print(len(cells), cells.head(1).to_string(index=False))


if __name__ == "__main__":
    STATS.mkdir(parents=True, exist_ok=True)
    layers, profile, km2 = load_layers()
    annual_statistics(layers, km2)
    compare(layers, profile, km2)
    density(layers, profile)
