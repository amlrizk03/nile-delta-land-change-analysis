import json
import unittest

import numpy as np
import pandas as pd
from rasterio.enums import MergeAlg
from rasterio.features import rasterize

from governorates import (COVER, LEVELS, OUT, SOURCE, STATS, DEST, ROOT,
                          allocate, clip, grid, project, percent)


def table(name):
    return pd.read_csv(OUT/f"governorate_{name}.csv")


class GovernorateTests(unittest.TestCase):
    def test_geometry_and_pixels(self):
        features = json.loads(SOURCE.read_text(encoding="utf8"))["features"]
        self.assertEqual(len({f["properties"]["shapeISO"] for f in features}), 27)
        zones, audit = clip()
        study = project(json.loads((ROOT/"nile_delta.geojson").read_text()))
        for geom, info in zones.values():
            self.assertTrue(geom.is_valid)
            self.assertLess(geom.difference(study).area, .01)
        self.assertLess(abs(audit["overlap_km2"]), 1e-6)
        self.assertAlmostEqual(sum(v["area_km2"] for _, v in zones.values())+
                               audit["gap_km2"], audit["study_km2"])
        labels = allocate(zones, audit)
        affine, mask = grid()
        hits = rasterize([(g, 1) for g, _ in zones.values()], mask.shape,
                         transform=affine, merge_alg=MergeAlg.add, dtype="uint8")
        self.assertEqual(hits.max(), 1)
        np.testing.assert_array_equal(hits*mask, labels > 0)
        self.assertEqual(audit["unassigned_pixels"], 54558)
        self.assertEqual(mask.sum(), sum(v["pixels"] for _, v in zones.values())+54558)

    def test_statistics(self):
        cover = table("land_cover")
        keys = [k+"_km2" for k in COVER]
        np.testing.assert_allclose(cover[keys].sum(axis=1), cover.valid_km2)
        np.testing.assert_allclose(cover[[k+"_pct" for k in COVER]].sum(axis=1), 100)
        ref = pd.read_csv(STATS/"land_cover_statistics.csv")
        np.testing.assert_allclose(cover.groupby("year")[keys].sum().values.ravel(), ref.area_km2)
        changes = table("changes")
        self.assertEqual(len(changes), 10*cover.id.nunique())
        np.testing.assert_allclose(changes.agriculture_gain_km2-changes.agriculture_loss_km2,
                                   changes.agriculture_net_km2, atol=1e-8)
        initial = changes.merge(cover, left_on=["id","start"], right_on=["id","year"])
        np.testing.assert_allclose(initial.conversion_pct,
                                   100*initial.agriculture_to_built_km2/initial.agriculture_km2)
        self.assertIsNone(percent(1, 0))
        for row in pd.read_csv(STATS/"change_statistics.csv").itertuples():
            sub = changes[(changes.start == row.start) & (changes.end == row.end)]
            for k in sub:
                if k.endswith(("_km2", "_per_year")) and k != "area_km2":
                    self.assertAlmostEqual(sub[k].sum(), getattr(row, k))

    def test_pressure(self):
        data = table("vulnerability")
        ref = json.loads((DEST/"summary.json").read_text())
        for year, sub in data.groupby("year"):
            areas = sub[[k+"_km2" for k in LEVELS]]
            np.testing.assert_allclose(areas.sum(), ref[str(year)]["area"])
            np.testing.assert_allclose(areas.sum(axis=1), sub.eligible_km2)
            np.testing.assert_allclose(sub.pressure_pct, 100*sub.pressure_km2/sub.eligible_km2)
            self.assertTrue(sub["mean"].dropna().between(0, 100).all())
