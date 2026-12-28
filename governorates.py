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
