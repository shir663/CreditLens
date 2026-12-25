import unittest

import numpy as np
import pandas as pd
from scipy.special import expit

from pipeline import FIELDS, OUT, ROOT, applications, check, predict


class Credit(unittest.TestCase):
    def test_missing_is_distinct(self):
        d = applications(1200)
        self.assertTrue(d.loc[d.thin_file == 1, "late_rate"].isna().all())
        self.assertTrue((d.late_rate == 0).any())
        self.assertNotIn("default_12m", check(d))
        self.assertNotIn("application", FIELDS)
        d.loc[0, "debt_ratio"] = 1.5
        with self.assertRaises(ValueError):
            check(d)

    def test_saved_scores(self):
        results = predict(ROOT / "example.csv")
        ref = pd.read_csv(OUT / "holdout.csv").head(20)
        np.testing.assert_allclose(results.pd_12m, ref.pd_12m, atol=1e-5)
        np.testing.assert_allclose(results.pd_12m + results.repayment_proxy, 1.0)
        np.testing.assert_allclose(
            expit(results.filter(regex="^shap_").sum(axis=1)), results.pd_12m, atol=1e-5
        )

    def test_time_gap(self):
        d = applications()
        self.assertLess(d[d.month < 36].month.max() + 12, 48)
        self.assertLess(d[d.month.between(48, 59)].month.max() + 12, 72)
