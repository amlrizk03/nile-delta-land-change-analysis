"""Fixed 2017 ADM1 zones on the existing 30 m LAEA grid."""
import json
from itertools import combinations

import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.features import rasterize
from rasterio.warp import transform_geom
import shapely as sh
from shapely.geometry import shape, Polygon

from analysis import YEARS, STATS, load_layers, percent
from preprocess import ROOT, CRS, grid
from vulnerability import DEST

OUT = ROOT / "outputs/governorates"
SOURCE = ROOT / "data/boundaries/egypt.geojson"


def project(feature):
    geom = shape(transform_geom("EPSG:4326", CRS, feature["geometry"]))
    return geom if geom.is_valid else sh.make_valid(geom)


def polygons(geom):
    if isinstance(geom, Polygon):
        if geom.area:
            yield geom
    else:
        for part in getattr(geom, "geoms", []):
            yield from polygons(part)


def clip():
    study = project(json.loads((ROOT/"nile_delta.geojson").read_text()))
    features = json.loads(SOURCE.read_text(encoding="utf8"))["features"]
    zones = {}
    for feature in features:
        props = feature["properties"]
        key = props["shapeISO"]
        full = project(feature)
        parts = list(polygons(full.intersection(study)))
        if not parts:
            continue
        geom = sh.union_all(parts)
        if key in zones or not geom.is_valid:
            raise ValueError(key)
        zones[key] = (geom, dict(id=key, name=props["shapeName"].removesuffix(" Governorate"),
                                 area_km2=geom.area/1e6, coverage_pct=100*geom.area/full.area))
    zones = dict(sorted(zones.items()))
    shapes = [g for g, _ in zones.values()]
    union = sh.union_all(shapes)
    audit = dict(study_km2=study.area/1e6, gap_km2=study.difference(union).area/1e6,
                 overlap_km2=(sum(g.area for g in shapes)-union.area)/1e6,
                 fragments_under_1_km2={k: [p.area/1e6 for p in polygons(g) if p.area < 1e6]
                                        for k, (g, _) in zones.items()})
    return zones, audit


def allocate(zones, audit):
    affine, inside = grid()
    labels = rasterize([(g, i) for i, (g, _) in enumerate(zones.values(), 1)],
                       inside.shape, transform=affine, dtype="uint8")
    labels[~inside] = 0
    audit["unassigned_pixels"] = int(inside.sum()-np.count_nonzero(labels))
    counts = np.bincount(labels.ravel())
    for i, (_, info) in enumerate(zones.values(), 1):
        info["pixels"] = int(counts[i] if i < len(counts) else 0)
    return labels

COVER = ["agriculture", "built", "water", "vegetation", "bare", "other"]
LEVELS = ["very_low", "low", "moderate", "high", "very_high"]


def counts(labels, codes, size, bins):
    # Limit temporary int64 arrays to a stripe.
    result = np.zeros(size*bins, dtype=np.int64)
    for r in range(0, len(labels), 512):
        sl = slice(r, r+512)
        index = labels[sl].astype("uint16")*bins + codes[sl]
        result += np.bincount(index.ravel(), minlength=result.size)
    return result.reshape(size, bins)


def historical(labels, regions, layers, km):
    cover, changes = [], []
    for year, layer in layers.items():
        areas = counts(labels, layer, len(regions), 7)[:, 1:]*km
        for info, row in zip(regions, areas):
            total = row.sum()
            record = dict(info, year=year, valid_km2=total)
            for key, value in zip(COVER, row):
                record[key+"_km2"] = value
                record[key+"_pct"] = percent(value, total)
            cover.append(record)
    for a, b in combinations(YEARS, 2):
        pairs = layers[a]*7 + layers[b]
        matrices = counts(labels, pairs, len(regions), 49).reshape(-1, 7, 7)*km
        for info, matrix in zip(regions, matrices):
            start, end = matrix.sum(axis=1), matrix.sum(axis=0)
            crop, built = (end-start)[1:3]
            converted = matrix[1, 2]
            changes.append(dict(info, start=a, end=b, years=b-a,
                agriculture_net_km2=crop, agriculture_pct=percent(crop, start[1]),
                agriculture_gain_km2=matrix[2:, 1].sum(), agriculture_loss_km2=matrix[1, 2:].sum(),
                agriculture_to_built_km2=converted, conversion_pct=percent(converted, start[1]),
                conversion_km2_per_year=converted/(b-a), built_net_km2=built,
                built_pct=percent(built, start[2]), built_net_km2_per_year=built/(b-a)))
    return pd.DataFrame(cover), pd.DataFrame(changes)


def pressure_rows(labels, regions, profile, km):
    for year in YEARS[1:]:
        def read(kind):
            with rio.open(DEST/f"{year}_{kind}.tif") as ds:
                if ds.shape != labels.shape or ds.transform != profile["transform"] or ds.crs != CRS:
                    raise ValueError(ds.name)
                return ds.read(1)
        classes, scores = read("class"), read("score")
        ok = classes > 0
        if classes.max() > 5 or not np.array_equal(ok, np.isfinite(scores)):
            raise ValueError(year)
        areas = counts(labels, classes, len(regions), 6)[:, 1:]*km
        ids, values = labels[ok], scores[ok]
        del scores
        for i, (info, row) in enumerate(zip(regions, areas)):
            sample = values[ids == i]
            total, high = row.sum(), row[3:].sum()
            yield dict(info, year=year, eligible_km2=total, pressure_km2=high,
                       pressure_pct=percent(high, total),
                       mean=sample.mean(dtype="float64") if sample.size else None,
                       median=np.median(sample) if sample.size else None,
                       **{k+"_km2": v for k, v in zip(LEVELS, row)})


def run():
    zones, audit = clip()
    labels = allocate(zones, audit)
    regions = [dict(id="GAP", name="Unassigned", area_km2=audit["gap_km2"],
                    pixels=audit["unassigned_pixels"], coverage_pct=None)]
    regions.extend(info for _, info in zones.values())
    layers, profile, km = load_layers()
    cover, changes = historical(labels, regions, layers, km)
    del layers
    pressure = pd.DataFrame(pressure_rows(labels, regions, profile, km))
    OUT.mkdir(exist_ok=True)
    (OUT/"coverage.json").write_text(json.dumps(audit, indent=2))
    for name, frame in zip(["land_cover", "changes", "vulnerability"], [cover, changes, pressure]):
        frame.to_csv(OUT/f"governorate_{name}.csv", index=False, float_format="%.10f")


if __name__ == "__main__":
    run()
