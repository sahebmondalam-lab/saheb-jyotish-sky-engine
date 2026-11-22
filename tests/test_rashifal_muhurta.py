# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
import json
import unittest
from datetime import date

from jyotish import api, bhava, muhurta, rashifal, yogini
from jyotish import mcp_server as M
from jyotish.dasha import NAK_LEN
from jyotish.location import resolve_location


class YoginiTests(unittest.TestCase):
    def test_start_table(self):
        # Ardra (6th, index 5 -> number 6) starts Mangala; Ashwini (1) starts Pingala? (1+2)%8=3 -> Bhramari... check known anchors
        self.assertEqual(yogini.start_index(5 * NAK_LEN + 1), 0)      # Ardra -> Mangala
        self.assertEqual(yogini.start_index(0.5), 3)                  # Ashwini -> Bhramari
        self.assertEqual(yogini.start_index(2 * NAK_LEN + 1), 5)      # Krittika -> Ulka
        self.assertEqual(yogini.start_index(26 * NAK_LEN + 1), 5)     # Revati (27) -> (29)%8=5 Ulka

    def test_cycle_and_antardasha(self):
        ps = yogini.yogini_dasha(100.0, 2450000.0)
        years = [(p["end"] - p["start"]) / 365.25 for p in ps]
        self.assertAlmostEqual(sum(years[:8]), 36.0, 6)
        for p in ps:
            self.assertAlmostEqual(p["antar"][-1]["end"], p["end"], 6)
            self.assertEqual(p["antar"][0]["index"], p["index"])
        self.assertTrue(ps[0]["start"] <= 2450000.0 < ps[0]["end"])


class MuhurtaTests(unittest.TestCase):
    def test_choghadiya_hora(self):
        loc = resolve_location("kolkata")
        ch = muhurta.choghadiya(date(2026, 11, 21), loc)      # a Saturday
        self.assertEqual([s["name"]["en"] for s in ch["day"]], "Kaal Shubh Rog Udveg Char Labh Amrit Kaal".split())
        self.assertEqual(len(ch["day"]), 8)
        self.assertEqual(len(ch["night"]), 8)
        for a, b in zip(ch["day"], ch["day"][1:]):
            self.assertAlmostEqual(a["end_jd"], b["start_jd"], 9)
        self.assertAlmostEqual(ch["day"][-1]["end_jd"], ch["night"][0]["start_jd"], 9)
        ho = muhurta.hora(date(2026, 11, 21), loc)["horas"]
        self.assertEqual(len(ho), 24)
        self.assertEqual(ho[0]["planet"], "Saturn")
        self.assertEqual(ho[1]["planet"], "Jupiter")

    def test_panchak_gandmool(self):
        self.assertTrue(muhurta.is_panchak(300.0))
        self.assertFalse(muhurta.is_panchak(299.9))
        self.assertTrue(muhurta.is_gandmool(0) and muhurta.is_gandmool(26))
        self.assertFalse(muhurta.is_gandmool(1))


class RashifalTests(unittest.TestCase):
    def test_sign_parser(self):
        self.assertEqual(rashifal.sign_index("Mesha"), 0)
        self.assertEqual(rashifal.sign_index("pisces"), 11)
        self.assertEqual(rashifal.sign_index("7"), 6)
        self.assertEqual(rashifal.sign_index(12), 11)
        with self.assertRaises(ValueError):
            rashifal.sign_index("xyz")

    def test_tara(self):
        self.assertEqual(rashifal.tara_bala(5, 5)["tara"]["en"], "Janma")
        self.assertEqual(rashifal.tara_bala(5, 7)["tara"]["en"], "Vipat")
        self.assertTrue(rashifal.tara_bala(5, 6)["favourable"])

    def test_api_ranges(self):
        r = api.rashifal(period="week", date="2026-11-21")
        self.assertEqual(len(r["signs"]), 12)
        for s in r["signs"]:
            self.assertEqual(len(s["days"]), 7)
            for d in s["days"]:
                self.assertIn(d["stars"], (1, 2, 3, 4, 5))
                self.assertEqual(d["chandrashtama"], d["moon_house"] == 8)
        self.assertEqual(len(api.rashifal(period="month", sign="Mesha", date="2026-11-21")["signs"][0]["days"]), 30)

    def test_birth_chart_gives_tara(self):
        r = api.rashifal(birth_date="2017-05-25", birth_time="07:00", birth_lat=22.10, birth_lon=88.30, date="2026-11-21")
        self.assertEqual(r["person"]["moon_sign"]["index"], 0)
        self.assertIn("tara_bala", r["signs"][0]["days"][0])

    def test_bad_period(self):
        with self.assertRaises(ValueError):
            api.rashifal(period="year")


class WiringTests(unittest.TestCase):
    def test_kundli_has_new_blocks(self):
        k = api.kundli("2017-05-25", "07:00", lat=22.10, lon=88.30, now="2026-11-21T07:00")
        self.assertEqual(k["yogini_dasha"]["balance_at_birth"]["yogini"]["en"], "Ulka")
        self.assertEqual(len(k["arudha_padas"]["padas"]), 12)
        self.assertEqual(len(k["bhava_chalit"]["houses"]), 12)
        self.assertIn("gandmool_at_birth", k)

    def test_reports_all_languages(self):
        for kind, kw in (("rashifal", dict(sign="Mesha")), ("muhurta", dict(date="2026-11-21", place="kolkata"))):
            for lang in ("en", "bn", "hi", "both"):
                self.assertTrue(len(api.report(kind, lang, **kw)) > 200)

    def test_mcp_tools(self):
        out = json.loads(M.call_tool("jyotish_rashifal", {"sign": "Karka", "period": "day"}))
        self.assertEqual(out["signs"][0]["sign"]["index"], 3)
        out = json.loads(M.call_tool("jyotish_muhurta", {"date": "2026-11-21", "place": "kolkata"}))
        self.assertEqual(len(out["hora"]), 24)

    def test_bhava_sripati(self):
        hs = bhava.sripati_houses(100.0, 10.0)
        self.assertEqual(len(hs), 12)
        for a, b in zip(hs, hs[1:] + hs[:1]):
            self.assertAlmostEqual(a["end"], b["start"], 6)


if __name__ == "__main__":
    unittest.main()
