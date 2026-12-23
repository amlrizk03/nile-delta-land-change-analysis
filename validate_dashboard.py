"""Check the dashboard's map registration and year comparisons against project files."""
import json
import numpy as np
import rasterio as rio
from rasterio.warp import transform
from dashboard.data import atlas, STATS, ROOT, YEARS, CITIES


def check():
    data = json.loads(atlas("audit"))
    features = json.loads((STATS/"grid_5km.geojson").read_text())["features"]
    rings = np.array([f["geometry"]["coordinates"][0][:4] for f in features])
    with rio.open(ROOT/"data/processed/nile_delta_2022.tif") as src:
        x, y = transform("EPSG:4326", src.crs, *rings.reshape(-1, 2).T)
        corners = np.column_stack([x, y]).reshape(-1, 4, 2)
        centres = np.array([[c["x_m"], c["y_m"]] for c in data["cells"]])
        np.testing.assert_allclose(abs(corners-centres[:, None]), 2500, atol=.01, rtol=0)
        np.testing.assert_allclose(corners.mean(axis=1), centres, atol=.01, rtol=0)
        b = src.bounds
        assert (data["left"], data["top"], data["width"], data["height"]) == (
            b.left, b.top, b.right-b.left, b.top-b.bottom)
        lon, lat = transform(src.crs, "EPSG:4326", [p["x"] for p in data["cities"]],
                             [p["y"] for p in data["cities"]])
        np.testing.assert_allclose(np.column_stack([lon,lat]), [p[2:] for p in CITIES],
                                   atol=1e-6, rtol=0)
        pixel_area = abs(src.transform.determinant)/1e6

    # Count original codes independently, applying the intersection to every pair.
    layers = {}
    for year in YEARS:
        with rio.open(ROOT/f"data/processed/nile_delta_{year}.tif") as src:
            layers[year] = src.read(1)
    common = np.ones_like(layers[YEARS[0]], dtype=bool)
    for layer in layers.values():
        common &= (layer != 0) & (layer != 250)
    for a in YEARS:
        farm = common & np.isin(layers[a], [10,11,12,20])
        np.testing.assert_allclose(data["values"][str(a)][:2],
                                   [farm.sum()*pixel_area, (common & (layers[a]==190)).sum()*pixel_area])
        for b in YEARS:
            if a != b:
                area = data["conversions"][f"{a}-{b}"]
                np.testing.assert_allclose(area, np.count_nonzero(farm & (layers[b]==190))*pixel_area)
                assert 0 <= area <= min(data["values"][str(a)][0], data["values"][str(b)][1])
    for row in data["periods"]:
        path = ROOT/"outputs/change_maps"/f"change_{row['start']}_{row['end']}.tif"
        with rio.open(path) as src:
            measured = np.count_nonzero(src.read(1) == 2)*abs(src.transform.determinant)/1e6
            np.testing.assert_allclose(measured, row["agriculture_to_built_km2"])
    print("Grid corners, raster bounds, city coordinates, all ordered pairs and five saved periods verified.")


if __name__ == "__main__":
    check()
