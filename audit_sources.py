"""Independent source-band spot checks and checks of the reported net changes."""
import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.warp import transform
from analysis import STATS, CRS, OUT, ROOT, BANDS, class_lookup, load_layers


def audit():
    layers, profile, area = load_layers()
    assert CRS.is_projected and CRS.linear_units == "metre" and area == 0.0009
    lookup = class_lookup()
    assert np.flatnonzero(lookup == 1).tolist() == [10, 11, 12, 20]
    assert np.flatnonzero(lookup == 2).tolist() == [190]
    totals = {}
    for year, band in BANDS.items():
        assert band == ((year-1985)//5+1 if year < 2000 else year-1999)
        period = "19852000" if year < 2000 else "20002022"
        with rio.open(OUT / f"nile_delta_{year}.tif") as ds:
            assert int(ds.tags()["source_band"]) == band
            raw = ds.read(1)
        valid = layers[year] > 0
        totals[year] = np.array([np.count_nonzero(valid & np.isin(raw, [10,11,12,20])),
                                 np.count_nonzero(valid & (raw == 190))])*area
        r, c = np.where(valid[::125, ::125])
        r, c = r*125, c*125
        x, y = profile["transform"]*(c+.5, r+.5)
        lon, lat = map(np.array, transform(CRS, 4326, x, y))
        checked = matched = 0
        for path in (ROOT/"data/raw").glob(f"*_{period}_*.tif"):
            with rio.open(path) as src:
                assert src.crs.to_epsg() == 4326 and src.count == (3 if year < 2000 else 23)
                u, v = ~src.transform*(lon, lat)
                # Avoid tile overlaps and ambiguous nearest-neighbour pixel edges.
                ok = ((u > 2) & (v > 2) & (u < src.width-2) & (v < src.height-2)
                      & (abs(u-np.round(u)) > .16) & (abs(v-np.round(v)) > .16))
                values = np.array(list(src.sample(zip(lon[ok], lat[ok]), indexes=band))).ravel()
                checked += len(values)
                matched += np.count_nonzero(values == raw[r[ok], c[ok]])
        print(year, matched, checked, totals[year], flush=True)
        assert matched == checked and checked > 0
    for row in pd.read_csv(STATS/"change_statistics.csv").itertuples():
        delta = totals[row.end]-totals[row.start]
        np.testing.assert_allclose(delta, [row.agriculture_net_km2, row.built_net_km2])
        np.testing.assert_allclose(delta/totals[row.start]*100, [row.agriculture_pct, row.built_pct])


if __name__ == "__main__":
    audit()
