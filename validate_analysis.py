"""Integration checks against the real processed rasters and saved outputs."""
import json
import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.warp import transform
from analysis import CRS, MAPS, NAMES, PERIODS, STATS, load_layers


def close(actual, expected):
    np.testing.assert_allclose(actual, expected, atol=1e-7, rtol=0)


def validate_results():
    layers, profile, size = load_layers()
    annual = pd.read_csv(STATS / "land_cover_statistics.csv")
    areas = annual.pivot(index="year", columns="category", values="area_km2")[NAMES]
    close(annual.pixels*size, annual.area_km2)
    close(annual.area_km2*100, annual.area_ha)
    close(annual.groupby("year").percent_common_area.sum(), 100)
    for year, layer in layers.items():
        close(areas.loc[year], np.bincount(layer.ravel(), minlength=7)[1:]*size)

    periods = pd.read_csv(STATS / "change_statistics.csv")
    assert list(zip(periods.start, periods.end)) == PERIODS
    for row in periods.itertuples():
        start, end = layers[row.start], layers[row.end]
        with rio.open(MAPS / f"change_{row.start}_{row.end}.tif") as ds:
            assert ds.crs == CRS and ds.transform == profile["transform"] and ds.nodata == 0
            codes = ds.read(1)
        assert np.array_equal(codes == 0, start == 0)
        assert codes.max() <= 8
        # Independent conditions verify all eight classes in slices.
        for r in range(0, len(start), 512):
            a, b, c = (v[r:r+512] for v in (start, end, codes))
            masks = [(a == 1) & (b == 1), (a == 1) & (b == 2), (a == 1) & (b > 2),
                     (a > 1) & (b == 1), (a > 2) & (b == 2), (a == 2) & (b == 2),
                     (a >= 2) & (b > 2) & (a != b), (a > 2) & (a == b)]
            for i, mask in enumerate(masks, 1):
                assert np.array_equal(c == i, mask)
        counts = np.bincount(codes.ravel(), minlength=9)*size
        close(counts[2], row.agriculture_to_built_km2)
        close(counts[2]+counts[3], row.agriculture_loss_km2)
        close(counts[4], row.agriculture_gain_km2)
        close(row.agriculture_gain_km2-row.agriculture_loss_km2, row.agriculture_net_km2)
        delta = areas.loc[row.end] - areas.loc[row.start]
        close(delta.iloc[:2], [row.agriculture_net_km2, row.built_net_km2])
        close(delta.iloc[:2]/(row.end-row.start),
              [row.agriculture_net_km2_per_year, row.built_net_km2_per_year])

    matrix = pd.read_csv(STATS / "transition_1985_2022_km2.csv", index_col=0)
    shares = pd.read_csv(STATS / "transition_1985_2022_row_percent.csv", index_col=0)
    close(matrix.sum(axis=1), areas.loc[1985])
    close(matrix.sum(), areas.loc[2022])
    close(shares.sum(axis=1), 100)
    close(shares, matrix.div(matrix.sum(axis=1), axis=0)*100)

    cells = pd.read_csv(STATS / "grid_5km.csv")
    close(cells.valid_km2.sum(), areas.loc[1985].sum())
    close(cells.agriculture_1985_km2.sum(), areas.loc[1985].iloc[0])
    close(cells.converted_km2.sum(), matrix.iloc[0, 1])
    assert cells.converted_km2.is_monotonic_decreasing and cells.cell_id.is_unique
    pd.testing.assert_frame_equal(cells.head(10), pd.read_csv(STATS / "top10_5km.csv"))
    for name, table in [("grid_5km", cells), ("top10_5km", cells.head(10))]:
        features = json.loads((STATS / f"{name}.geojson").read_text())["features"]
        pd.testing.assert_frame_equal(pd.DataFrame([f["properties"] for f in features]), table)
        x, y = transform("EPSG:4326", CRS, table.longitude.to_numpy(), table.latitude.to_numpy())
        assert max(abs(x-table.x_m)) < 0.01 and max(abs(y-table.y_m)) < 0.01
    print("All analysis checks passed.")


if __name__ == "__main__":
    validate_results()
