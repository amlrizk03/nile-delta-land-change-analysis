"""Check the dashboard's map registration and year comparisons against project files."""
import json
import numpy as np
import rasterio as rio
from rasterio.warp import transform
from dashboard.data import atlas, STATS, ROOT, YEARS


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
    for a in YEARS:
        for b in YEARS:
            if a != b:
                area = data["conversions"][f"{a}-{b}"]
                assert 0 <= area <= min(data["values"][str(a)][0], data["values"][str(b)][1])
    for row in data["periods"]:
        path = ROOT/"outputs/change_maps"/f"change_{row['start']}_{row['end']}.tif"
        with rio.open(path) as src:
            measured = np.count_nonzero(src.read(1) == 2)*abs(src.transform.determinant)/1e6
            np.testing.assert_allclose(measured, row["agriculture_to_built_km2"])
    print("Grid corners, raster bounds, conversion limits and five saved periods verified.")


if __name__ == "__main__":
    check()
