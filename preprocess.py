"""GLC_FCS30D: https://essd.copernicus.org/articles/16/1353/2024/."""
import json
from pathlib import Path

import numpy as np
import rasterio as rio
from rasterio.features import bounds, geometry_mask
from rasterio.transform import from_origin
from rasterio.warp import transform as convert, reproject, transform_geom, Resampling

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "data/processed"
# Three five-year epochs starting in 1985, then 23 annual bands from 2000.
BANDS = {1985: 1, 1995: 3, 2005: 6, 2015: 16, 2022: 23}
# Local Lambert azimuthal equal area preserves area near the delta with low shape distortion.
CRS = rio.CRS.from_string("+proj=laea +lat_0=31 +lon_0=31 +datum=WGS84 +units=m")
NODATA = 0


def grid():
    feature = json.loads((ROOT / "nile_delta.geojson").read_text())
    geom = transform_geom("EPSG:4326", CRS, feature["geometry"])
    x, y, east, north = bounds(geom)
    left, bottom = np.floor([x / 30, y / 30]).astype(int)
    right, top = np.ceil([east / 30, north / 30]).astype(int)
    affine = from_origin(left * 30, top * 30, 30, 30)
    mask = geometry_mask([geom], (top - bottom, right - left), affine, invert=True)
    return affine, mask


def process(year, band, affine, inside):
    period = "19852000" if year < 2000 else "20002022"
    mosaic = np.zeros(inside.shape, dtype="uint8")
    # Warp directly into one grid. Northern and eastern tiles win narrow overlaps.
    for tile in ("E30N30", "E25N35", "E30N35"):
        path, = (ROOT / "data/raw").glob(f"*_{period}_{tile}_*.tif")
        with rio.open(path) as src:
            if src.count != (3 if year < 2000 else 23) or src.crs.to_epsg() != 4326:
                raise ValueError(path)
            reproject(rio.band(src, band), mosaic, dst_crs=CRS, dst_transform=affine,
                      src_nodata=0, dst_nodata=0, init_dest_nodata=False,
                      resampling=Resampling.nearest, num_threads=2)
    mosaic[~inside | (mosaic == 250)] = NODATA
    # Check small seams using exact inverse coordinates, without GDAL warp approximation.
    rows, cols = np.where(inside & (mosaic == 0))
    if len(rows):
        x, y = affine * (cols + 0.5, rows + 0.5)
        lon, lat = convert(CRS, 4326, x, y)
        covered = np.zeros(len(rows), dtype=bool)
        for tile in ("E30N30", "E25N35", "E30N35"):
            path, = (ROOT / "data/raw").glob(f"*_{period}_{tile}_*.tif")
            with rio.open(path) as src:
                for k, (u, v) in enumerate(zip(lon, lat)):
                    i, j = src.index(u, v)
                    if 0 <= i < src.height and 0 <= j < src.width:
                        covered[k] = True
                        value = src.read(band, window=((i, i+1), (j, j+1)))[0, 0]
                        if value not in (0, 250):
                            mosaic[rows[k], cols[k]] = value
        if not covered.all():
            raise ValueError("Source tiles do not cover the study area")
    print(year, "missing inside:", np.count_nonzero(inside & (mosaic == 0)), flush=True)
    with rio.open(OUT / f"nile_delta_{year}.tif", "w", driver="GTiff", count=1,
                  height=mosaic.shape[0], width=mosaic.shape[1], dtype="uint8",
                  crs=CRS, transform=affine, nodata=NODATA, tiled=True,
                  compress="DEFLATE") as dst:
        dst.write(mosaic, 1)
        dst.update_tags(year=year, source_band=band, source="GLC_FCS30D")


if __name__ == "__main__":
    for tile in ("E30N30", "E25N35", "E30N35"):
        for period in ("19852000", "20002022"):
            if not any((ROOT/"data/raw").glob(f"*_{period}_{tile}_*.tif")):
                raise SystemExit(f"{tile} ({period}) eksik. Önce python download.py çalıştırın.")
    OUT.mkdir(parents=True, exist_ok=True)
    with rio.Env(GDAL_CACHEMAX=512 * 1024**2):
        transform, mask = grid()
        for year, band in BANDS.items():
            process(year, band, transform, mask)
