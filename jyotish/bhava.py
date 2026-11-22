# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""Bhava Chalit (Sripati house system, houses centred on the cusps) and Jaimini Arudha padas."""
from __future__ import annotations

from typing import Dict, List

from . import astro as A
from . import data as D


def sripati_houses(asc: float, mc: float) -> List[Dict]:
    """12 houses from the ascendant and the midheaven (both sidereal). Bhava madhya = the centre; the boundaries are the midpoints between
    neighbouring madhyas (Sripati). Returns [{house, madhya, start, end}] with longitudes in 0..360."""
    ic = (mc + 180.0) % 360.0
    desc = (asc + 180.0) % 360.0
    mid = [0.0] * 12
    mid[0], mid[3], mid[6], mid[9] = asc, ic, desc, mc
    for a_i, b_i in ((0, 3), (3, 6), (6, 9), (9, 0)):
        a, b = mid[a_i], mid[b_i]
        arc = (b - a) % 360.0
        mid[a_i + 1] = (a + arc / 3.0) % 360.0
        mid[a_i + 2] = (a + 2.0 * arc / 3.0) % 360.0
    houses = []
    for i in range(12):
        prev_m, next_m = mid[(i - 1) % 12], mid[(i + 1) % 12]
        start = (mid[i] - ((mid[i] - prev_m) % 360.0) / 2.0) % 360.0
        end = (mid[i] + ((next_m - mid[i]) % 360.0) / 2.0) % 360.0
        houses.append({"house": i + 1, "madhya": mid[i], "start": start, "end": end})
    return houses


def house_of(lon: float, houses: List[Dict]) -> int:
    for h in houses:
        if (lon - h["start"]) % 360.0 < (h["end"] - h["start"]) % 360.0:
            return h["house"]
    return 1


def chalit(chart: Dict, loc) -> Dict:
    asc = chart["lagna"]["sidereal"]
    ay = A.ayanamsa_lahiri(A.jd_to_tt(chart["meta"]["jd_ut"]))
    mc = A.norm360(A.midheaven_tropical(chart["meta"]["jd_ut"], loc.lon) - ay)
    hs = sripati_houses(asc, mc)
    rows = []
    for g in ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu"):
        pl = chart["planets"][g]
        ch = house_of(pl["sidereal"], hs)
        rows.append({"planet": g, "rashi_house": pl["house"], "chalit_house": ch, "shifted": ch != pl["house"]})
    return {"houses": hs, "planets": rows, "midheaven": mc}


# ----------------------------------------------------------------------------------------------------------------- arudha
ARUDHA_NAMES = [
    ("AL", "Arudha Lagna (Pada Lagna): your public image", "আরূঢ় লগ্ন (পদ লগ্ন): জনসমক্ষে আপনার ভাবমূর্তি", "आरूढ़ लग्न (पद लग्न): समाज में आपकी छवि"),
    ("A2", "Dhana pada: how your wealth appears", "ধন পদ: সম্পদ কেমন দেখায়", "धन पद: धन कैसा दिखता है"),
    ("A3", "Vikrama pada: how your courage and efforts appear", "বিক্রম পদ: সাহস ও উদ্যোগ কেমন দেখায়", "विक्रम पद: साहस व प्रयास की छवि"),
    ("A4", "Matri pada: image of home, mother and comforts", "মাতৃ পদ: ঘর, মা ও সুখের ভাবমূর্তি", "मातृ पद: घर, माता व सुख की छवि"),
    ("A5", "Mantra pada: image of intelligence and children", "মন্ত্র পদ: বুদ্ধি ও সন্তানের ভাবমূর্তি", "मंत्र पद: बुद्धि व संतान की छवि"),
    ("A6", "Roga/Shatru pada: how enemies and troubles appear", "রোগ/শত্রু পদ: শত্রু ও সমস্যা কেমন দেখায়", "रोग/शत्रु पद: शत्रु व बाधाओं की छवि"),
    ("A7", "Dara pada: image of partner and partnerships", "দার পদ: সঙ্গী ও অংশীদারির ভাবমূর্তি", "दार पद: साथी व साझेदारी की छवि"),
    ("A8", "Mrityu pada: image of sudden changes", "মৃত্যু পদ: আকস্মিক পরিবর্তনের ভাবমূর্তি", "मृत्यु पद: अचानक बदलाव की छवि"),
    ("A9", "Bhagya pada: image of fortune and father", "ভাগ্য পদ: ভাগ্য ও পিতার ভাবমূর্তি", "भाग्य पद: भाग्य व पिता की छवि"),
    ("A10", "Karma pada: image of your profession", "কর্ম পদ: পেশার ভাবমূর্তি", "कर्म पद: व्यवसाय की छवि"),
    ("A11", "Labha pada: image of gains and friends", "লাভ পদ: লাভ ও বন্ধুদের ভাবমূর্তি", "लाभ पद: लाभ व मित्रों की छवि"),
    ("UL", "Upapada (A12): the spouse's image and the marriage", "উপপদ (A12): জীবনসঙ্গীর ভাবমূর্তি ও বিবাহ", "उपपद (A12): जीवनसाथी की छवि व विवाह"),
]


def arudha_padas(chart: Dict) -> List[Dict]:
    """Jaimini Arudha of each house: count from the house to its lord, then the same number again from the lord; if the result falls in the
    house itself or in its 7th, take the 10th from it. (Scorpio and Aquarius use Mars and Saturn, not the Jaimini dual lords.)"""
    lagna = chart["lagna"]["sign"]
    out = []
    for h in range(12):
        hs = (lagna + h) % 12
        lord = D.RASHI_LORD[hs]
        ls = chart["planets"][lord]["sign"]
        n = (ls - hs) % 12 + 1                   # house of the lord counted from the house (1..12)
        ar = (ls + n - 1) % 12
        rel = (ar - hs) % 12 + 1
        if rel in (1, 7):
            ar = (ar + 9) % 12
        out.append({"key": ARUDHA_NAMES[h][0], "house": h + 1, "sign": ar, "lord": lord})
    return out
