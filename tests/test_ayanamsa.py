# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""Selectable ayanamsa: default stays Lahiri, others sit where they should relative to it."""
import json
import subprocess
import sys
import unittest
from pathlib import Path

from jyotish import api, astro as A

ROOT = Path(__file__).resolve().parent.parent
JD_2017 = A.julian_day(__import__("datetime").datetime(2017, 5, 25, 1, 30, tzinfo=__import__("datetime").timezone.utc))


class AyanamsaTests(unittest.TestCase):
    def tearDown(self):
        A.set_ayanamsa("lahiri")

    def test_default_is_lahiri(self):
        self.assertEqual(A.active_ayanamsa(), "lahiri")
        jd_tt = A.jd_to_tt(JD_2017)
        self.assertAlmostEqual(A.ayanamsa(jd_tt), A.ayanamsa_lahiri(jd_tt), places=9)

    def test_spacing_between_systems(self):
        jd_tt = A.jd_to_tt(JD_2017)
        lah = A.ayanamsa(jd_tt, "lahiri")
        self.assertTrue(0.05 < lah - A.ayanamsa(jd_tt, "krishnamurti") < 0.15)      # KP is ~6' below Lahiri
        self.assertTrue(1.2 < lah - A.ayanamsa(jd_tt, "raman") < 1.6)               # Raman is ~1.4 deg below
        self.assertTrue(0.7 < A.ayanamsa(jd_tt, "fagan_bradley") - lah < 1.0)       # Fagan-Bradley ~0.9 deg above

    def test_aliases_and_errors(self):
        self.assertEqual(A.normalize_ayanamsa("KP"), "krishnamurti")
        self.assertEqual(A.normalize_ayanamsa("Fagan-Bradley"), "fagan_bradley")
        with self.assertRaises(ValueError):
            A.normalize_ayanamsa("nonsense")

    def test_context_manager_restores(self):
        with A.using_ayanamsa("raman"):
            self.assertEqual(A.active_ayanamsa(), "raman")
        self.assertEqual(A.active_ayanamsa(), "lahiri")

    def test_sidereal_longitude_shifts_by_the_difference(self):
        lah = A.sidereal_longitude("Moon", JD_2017)
        A.set_ayanamsa("raman")
        raman = A.sidereal_longitude("Moon", JD_2017)
        d = A.ayanamsa_lahiri(A.jd_to_tt(JD_2017)) - A.ayanamsa(A.jd_to_tt(JD_2017))
        self.assertAlmostEqual(A.norm180(raman - lah), d, places=6)

    def test_kundli_reports_chosen_system(self):
        A.set_ayanamsa("krishnamurti")
        k = api.kundli("2017-05-25", "07:00", lat=22.10, lon=88.30, tz="Asia/Kolkata", now="2026-11-26")
        self.assertEqual(k["input"]["ayanamsa_key"], "krishnamurti")
        self.assertIn("Krishnamurti", k["input"]["ayanamsa"])

    def test_calendar_stays_lahiri(self):
        base = api.festivals(2017, lat=22.10, lon=88.30, tz="Asia/Kolkata")["festivals"]
        A.set_ayanamsa("fagan_bradley")
        again = api.festivals(2017, lat=22.10, lon=88.30, tz="Asia/Kolkata")["festivals"]
        self.assertEqual(base, again)
        self.assertEqual(A.active_ayanamsa(), "fagan_bradley")

    def test_cli_flag(self):
        out = subprocess.run([sys.executable, "-m", "jyotish", "kundli", "--date", "2017-05-25", "--time", "07:00",
                              "--lat", "22.10", "--lon", "88.30", "--tz", "Asia/Kolkata", "--ayanamsa", "raman",
                              "--years", "0", "--json"], cwd=ROOT, capture_output=True, text=True, check=True)
        self.assertEqual(json.loads(out.stdout)["input"]["ayanamsa_key"], "raman")


if __name__ == "__main__":
    unittest.main()
