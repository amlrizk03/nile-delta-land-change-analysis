import json
import numpy as np
import rasterio as rio
from preprocess import BANDS, CRS, OUT, ROOT, grid

CODES = {10, 11, 12, 20, 51, 52, 61, 62, 71, 72, 81, 82, 91, 92,
         120, 121, 122, 130, 140, 150, 152, 153, 181, 182, 183, 184,
         185, 186, 187, 190, 200, 201, 202, 210, 220}


def validate():
    affine, inside = grid()
    report = {}
    for year, band in BANDS.items():
        with rio.open(OUT / f"nile_delta_{year}.tif") as ds:
            assert ds.crs == CRS and ds.transform == affine and ds.shape == inside.shape
            assert ds.count == 1 and ds.res == (30, 30) and ds.nodata == 0
            assert ds.compression.name == "deflate" and int(ds.tags()["source_band"]) == band
            data = ds.read(1)
            assert not data[~inside].any()
            counts = np.bincount(data.ravel(), minlength=256)
            codes = np.flatnonzero(counts[1:]) + 1
            assert set(codes) <= CODES and len(codes) > 0
            valid = int(data.size - counts[0])
            missing = int(inside.sum()) - valid
            report[year] = dict(width=ds.width, height=ds.height, crs=ds.crs.to_wkt(),
                                bounds=list(ds.bounds), resolution=ds.res, aligned=True,
                                band=band, valid=valid, nodata_percent=100*float(counts[0])/data.size,
                                missing_inside=missing, coverage_percent=100*valid/int(inside.sum()),
                                classes=codes.tolist())
            print(year, valid, missing, report[year]["nodata_percent"], codes.tolist())
    (ROOT / "quality.json").write_text(json.dumps(report, indent=2))


if __name__ == "__main__":
    validate()
