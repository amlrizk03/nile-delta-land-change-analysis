"""Fixed overlay and area accounting, independent of evaluation observations."""
import json

import numpy as np
import pandas as pd
import rasterio as rio

from analysis import intervals, YEARS
from vulnerability import DEST, FACTORS, grid, read_year, write

WEIGHTS = (.4, .35, .25)
SATURATION = .01
BREAKS = (20, 40, 60, 80)


def score(p, g, d, weights=WEIGHTS):
    if len(weights) != 3 or min(weights) < 0 or not np.isclose(sum(weights), 1, rtol=0, atol=1e-12):
        raise ValueError(weights)
    a, b, c = weights
    return np.clip(100*(a*p + b*g + c*d), 0, 100)


def classify(values):
    return np.where(np.isfinite(values), 1+np.digitize(values, BREAKS), 0).astype("uint8")


def factor(year, name):
    with rio.open(FACTORS/f"{year}_{name}.tif") as src:
        return src.read(1)


def regional(classes, resolution, outcome=None):
    for dy, r, h in intervals(classes.shape[0], resolution):
        for dx, c, w in intervals(classes.shape[1], resolution):
            block = classes[r, c]
            if not block.any():
                continue
            area = np.outer(h, w)/1e6
            row = dict(cell_id=f"R{dy//5000+1:02}C{dx//5000+1:02}")
            for k in range(1, 6):
                row[f"class{k}_km2"] = area[block == k].sum()
            if outcome is not None:
                obs = outcome[r, c]
                row["evaluated_km2"] = area[(block > 0) & (obs != 0)].sum()
                row["converted_km2"] = area[(block > 0) & (obs == 2)].sum()
            yield row


def calculate(year, affine, inside):
    crop = read_year(year, affine, inside) == 1
    p = factor(year, "proximity")
    g = np.minimum(factor(year, "growth") / SATURATION, 1)
    d = factor(year, "density")
    for layer in (p, g, d):
        assert not np.isfinite(layer[~crop]).any()
        assert 0 <= np.nanmin(layer) <= np.nanmax(layer) <= 1
    values = score(p, g, d)
    classes = classify(values)
    ok = classes > 0
    km = abs(affine.a*affine.e)/1e6
    areas = np.bincount(classes.ravel(), minlength=6)[1:]*km
    assert np.isclose(areas.sum(), ok.sum()*km)
    write(DEST/f"{year}_score.tif", values, affine)
    write(DEST/f"{year}_class.tif", classes, affine, 0)
    table = pd.DataFrame(regional(classes, int(affine.a)))
    np.testing.assert_allclose(table.iloc[:, 1:].sum(), areas)
    table.to_csv(DEST/f"{year}_grid.csv", index=False)
    corr = np.corrcoef([p[ok], g[ok], d[ok]])
    return dict(total=crop.sum()*km, eligible=areas.sum(), area=areas.tolist(),
                percent=(100*areas/areas.sum()).tolist(), correlation=corr.tolist(),
                maximum=np.nanmax(values))


if __name__ == "__main__":
    with rio.Env(GDAL_CACHEMAX=128*1024**2):
        transform, mask = grid()
        results = {}
        for ref in YEARS[1:]:
            results[ref] = calculate(ref, transform, mask)
            print(ref, results[ref], flush=True)
        (DEST/"summary.json").write_text(json.dumps(results, allow_nan=False))
