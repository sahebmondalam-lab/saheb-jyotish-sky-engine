# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""JSON builders for the Rashifal, Muhurta (Choghadiya, Hora, Panchak, Gandmool), Yogini dasha, Bhava Chalit and Arudha features."""
from __future__ import annotations

from datetime import date as _date, timedelta
from typing import Dict, List, Optional

from . import astro as A
from . import bhava as BH
from . import data as D
from . import muhurta as MU
from . import rashifal as RF
from . import yogini as YG
from .api import _day, _grah, _iso, _loc_block, _nak, _sign, _warnings, _prep, credit_block, now_jd
from .calendars import resolve_date
from .chart import build_chart
from .location import make_local_datetime, resolve_location
from .parse import is_unknown_time


def yogini_json(c: Dict, tz, njd: float) -> Dict:
    moon = c["planets"]["Moon"]["sidereal"]
    ps = YG.yogini_dasha(moon, c["meta"]["jd_ut"])
    bal = YG.balance_at_birth(moon)
    cur = YG.find_period(ps, njd)

    def y(i):
        return {**YG.info(i), "planet": _grah(YG.YOGINIS[i % 8][1])}
    out = {"cycle_years": YG.CYCLE_YEARS, "year_length_days": 365.25,
           "note": "Yogini dasha: 8 yoginis, 36-year cycle, started from the birth nakshatra; antardasha = maha years x sub years / 36. Traditional, not science.",
           "balance_at_birth": {**y(bal["index"]), "years_left": round(bal["years_left"], 3)},
           "mahadashas": [{**y(p["index"]), "start": _day(p["start"], tz), "end": _day(p["end"], tz)} for p in ps[:12]]}
    if cur:
        out["current"] = {"mahadasha": {**y(cur["maha"]["index"]), "start": _day(cur["maha"]["start"], tz), "end": _day(cur["maha"]["end"], tz)},
                          "antardasha": {**y(cur["antar"]["index"]), "start": _day(cur["antar"]["start"], tz), "end": _day(cur["antar"]["end"], tz)}}
    return out


def bhava_json(c: Dict, loc) -> Dict:
    ch = BH.chalit(c, loc)
    ar = BH.arudha_padas(c)
    names = {k: (en, bn, hi) for k, en, bn, hi in BH.ARUDHA_NAMES}
    return {"bhava_chalit": {
                "method": "Sripati: house centres from the ascendant and midheaven; each house runs from the midpoint with the previous centre to the midpoint with the next.",
                "houses": [{"house": h["house"], "start_deg": round(h["start"], 3), "middle_deg": round(h["madhya"], 3), "end_deg": round(h["end"], 3)} for h in ch["houses"]],
                "planets": [{**_grah(r["planet"]), "rashi_house": r["rashi_house"], "chalit_house": r["chalit_house"], "shifted": r["shifted"]} for r in ch["planets"]]},
            "arudha_padas": {"method": "Jaimini; Scorpio/Aquarius use Mars/Saturn (dual-lord rule not applied).",
                             "padas": [{"key": a["key"], "house": a["house"], "sign": _sign(a["sign"]), "lord": _grah(a["lord"]),
                                        "meaning": dict(zip(("en", "bn", "hi"), names[a["key"]]))} for a in ar]}}


def _slot_json(s: Dict, tz) -> Dict:
    return {"name": s["name"], "quality": s["quality"], "quality_text": s["quality_text"],
            "from": _iso(s["start_jd"], tz), "to": _iso(s["end_jd"], tz)}


def muhurta(date: Optional[str] = None, place: Optional[str] = None, lat: Optional[float] = None, lon: Optional[float] = None,
            tz: Optional[str] = None, calendar: Optional[str] = None, now: Optional[str] = None) -> Dict:
    """Choghadiya, Hora, Panchak and Gandmool for one local day (sunrise-based). Also tells which slot is running now if 'now' falls inside the day."""
    from .api import _today
    loc = resolve_location(place, lat, lon, tz, calendar)
    d = resolve_date(date, loc.calendar, loc.notes) if date else _today(loc)
    _prep(loc, d.year)
    ch, ho = MU.choghadiya(d, loc), MU.hora(d, loc)
    if ch is None or ho is None:
        raise ValueError("no sunrise/sunset on this day at this place (polar day or night): Choghadiya and Hora cannot be computed")
    t = loc.tz
    njd = now_jd(now)
    moon_rise_sid = A.sidereal_longitude("Moon", ch["day"][0]["start_jd"])
    nak = int(moon_rise_sid // (360.0 / 27.0))
    cur_ch = next((s for s in ch["day"] + ch["night"] if s["start_jd"] <= njd < s["end_jd"]), None)
    cur_ho = next((h for h in ho["horas"] if h["start_jd"] <= njd < h["end_jd"]), None)
    out = {"credit": credit_block(), "kind": "muhurta", "date": d.isoformat(), "place": _loc_block(loc), **_warnings(loc),
           "note": "Day slots run sunrise to sunset, night slots sunset to next sunrise (8 equal parts each). Choghadiya and Hora are traditional timing aids, not science.",
           "choghadiya": {"day": [_slot_json(s, t) for s in ch["day"]], "night": [_slot_json(s, t) for s in ch["night"]]},
           "hora": [{"planet": _grah(h["planet"]), "night": h["night"], "from": _iso(h["start_jd"], t), "to": _iso(h["end_jd"], t)} for h in ho["horas"]],
           "moon_at_sunrise": {"nakshatra": _nak(nak), "panchak": MU.is_panchak(moon_rise_sid), "gandmool": MU.is_gandmool(nak),
                               "panchak_note": "Panchak = Moon in Kumbha/Meena sidereal (second half of Dhanishta to Revati).",
                               "gandmool_note": "Gandmool nakshatras: Ashwini, Ashlesha, Magha, Jyeshtha, Mula, Revati."}}
    if cur_ch:
        out["running_now"] = {"choghadiya": _slot_json(cur_ch, t), **({"hora": {"planet": _grah(cur_ho["planet"])}} if cur_ho else {})}
    return out


def _resolve_person(date, time, place, lat, lon, tz, name, calendar):
    loc = resolve_location(place, lat, lon, tz, calendar)
    unknown = is_unknown_time(time)
    local_dt = make_local_datetime(date, "12:00" if unknown else time, loc)
    _prep(loc, local_dt.year, unknown)
    c = build_chart(local_dt, loc, name)
    return loc, c, unknown


def rashifal(sign: Optional[str] = None, period: str = "day", date: Optional[str] = None, place: Optional[str] = None,
             lat: Optional[float] = None, lon: Optional[float] = None, tz: Optional[str] = None, calendar: Optional[str] = None,
             birth_date: Optional[str] = None, birth_time: Optional[str] = None, birth_place: Optional[str] = None,
             birth_lat: Optional[float] = None, birth_lon: Optional[float] = None, birth_tz: Optional[str] = None) -> Dict:
    """Rashifal from Gochar. Give a Moon sign (1-12 / Mesha / Aries ...) or a birth date+time+place (the Moon sign and nakshatra are then
    computed; Tara Bala is added). With neither, all 12 signs are returned. The forecast place only sets the local day (default Kolkata)."""
    if period not in ("day", "week", "month"):
        raise ValueError("period must be day, week or month")
    from .api import _today
    notes: List[str] = []
    loc = resolve_location(place or ("kolkata" if lat is None and lon is None else None), lat, lon, tz, calendar)
    if not place and lat is None and lon is None:
        notes.append("No place given for the forecast day: Kolkata (IST) was used to decide the local day.")
    d = resolve_date(date, loc.calendar, loc.notes) if date else _today(loc)
    _prep(loc, d.year)
    nak = None
    person = None
    if birth_date:
        bl, c, unknown = _resolve_person(birth_date, birth_time, birth_place, birth_lat, birth_lon, birth_tz, "", calendar)
        ms = c["moon_sign"]
        nak = c["planets"]["Moon"]["nakshatra"]
        signs = [ms]
        person = {"moon_sign": _sign(ms), "birth_nakshatra": _nak(nak), "birth_time_known": not unknown}
        if unknown:
            notes.append("Birth time unknown: noon was used. If the Moon is near a sign edge the Moon sign (and the nakshatra, so Tara Bala) may be wrong.")
        notes.extend(n for n in bl.notes if n not in notes)
    elif sign is not None:
        signs = [RF.sign_index(sign)]
    else:
        signs = None
    r = RF.rashifal(d, loc.tz, signs, period, nak)
    out = {"credit": credit_block(), "kind": "rashifal", "period": period, "from": r["start"], "days": r["days"], "place_for_day": _loc_block(loc),
           **({"person": person} if person else {}), **({"warnings": notes + list(loc.notes)} if notes or loc.notes else {}),
           "method": "Gochar (transits counted from the natal Moon sign): favourable houses per planet, Chandrashtama, Tara Bala. Traditional belief, not science; "
                     "the stars (1-5) are a simple weighted count of favourable transits.",
           "signs": []}
    for s in r["signs"]:
        item = {"sign": _sign(s["sign"]), "average_stars": s["average_stars"], "lucky": {**s["lucky"], "ruling_planet": _grah(s["lucky"]["ruling_planet"])},
                "days": []}
        for row in s["days"]:
            th = RF.HOUSE_THEME[(row["moon_house"] - 1) % 12]
            dd = {"date": row["date"], "stars": row["stars"], "moon_house": row["moon_house"], "moon_in": _sign(row["moon_sign"]),
                  "moon_theme": {"en": th[0], "bn": th[1], "hi": th[2]}, "chandrashtama": row["chandrashtama"],
                  "favourable_planets": [_grah(t["planet"]) for t in row["transits"] if t["favourable"]],
                  "unfavourable_planets": [_grah(t["planet"]) for t in row["transits"] if not t["favourable"]]}
            if row["moon_changes"]:
                dd["moon_changes_sign_to"] = [{"sign": _sign(m["to_sign"]), "about": _iso(m["approx_jd"], loc.tz)} for m in row["moon_changes"]]
            if "tara_bala" in row:
                dd["tara_bala"] = row["tara_bala"]
            item["days"].append(dd)
        if "best_days" in s:
            item["best_days"], item["careful_days"] = s["best_days"], s["careful_days"]
        out["signs"].append(item)
    return out
