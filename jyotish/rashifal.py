# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""Rashifal (horoscope by Moon sign) for a day, a week or a month, from classical Gochar (transit) rules.

How it works (all traditional, none of it science): every planet's transit position is counted as a house from the person's Moon sign;
each planet has a set of houses where its transit is traditionally favourable (GOCHAR_FAV). The share of favourable weight gives 1-5 stars.
Chandrashtama (Moon in the 8th from the natal Moon sign) lowers it by one star. If the birth nakshatra is known, Tara Bala is shown too.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Dict, List, Optional

from . import astro as A
from . import data as D
from .data_hi import h as _hi  # noqa: F401  (kept so a missing Hindi table fails loudly at import)

GOCHAR_FAV = {
    "Sun": {3, 6, 10, 11}, "Moon": {1, 3, 6, 7, 10, 11}, "Mars": {3, 6, 11}, "Mercury": {2, 4, 6, 8, 10, 11},
    "Jupiter": {2, 5, 7, 9, 11}, "Venus": {1, 2, 3, 4, 5, 8, 9, 11, 12}, "Saturn": {3, 6, 11}, "Rahu": {3, 6, 10, 11}, "Ketu": {3, 6, 11},
}
WEIGHT = {"Sun": 1.0, "Moon": 1.5, "Mars": 1.0, "Mercury": 1.0, "Jupiter": 2.0, "Venus": 1.0, "Saturn": 2.0, "Rahu": 1.0, "Ketu": 1.0}
PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")

HOUSE_THEME = [
    ("self, health and mood", "নিজে, স্বাস্থ্য ও মেজাজ", "स्वयं, स्वास्थ्य व मनोदशा"),
    ("money, speech and family", "অর্থ, কথা ও পরিবার", "धन, वाणी व परिवार"),
    ("effort, courage and siblings", "উদ্যম, সাহস ও ভাইবোন", "पराक्रम, साहस व भाई-बहन"),
    ("home, mother and peace of mind", "ঘর, মা ও মনের শান্তি", "घर, माता व मन की शांति"),
    ("study, children and romance", "পড়াশোনা, সন্তান ও প্রেম", "विद्या, संतान व प्रेम"),
    ("work, health and rivals", "কাজ, স্বাস্থ্য ও প্রতিদ্বন্দ্বী", "सेवा, स्वास्थ्य व प्रतिद्वंद्वी"),
    ("partner, partnerships and trade", "সঙ্গী, অংশীদারি ও ব্যবসা", "जीवनसाथी, साझेदारी व व्यापार"),
    ("sudden events, health and hidden matters", "আকস্মিক ঘটনা, স্বাস্থ্য ও গোপন বিষয়", "अचानक घटनाएँ, स्वास्थ्य व गुप्त विषय"),
    ("luck, father, teachers and long travel", "ভাগ্য, বাবা, গুরু ও দূরের যাত্রা", "भाग्य, पिता, गुरु व लंबी यात्रा"),
    ("career, status and public life", "কর্মজীবন, মর্যাদা ও সমাজ", "कर्म, प्रतिष्ठा व सार्वजनिक जीवन"),
    ("gains, friends and income", "লাভ, বন্ধু ও আয়", "लाभ, मित्र व आय"),
    ("expenses, rest and distant places", "খরচ, বিশ্রাম ও দূর জায়গা", "खर्च, विश्राम व दूर के स्थान"),
]
_COLOR = {"Sun": ("orange / gold", "কমলা / সোনালি", "नारंगी / सुनहरा"), "Moon": ("white / cream", "সাদা / ক্রিম", "सफेद / क्रीम"),
          "Mars": ("red", "লাল", "लाल"), "Mercury": ("green", "সবুজ", "हरा"), "Jupiter": ("yellow", "হলুদ", "पीला"),
          "Venus": ("white / pink", "সাদা / গোলাপি", "सफेद / गुलाबी"), "Saturn": ("blue / black", "নীল / কালো", "नीला / काला")}
_NUM = {"Sun": 1, "Moon": 2, "Jupiter": 3, "Mercury": 5, "Venus": 6, "Saturn": 8, "Mars": 9}
TARA = [("Janma", "জন্ম", "जन्म", False), ("Sampat", "সম্পৎ", "संपत्", True), ("Vipat", "বিপৎ", "विपत्", False), ("Kshema", "ক্ষেম", "क्षेम", True),
        ("Pratyari", "প্রত্যরি", "प्रत्यरि", False), ("Sadhaka", "সাধক", "साधक", True), ("Vadha", "বধ", "वध", False),
        ("Mitra", "মিত্র", "मित्र", True), ("Ati-mitra", "অতি মিত্র", "अति मित्र", True)]


def sign_index(s) -> int:
    """Rashi from a number 1-12, a Sanskrit name (Mesha...), a Western name (Aries...), or the Bengali name."""
    if isinstance(s, int):
        if 1 <= s <= 12:
            return s - 1
        raise ValueError("sign number must be 1-12")
    t = str(s).strip().lower()
    if t.isdigit():
        return sign_index(int(t))
    for i in range(12):
        names = {D.WESTERN[i].lower(), D.RASHI[i][0].split(" ")[0].lower(), D.RASHI[i][1].lower()}
        if t in names:
            return i
    raise ValueError(f"unknown sign '{s}': use 1-12, Mesha..Meena, or Aries..Pisces")


def tara_bala(birth_nak: int, day_nak: int) -> Dict:
    count = (day_nak - birth_nak) % 27 + 1
    t = count % 9 or 9
    n = TARA[t - 1]
    return {"count": count, "tara": {"en": n[0], "bn": n[1], "hi": n[2]}, "favourable": n[3]}


def _positions(jd: float) -> Dict[str, int]:
    return {g: int(A.sidereal_longitude(g, jd) // 30) % 12 for g in PLANETS}


def day_rating(moon_sign: int, pos: Dict[str, int], natal_nak: Optional[int] = None, day_nak: Optional[int] = None) -> Dict:
    fav, tot, rows = 0.0, 0.0, []
    for g in PLANETS:
        house = (pos[g] - moon_sign) % 12 + 1
        ok = house in GOCHAR_FAV[g]
        fav += WEIGHT[g] if ok else 0.0
        tot += WEIGHT[g]
        rows.append({"planet": g, "house": house, "favourable": ok})
    stars = int(round(1 + 4 * fav / tot))
    moon_house = (pos["Moon"] - moon_sign) % 12 + 1
    ashtama = moon_house == 8
    if ashtama:
        stars = max(1, stars - 1)
    out = {"stars": stars, "score": round(fav / tot, 3), "moon_house": moon_house, "chandrashtama": ashtama, "transits": rows}
    if natal_nak is not None and day_nak is not None:
        out["tara_bala"] = tara_bala(natal_nak, day_nak)
    return out


def _lucky(sign: int) -> Dict:
    lord = D.RASHI_LORD[sign]
    c = _COLOR[lord]
    return {"ruling_planet": lord, "colour": {"en": c[0], "bn": c[1], "hi": c[2]}, "number": _NUM[lord],
            "note": "traditional associations of the sign's ruling planet"}


def rashifal(start: date, tz, moon_signs: Optional[List[int]] = None, period: str = "day", natal_nak: Optional[int] = None) -> Dict:
    """Ratings for each requested Moon sign (default all 12) over day (1), week (7) or month (30) days from start (noon, local zone tz)."""
    days = {"day": 1, "week": 7, "month": 30}[period]
    signs = list(range(12)) if moon_signs is None else moon_signs
    per_day = []
    for k in range(days):
        d = start + timedelta(days=k)
        jd = A.julian_day(datetime(d.year, d.month, d.day, 12, 0, tzinfo=tz))
        pos = _positions(jd)
        mo_deg = A.sidereal_longitude("Moon", jd)
        # when does the Moon leave its sign during this local day? (sampled every 20 minutes between local midnight and the next)
        jd0 = A.julian_day(datetime(d.year, d.month, d.day, tzinfo=tz))
        seg, prev = [], int(A.sidereal_longitude("Moon", jd0) // 30)
        t = jd0
        for _ in range(72):
            t += 1.0 / 72.0
            s = int(A.sidereal_longitude("Moon", t) // 30)
            if s != prev:
                seg.append({"to_sign": s, "approx_jd": t})
                prev = s
        per_day.append({"date": d.isoformat(), "jd": jd, "pos": pos, "moon_nak": int(mo_deg // (360.0 / 27.0)), "moon_changes": seg})
    out_signs = []
    for s in signs:
        rows = []
        for pdv in per_day:
            r = day_rating(s, pdv["pos"], natal_nak, pdv["moon_nak"] if natal_nak is not None else None)
            r["date"] = pdv["date"]
            r["moon_sign"] = pdv["pos"]["Moon"]
            r["moon_changes"] = pdv["moon_changes"]
            rows.append(r)
        avg = sum(r["stars"] for r in rows) / len(rows)
        item = {"sign": s, "average_stars": round(avg, 2), "days": rows, "lucky": _lucky(s)}
        if len(rows) > 1:
            by = sorted(rows, key=lambda r: (-r["score"], r["date"]))
            item["best_days"] = [r["date"] for r in by[:3]]
            item["careful_days"] = [r["date"] for r in sorted(rows, key=lambda r: (r["score"], r["date"]))[:3]]
        out_signs.append(item)
    return {"period": period, "start": start.isoformat(), "days": days, "signs": out_signs}


def stars_text(n: float) -> str:
    n = int(round(n))
    return "*" * n + "." * (5 - n)
