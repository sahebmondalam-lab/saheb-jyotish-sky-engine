# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""Yogini dasha: the 36-year, eight-yogini cycle that starts from the Moon's nakshatra (repeats three times in 108 years)."""
from __future__ import annotations

from typing import Dict, List, Optional

from .dasha import NAK_LEN, YEAR_DAYS

# order, yogini, ruling planet, years, names (bn, hi), traditional nature (en, bn, hi)
YOGINIS = [
    ("Mangala", "Moon", 1, "মঙ্গলা", "मंगला", ("auspicious: beginnings, comfort, good news", "শুভ: নতুন শুরু, স্বস্তি, ভালো খবর", "शुभ: नई शुरुआत, सुख, अच्छी खबर")),
    ("Pingala", "Sun", 2, "পিঙ্গলা", "पिंगला", ("friction and anger: authority, conflicts, heat", "ঘর্ষণ ও রাগ: কর্তৃপক্ষ, বিবাদ", "टकराव व क्रोध: अधिकारी, विवाद")),
    ("Dhanya", "Jupiter", 3, "ধন্যা", "धन्या", ("prosperous: wealth, learning, blessings", "সমৃদ্ধি: ধন, বিদ্যা, আশীর্বাদ", "समृद्धि: धन, विद्या, आशीर्वाद")),
    ("Bhramari", "Mars", 4, "ভ্রামরী", "भ्रामरी", ("restless: travel, wandering, effort and risk", "অস্থির: ভ্রমণ, ছোটাছুটি, পরিশ্রম ও ঝুঁকি", "अस्थिर: यात्रा, भागदौड़, परिश्रम व जोखिम")),
    ("Bhadrika", "Mercury", 5, "ভদ্রিকা", "भद्रिका", ("gains through intellect: trade, communication, money", "বুদ্ধিতে লাভ: ব্যবসা, যোগাযোগ, অর্থ", "बुद्धि से लाभ: व्यापार, संवाद, धन")),
    ("Ulka", "Saturn", 6, "উল্কা", "उल्का", ("hard: delays, burdens, loss and discipline", "কঠিন: দেরি, বোঝা, ক্ষতি ও শৃঙ্খলা", "कठिन: देरी, बोझ, हानि व अनुशासन")),
    ("Siddha", "Venus", 7, "সিদ্ধা", "सिद्धा", ("successful: achievement, relationships, comfort", "সাফল্য: অর্জন, সম্পর্ক, আরাম", "सफलता: उपलब्धि, संबंध, सुख")),
    ("Sankata", "Rahu", 8, "সঙ্কটা", "संकटा", ("crisis: sudden trouble, confusion, obstacles", "সঙ্কট: আকস্মিক সমস্যা, বিভ্রান্তি, বাধা", "संकट: अचानक परेशानी, भ्रम, बाधाएँ")),
]
CYCLE_YEARS = 36


def info(i: int) -> Dict:
    y = YOGINIS[i % 8]
    return {"yogini": {"en": y[0], "bn": y[3], "hi": y[4]}, "key": y[0], "planet": y[1], "years": y[2],
            "meaning": {"en": y[5][0], "bn": y[5][1], "hi": y[5][2]}}


def start_index(moon_sid: float) -> int:
    """Index (0 = Mangala) of the yogini ruling at birth: (nakshatra number + 3) mod 8, with 0 meaning the 8th (Sankata)."""
    n = int(moon_sid // NAK_LEN) + 1          # 1..27
    return (n + 2) % 8


def yogini_dasha(moon_sid: float, birth_jd_ut: float, span_years: float = 108.0) -> List[Dict]:
    first = start_index(moon_sid)
    elapsed = (moon_sid % NAK_LEN) / NAK_LEN
    start = birth_jd_ut - elapsed * YOGINIS[first][2] * YEAR_DAYS
    end_limit = birth_jd_ut + span_years * YEAR_DAYS
    periods: List[Dict] = []
    i, t = first, start
    while t < end_limit:
        yy = YOGINIS[i % 8][2]
        dur = yy * YEAR_DAYS
        antars, ta = [], t
        for k in range(8):
            sub = (i + k) % 8
            ad = yy * YOGINIS[sub][2] / float(CYCLE_YEARS) * YEAR_DAYS
            antars.append({"index": sub, "start": ta, "end": ta + ad})
            ta += ad
        periods.append({"index": i % 8, "start": t, "end": t + dur, "antar": antars})
        t += dur
        i += 1
    return periods


def balance_at_birth(moon_sid: float) -> Dict:
    i = start_index(moon_sid)
    elapsed = (moon_sid % NAK_LEN) / NAK_LEN
    return {"index": i, "years_left": YOGINIS[i][2] * (1.0 - elapsed)}


def find_period(periods: List[Dict], jd: float) -> Optional[Dict]:
    for p in periods:
        if p["start"] <= jd < p["end"]:
            for a in p["antar"]:
                if a["start"] <= jd < a["end"]:
                    return {"maha": p, "antar": a}
    return None
