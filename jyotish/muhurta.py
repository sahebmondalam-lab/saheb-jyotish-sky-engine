# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""Daily muhurta tools: Choghadiya (day and night), planetary Hora, Panchak, Gandmool nakshatras."""
from __future__ import annotations

from datetime import date, timedelta
from typing import Dict, List, Optional

from . import data as D
from . import panchang as P

# name -> (bn, hi, quality)
_CHO = {
    "Udveg": ("উদ্বেগ", "उद्वेग", "bad"), "Char": ("চর", "चर", "neutral"), "Labh": ("লাভ", "लाभ", "good"), "Amrit": ("অমৃত", "अमृत", "good"),
    "Kaal": ("কাল", "काल", "bad"), "Shubh": ("শুভ", "शुभ", "good"), "Rog": ("রোগ", "रोग", "bad"),
}
# Weekday 0 = Sunday. Tables as given in the traditional panchangas (drikpanchang, hindutone).
_DAY = {
    0: "Udveg Char Labh Amrit Kaal Shubh Rog Udveg", 1: "Amrit Kaal Shubh Rog Udveg Char Labh Amrit", 2: "Rog Udveg Char Labh Amrit Kaal Shubh Rog",
    3: "Labh Amrit Kaal Shubh Rog Udveg Char Labh", 4: "Shubh Rog Udveg Char Labh Amrit Kaal Shubh", 5: "Char Labh Amrit Kaal Shubh Rog Udveg Char",
    6: "Kaal Shubh Rog Udveg Char Labh Amrit Kaal",
}
_NIGHT = {
    0: "Shubh Amrit Char Rog Kaal Labh Udveg Shubh", 1: "Char Rog Kaal Labh Udveg Shubh Amrit Char", 2: "Kaal Labh Udveg Shubh Amrit Char Rog Kaal",
    3: "Udveg Shubh Amrit Char Rog Kaal Labh Udveg", 4: "Amrit Char Rog Kaal Labh Udveg Shubh Amrit", 5: "Rog Kaal Labh Udveg Shubh Amrit Char Rog",
    6: "Labh Udveg Shubh Amrit Char Rog Kaal Labh",
}
_QUALITY = {"good": ("auspicious", "শুভ", "शुभ"), "neutral": ("neutral (fine for travel)", "মাঝারি (ভ্রমণে চলে)", "सामान्य (यात्रा में ठीक)"),
            "bad": ("avoid for new work", "নতুন কাজে এড়ানো ভালো", "नए कार्य में टालें")}
_HORA_SEQ = ["Sun", "Venus", "Mercury", "Moon", "Saturn", "Jupiter", "Mars"]


def _slot(name: str, a: float, b: float) -> Dict:
    bn, hi, q = _CHO[name]
    return {"name": {"en": name, "bn": bn, "hi": hi}, "quality": q, "quality_text": dict(zip(("en", "bn", "hi"), _QUALITY[q])), "start_jd": a, "end_jd": b}


def choghadiya(d: date, loc) -> Optional[Dict]:
    """8 day slots (sunrise to sunset) and 8 night slots (sunset to next sunrise) for the civil date d."""
    t = P.day_times(d, loc)
    t2 = P.day_times(d + timedelta(days=1), loc)
    rise, sset, nrise = t.get("sunrise_jd"), t.get("sunset_jd"), t2.get("sunrise_jd")
    if rise is None or sset is None or nrise is None:
        return None
    wd = t["weekday"]
    day = [_slot(n, rise + i * (sset - rise) / 8.0, rise + (i + 1) * (sset - rise) / 8.0) for i, n in enumerate(_DAY[wd].split())]
    night = [_slot(n, sset + i * (nrise - sset) / 8.0, sset + (i + 1) * (nrise - sset) / 8.0) for i, n in enumerate(_NIGHT[wd].split())]
    return {"weekday": wd, "day": day, "night": night}


def hora(d: date, loc) -> Optional[Dict]:
    """24 planetary horas: 12 unequal ones from sunrise to sunset, 12 from sunset to next sunrise; the first belongs to the weekday lord."""
    t = P.day_times(d, loc)
    t2 = P.day_times(d + timedelta(days=1), loc)
    rise, sset, nrise = t.get("sunrise_jd"), t.get("sunset_jd"), t2.get("sunrise_jd")
    if rise is None or sset is None or nrise is None:
        return None
    wd = t["weekday"]
    first = _HORA_SEQ.index(D.VARA_LORD[wd])
    out = []
    for k in range(24):
        if k < 12:
            a, b = rise + k * (sset - rise) / 12.0, rise + (k + 1) * (sset - rise) / 12.0
        else:
            a, b = sset + (k - 12) * (nrise - sset) / 12.0, sset + (k - 11) * (nrise - sset) / 12.0
        out.append({"planet": _HORA_SEQ[(first + k) % 7], "night": k >= 12, "start_jd": a, "end_jd": b})
    return {"weekday": wd, "horas": out}


def is_panchak(moon_sid: float) -> bool:
    """Panchak: the Moon in Kumbha or Meena (sidereal 300-360 degrees): second half of Dhanishta, Shatabhisha, Purva/Uttara Bhadrapada, Revati."""
    return 300.0 <= moon_sid % 360.0 < 360.0


GANDMOOL = (0, 8, 9, 17, 18, 26)       # Ashwini, Ashlesha, Magha, Jyeshtha, Mula, Revati (0-based)


def is_gandmool(nak_idx: int) -> bool:
    return nak_idx in GANDMOOL
