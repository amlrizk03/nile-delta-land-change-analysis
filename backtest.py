"""Retrospective validation. Never use outcome validity in map statistics."""
import json

import numpy as np
import pandas as pd
import rasterio as rio
from scipy.stats import spearmanr

from pressure import BREAKS, SATURATION, WEIGHTS, classify, factor, regional, score
from vulnerability import DEST, YEARS, grid, proximity, read_year

MODELS = {"initial": WEIGHTS, "distance": (1, 0, 0), "equal": (1/3,)*3}
DEVELOPMENT = {"near": (.6, .2, .2), "growth": (.25, .5, .25),
               "500m": WEIGHTS, "2000m": WEIGHTS, "swap": WEIGHTS}


def ratio(a, b):
    return float(a/b) if b else None


def metrics(values, converted):
    n, positives = len(values), int(converted.sum())
    negatives = n-positives
    result = dict(prevalence=ratio(positives, n), ap=None, roc=None)
    categories = classify(values)
    result["rates"] = [ratio(converted[categories == k].sum(), (categories == k).sum())
                       for k in range(1, 6)]
    for cut in BREAKS[2:]:
        selected = values >= cut
        hits = converted[selected].sum()
        result[str(cut)] = [ratio(hits, selected.sum()), ratio(hits, positives)]
    for k in (10, 20):
        result[f"top{k}"] = result[f"lift{k}"] = None
    if not positives:
        return result
    order = np.argsort(values)[::-1]
    ranked = values[order]
    ends = np.r_[np.flatnonzero(ranked[1:] != ranked[:-1])+1, n]
    tp = np.cumsum(converted[order])[ends-1]
    hits = np.diff(tp, prepend=0)
    result["ap"] = float(np.dot(hits, tp/ends)/positives)
    if negatives:
        result["roc"] = float(np.dot(np.diff(ends-tp, prepend=0), tp-.5*hits)
                              /positives/negatives)
    for k in (10, 20):
        capture = np.interp(n*k/100, np.r_[0, ends], np.r_[0, tp])/positives
        result[f"top{k}"] = capture
        result[f"lift{k}"] = capture*100/k
    return result


def top_share(values):
    # Fractional membership for the boundary tie.
    target = len(values)*.2
    cut = np.partition(values, -int(np.ceil(target)))[-int(np.ceil(target))]
    above = values > cut
    tied = values == cut
    return np.where(tied, (target-above.sum())/tied.sum(), above)


def rank_stability(year, stride=211):
    """Systematic sample of eligible pixels for a descriptive rank comparison."""
    with rio.open(DEST/f"{year}_class.tif") as src:
        indices = np.flatnonzero(src.read(1))[::stride]

    def sample(name):
        return factor(year, name).ravel()[indices]

    p = sample("proximity")
    g = np.minimum(sample("growth")/SATURATION, 1)
    d = sample("density")
    base = score(p, g, d)
    distances = sample("distance")
    alternatives = {name: score(p, g, d, weights)
                    for name, weights in (MODELS | DEVELOPMENT).items()}
    for scale in (500, 2000):
        alternatives[f"{scale}m"] = score(proximity(distances, scale), g, d)
    alternatives["swap"] = score(p, np.minimum(sample("growth500")/SATURATION, 1),
                                 sample("density1000"))
    return dict(n=len(indices), stride=stride,
                rho={name: float(spearmanr(base, values).statistic)
                     for name, values in alternatives.items()})


def experiment(year, end):
    affine, inside = grid()
    km = affine.a**2/1e6
    with rio.open(DEST/f"{year}_class.tif") as src:
        classes = src.read(1)
    ok = classes > 0
    outcome = read_year(end, affine, inside)
    pd.DataFrame(regional(classes, int(affine.a), outcome)).to_csv(
        DEST/f"{year}_evaluation_grid.csv", index=False)
    observed = outcome[ok] != 0
    converted = outcome[ok][observed] == 2
    result = dict(eligible=ok.sum()*km, evaluated=observed.sum()*km, models={})
    p = factor(year, "proximity")[ok]
    g = np.minimum(factor(year, "growth")[ok]/SATURATION, 1)
    d = factor(year, "density")[ok]
    scenarios = MODELS if end == YEARS[-1] else MODELS | DEVELOPMENT
    for name, weights in scenarios.items():
        if name in ("500m", "2000m"):
            values = score(proximity(factor(year, "distance")[ok], int(name[:-1])), g, d)
        elif name == "swap":
            values = score(p, np.minimum(factor(year, "growth500")[ok]/SATURATION, 1),
                           factor(year, "density1000")[ok])
        else:
            values = score(p, g, d, weights)
        assert np.isfinite(values).all()
        if name == "initial":
            with rio.open(DEST/f"{year}_score.tif") as src:
                assert np.array_equal(src.read(1)[ok], values)
            reference = top_share(values)
        high = values >= BREAKS[2]
        m = metrics(values[observed], converted)
        m.update(high=high.sum()*km, share=high.mean(),
                 overlap=np.minimum(reference, top_share(values)).sum()/reference.sum())
        result["models"][name] = m
        print(year, name, m["ap"], m["overlap"], flush=True)
    if end != YEARS[-1]:
        result["ranking"] = rank_stability(year)
    return result


if __name__ == "__main__":
    with rio.Env(GDAL_CACHEMAX=128*1024**2):
        runs = {y: experiment(y, z) for y, z in zip(YEARS[1:], YEARS[2:])}
        (DEST/"validation.json").write_text(json.dumps(runs, allow_nan=False))
