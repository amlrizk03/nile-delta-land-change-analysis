"""Pack nearest samples into two RGB panels per reference year."""
import json

import numpy as np
from PIL import Image
import rasterio as rio

from vulnerability import DECAY, DEST, FACTORS, YEARS, ROOT, grid, read_year
from pressure import SATURATION, WEIGHTS

ASSETS = ROOT / "docs/assets/pressure"


def preview(year, affine, inside):
    rows, cols = inside.shape
    h, w = rows//6, cols//6
    index = np.ix_(((np.arange(h)+.5)*rows/h).astype(int),
                   ((np.arange(w)+.5)*cols/w).astype(int))

    def sample(path):
        with rio.open(path) as src:
            assert src.shape == inside.shape and src.transform == affine
            return src.read(1)[index]

    classes = sample(DEST/f"{year}_class.tif")
    cover = read_year(year, affine, inside)[index]
    assert not np.any((classes > 0) & (cover != 1))
    # 0 outside, 6 non-crop, 7 missing or insufficient support.
    classes[(classes == 0) & inside[index]] = 7
    classes[cover > 1] = 6
    dist = np.nan_to_num(sample(FACTORS/f"{year}_distance.tif")).round().astype("uint16")
    left = np.stack([classes, dist//256, dist%256], axis=-1)
    right = np.stack([sample(DEST/f"{year}_score.tif")*2,
                      sample(FACTORS/f"{year}_growth.tif")*2000,
                      sample(FACTORS/f"{year}_density.tif")*250], axis=-1)
    assert np.nanmax(right) <= 255
    pixels = np.concatenate([left, np.nan_to_num(right).round()], axis=1).astype("uint8")
    path = ASSETS/f"{year}.png"
    Image.fromarray(pixels).save(path)
    with Image.open(path) as image:
        assert np.array_equal(pixels, np.asarray(image))


def export_pressure():
    ASSETS.mkdir(parents=True, exist_ok=True)
    affine, inside = grid()
    for year in YEARS[1:]:
        preview(year, affine, inside)
    data = dict(summary=json.loads((DEST/"summary.json").read_text()),
                validation=json.loads((DEST/"validation.json").read_text()),
                weights=WEIGHTS, saturation=SATURATION, decay=DECAY)
    (ASSETS/"report.json").write_text(json.dumps(data, separators=(",", ":")))


if __name__ == "__main__":
    export_pressure()
