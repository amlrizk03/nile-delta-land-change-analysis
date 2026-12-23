"""Run with python -m unittest -v after preparing the real project rasters."""
import unittest

import numpy as np
import pandas as pd
import rasterio as rio

from analysis import (NAMES, OUT, STATS, YEARS, class_lookup, load_layers,
                      percent, MAPS)
from preprocess import grid


class LandTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.layers, cls.profile, cls.area = load_layers()
        cls.annual = pd.read_csv(STATS/"land_cover_statistics.csv")
        cls.changes = pd.read_csv(STATS/"change_statistics.csv")
        cls.counts = {}
        for y, layer in cls.layers.items():
            cls.counts[y] = np.array([np.count_nonzero(layer == i) for i in range(1, 7)])

    def test_alignment_and_bands(self):
        affine, mask = grid()
        for y in YEARS:
            with rio.open(OUT/f"nile_delta_{y}.tif") as ds:
                self.assertEqual(ds.shape, mask.shape)
                self.assertEqual(ds.transform, affine)
                self.assertEqual(ds.res, (30, 30))
                crs = ds.crs.to_dict()
                self.assertEqual(crs["proj"], "laea")
                self.assertEqual((crs["lat_0"], crs["lon_0"], ds.crs.linear_units), (31, 31, "metre"))
                expected = (y - 1985)//5 + 1 if y < 2000 else y - 1999
                self.assertEqual(int(ds.tags()["source_band"]), expected)

    def test_common_mask(self):
        _, common = grid()
        for y in YEARS:
            with rio.open(OUT/f"nile_delta_{y}.tif") as ds:
                data = ds.read(1)
                common &= (data != ds.nodata) & (data != 250) & (ds.read_masks(1) > 0)
        for layer in self.layers.values():
            np.testing.assert_array_equal(layer > 0, common)

    def test_class_mapping(self):
        expected = [[10, 11, 12, 20], [190], [210],
                    [51, 52, 61, 62, 71, 72, 81, 82, 91, 92, 120, 121, 122, 130, 140, 150, 152, 153],
                    [200, 201, 202], [181, 182, 183, 184, 185, 186, 187, 220]]
        lookup = class_lookup()
        for i, codes in enumerate(expected, 1):
            self.assertEqual(np.flatnonzero(lookup == i).tolist(), codes)
        self.assertEqual((lookup[0], lookup[250]), (0, 0))

    def test_area(self):
        self.assertAlmostEqual(self.area, 30**2/1e6)
        for y, n in self.counts.items():
            rows = self.annual[self.annual.year == y].set_index("category").loc[NAMES]
            np.testing.assert_array_equal(n, rows.pixels)
            np.testing.assert_allclose(n*self.area, rows.area_km2)
            np.testing.assert_allclose(n*self.area*100, rows.area_ha)
            np.testing.assert_allclose(n*100/n.sum(), rows.percent_common_area)

    def test_percent_change(self):
        self.assertIsNone(percent(0, 0))
        for r in self.changes.itertuples():
            for i, value in enumerate([r.agriculture_pct, r.built_pct]):
                a, b = self.counts[r.start][i], self.counts[r.end][i]
                self.assertAlmostEqual(percent(b-a, a), value)
                self.assertAlmostEqual(100*(b/a-1), value)

    def test_transition_matrix(self):
        counts = np.zeros((6, 6), dtype=np.int64)
        for a, b in zip(self.layers[1985], self.layers[2022]):
            np.add.at(counts, (a[a>0]-1, b[a>0]-1), 1)
        for unit, expected in [("km2", counts*self.area),
                               ("row_percent", counts*100/counts.sum(axis=1, keepdims=True))]:
            data = pd.read_csv(STATS/f"transition_1985_2022_{unit}.csv", index_col=0)
            np.testing.assert_allclose(data.loc[NAMES,NAMES], expected, atol=1e-8)

    def test_gain_loss(self):
        for r in self.changes.itertuples():
            a, b = self.layers[r.start], self.layers[r.end]
            gained = np.count_nonzero((a > 1) & (b == 1))*self.area
            lost = np.count_nonzero((a == 1) & (b > 1))*self.area
            converted = np.count_nonzero((a == 1) & (b == 2))*self.area
            self.assertAlmostEqual(gained, r.agriculture_gain_km2)
            self.assertAlmostEqual(lost, r.agriculture_loss_km2)
            self.assertAlmostEqual(gained-lost, r.agriculture_net_km2)
            self.assertAlmostEqual(converted, r.agriculture_to_built_km2)
            self.assertAlmostEqual(converted/(r.end-r.start), r.conversion_km2_per_year)

    def test_density(self):
        cells = pd.read_csv(STATS/"grid_5km.csv")
        self.assertTrue(cells.valid_km2.between(0,25).all())
        self.assertAlmostEqual(cells.valid_km2.sum(), self.counts[1985].sum()*self.area)
        t = self.profile["transform"]
        with rio.open(MAPS/"change_1985_2022.tif") as ds:
            codes = ds.read(1)
        for p in cells.itertuples():
            # Independent overlap calculation in projected metres, including split pixels.
            x, y = p.x_m-t.c, t.f-p.y_m
            def overlap(center, length):
                start = max(0, int((center-2500)//30))
                end = min(length, int(np.ceil((center+2500)/30)))
                offsets = abs((np.arange(start, end)+.5)*30-center)
                return slice(start,end), np.clip(2515-offsets, 0, 30)
            rows, h = overlap(y, codes.shape[0])
            cols, w = overlap(x, codes.shape[1])
            weights = np.outer(h,w)/1e6
            sub = codes[rows,cols]
            self.assertAlmostEqual(weights[sub>0].sum(), p.valid_km2)
            self.assertAlmostEqual(weights[sub==2].sum(), p.converted_km2)
            initial = weights[(sub>=1)&(sub<=3)].sum()
            self.assertAlmostEqual(initial, p.agriculture_1985_km2)
            if initial:
                self.assertAlmostEqual(100*p.converted_km2/initial, p.conversion_pct)
            else:
                self.assertTrue(pd.isna(p.conversion_pct))

