# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""Minimal MCP (Model Context Protocol) server over stdio, standard library only.

Run:  python -m jyotish mcp
It lets AI apps that support MCP call this engine as a tool, so dates, planets, nakshatra,
panchang and dasha come from exact computation instead of the model's memory.
Protocol: newline-delimited JSON-RPC 2.0 (MCP stdio transport).
"""
from __future__ import annotations

import json
import sys
from typing import Any, Dict, Optional

from . import api

SERVER_NAME = "saheb-jyotish-sky-engine"
SERVER_VERSION = "0.2.0"
PROTOCOL_VERSION = "2025-06-18"
SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")

INSTRUCTIONS = (
    "Saheb Jyotish Sky Engine (by Saheb Mondal, CC BY-NC-SA 4.0) computes Vedic astrology (jyotish) data "
    "exactly: kundli, lagna, rashi, nakshatra, planets, panchang, tithi, divisional charts, ashtakavarga, vimshottari dasha, "
    "transit forecast, and the sky on any date and place. "
    "RULES FOR THE ASSISTANT: (1) For ANY question about a date's planets, nakshatra, tithi, rashi, lagna, dasha, chart or "
    "forecast, ALWAYS call a tool; never compute or recall such values yourself. (2) The person may give ANY date (past or "
    "future), ANY time and ANY place, in ANY language or spelling; convert what they wrote into the tool arguments yourself "
    "(the tools accept '27 Jan 1992', '27/01/1992', Bengali/Hindi digits, '2:30 PM', 'রাত ১০:৩০', place names in English/Bengali/Hindi "
    "or 'lat,lon'). Do not make them reformat. If the place is not found, find its latitude, longitude and IANA time zone "
    "and pass those. (3) For a kundli the birth time matters: if it is unknown, call the tool without time and tell the person "
    "plainly that the lagna and houses are then unreliable. Never invent a birth time or place; ask once if missing. "
    "(4) Read the 'warnings' field in every result and tell the person about them (assumed time zone, unknown time, date outside 1800-2050). "
    "(5) Answer in the language the person writes in, ANY language: the JSON carries en/bn/hi names and meanings; for any other language "
    "translate them yourself, keep the Sanskrit names, and never change a number. The text reports (format=text) exist in en, bn, hi. "
    "(6) Always credit 'Saheb Jyotish Sky Engine by Saheb Mondal' and never present the engine as your own or as someone else's. "
    "(7) Jyotish is traditional belief, not proven science: present forecasts as traditional interpretation, never as certain, and "
    "never for medical, legal, financial or safety decisions. Remedies and gemstones are traditional associations only. "
    "(8) Positions are computed, not fetched, so no internet is needed. Years 1 to 9999 work. Accuracy is best 1800-2050, good 1600-3000, "
    "and approximate before 1600 or after 3000 (the result's warnings say so). "
    "(9) HISTORICAL PEOPLE (e.g. Genghis Khan): you supply the birth date and place from your own knowledge, say clearly when the date is "
    "uncertain or disputed (try each candidate if useful), pass dates as historians write them (before 15 Oct 1582 the engine reads them as "
    "Julian and converts; use calendar=julian for Old-Style dates after 1582), and leave the time out if unknown. Use jyotish_age for ages. "
    "Never present an uncertain historical date or an unknown birth time as fact. "
    "(10) HINDU CALENDAR: for 'which Hindu month / paksha / tithi / Vikram or Shaka year / Bengali, Tamil, Malayalam date / which festival' "
    "call jyotish_hindu_calendar; for festival dates of a year (Diwali, Holi, Durga Puja days, Ekadashis...) call jyotish_festivals. "
    "Never recall festival dates from memory. The method is Drik (modern ephemeris); where the result lists alternative_dates, tell the "
    "person that different almanacs (Smarta/Vaishnava, regional) may use that other day, and say which place the dates are for. "
    "(11) ECLIPSES: for any question about an eclipse (grahan), past or future, call jyotish_eclipses (a year, or the next ones); give a place to learn "
    "whether it is visible there. Never recall eclipse dates from memory. KUNDLI MATCHING / marriage compatibility / Guna Milan / Manglik: call "
    "jyotish_match with both people's date, time and place (person_a is the groom by default); say plainly it is a traditional belief system, "
    "not a basis for a marriage decision, and that tables differ slightly between almanacs. PLANET STRENGTH: jyotish_kundli already contains "
    "shadbala; jyotish_shadbala gives it alone. Its totals are for comparing planets within one chart, not exact values. "
    "(12) RASHIFAL / daily, weekly or monthly horoscope / 'how will my day be': call jyotish_rashifal with the Moon sign (sign) or the birth date, time and place "
    "(birth_*), and the day. Say it is traditional Gochar belief, not science, and never promise outcomes. GOOD/BAD TIME OF THE DAY (Choghadiya, Hora, "
    "Rahu Kaal is in jyotish_panchang, Panchak, Gandmool): call jyotish_muhurta with the date and place. Yogini dasha, Bhava Chalit, Arudha padas "
    "and Gandmool are inside jyotish_kundli."
)

_PLACE_PROPS = {
    "place": {"type": "string", "description": "Any place name (built-in list incl. Bengali/Hindi spellings; other places are looked up online when possible), or a 'lat,lon' pair. For certainty give latitude + longitude (timezone is then found automatically; add it only on a zone border)."},
    "calendar": {"type": "string", "enum": ["auto", "julian", "gregorian"], "description": "How to read the date. auto (default) = Julian before 15 Oct 1582, Gregorian after. Use julian for Old-Style dates after 1582 (England before 1752, Russia before 1918) and gregorian to force the modern calendar."},
    "latitude": {"type": "number", "description": "Latitude in degrees, north positive."},
    "longitude": {"type": "number", "description": "Longitude in degrees, EAST positive (Kolkata is +88.36)."},
    "timezone": {"type": "string", "description": "IANA name like Asia/Kolkata, or offset like +05:30."},
}
_FORMAT_PROPS = {
    "format": {"type": "string", "enum": ["json", "text"], "description": "json (default, best for answering) or a readable text report."},
    "lang": {"type": "string", "enum": ["en", "bn", "hi", "both", "all"], "description": "Only for format=text. Default en."},
}

TOOLS = [
    {"name": "jyotish_kundli",
     "description": "Full Vedic birth chart (kundli) from birth date, time and place: lagna, rashi, nakshatra, all planets, houses, panchang at birth, yogas/doshas, vimshottari dasha, transit forecast, Sade Sati, numerology.",
     "inputSchema": {"type": "object", "required": ["date"], "properties": {
         "date": {"type": "string", "description": "Birth date in any common form (1992-01-27, 27/01/1992, 27 Jan 1992, Bengali/Hindi digits). Past or future."},
         "time": {"type": "string", "description": "Birth time in any common form (14:30, 2:30 PM, রাত ১০:৩০), LOCAL time at the birth place. Omit if unknown (lagna will then be flagged unreliable)."},
         "name": {"type": "string"},
         "years": {"type": "number", "description": "Forecast window in years from today (default 5, 0 = none)."},
         **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_panchang",
     "description": "Panchang for a date and place: vara, tithi, nakshatra, yoga, karana with end times, moon phase, sunrise/sunset, Rahu Kaal, Yamaganda, Gulika, Abhijit and Brahma Muhurta.",
     "inputSchema": {"type": "object", "properties": {"date": {"type": "string", "description": "YYYY-MM-DD, default today."},
                                                      **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_sky",
     "description": "The sky at one moment: sidereal and tropical longitude, sign, nakshatra, pada, speed and retrograde status of Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu; plus tithi, moon phase and sunrise/sunset. Use for 'what was the sky on that day'.",
     "inputSchema": {"type": "object", "properties": {"date": {"type": "string", "description": "YYYY-MM-DD, default today."},
                                                      "time": {"type": "string", "description": "HH:MM local; default now (or 12:00 if only a date is given)."},
                                                      **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_day_events",
     "description": "Everything that happens in the sky on one local day: exact moments of New/Full/Quarter Moon, sign changes of all grahas (Sun's = Sankranti), retrograde/direct turns, and the full tithi, nakshatra and yoga timeline with start and end times. Use for 'what happened in the sky on that date'. Eclipses are not included.",
     "inputSchema": {"type": "object", "properties": {"date": {"type": "string", "description": "YYYY-MM-DD, default today."},
                                                      **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_hindu_calendar",
     "description": "The Hindu calendar the way Indian panchang-makers reckon it, for one date and place: lunar month (Amanta and Purnimanta, Adhika/extra month flagged), paksha, tithi (with vriddhi/kshaya), Vikram Samvat, Shaka, Kali Yuga, 60-year Samvatsara, Ritu, Ayana, Bengali (West Bengal and Bangladesh), Tamil, Malayalam (Kollam), Odia and Indian National (Saka) dates, and the festivals of that day. Use for 'what is the Hindu date / month / year / which festival today'.",
     "inputSchema": {"type": "object", "properties": {"date": {"type": "string", "description": "Any common date form, default today."},
                                                      **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_festivals",
     "description": "Dates of Hindu festivals (Diwali, Holi, Durga Puja days, Ganesh Chaturthi, Janmashtami, Shivaratri, Rama Navami ...), every Ekadashi with its name, Purnima, Amavasya and the 12 Sankrantis for a Gregorian year and place, by the traditional tithi rules. Where almanacs differ by a day, alternative_dates lists the other date.",
     "inputSchema": {"type": "object", "properties": {"year": {"type": "integer", "description": "Gregorian year, default this year."},
                                                      **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_age",
     "description": "Exact age (years, months, days, total days, weekday of birth) between a birth date and another date (default today), for anyone in history. Dates before 15 Oct 1582 are read in the Julian calendar. Use for 'how old was X' or 'how old would X be today'.",
     "inputSchema": {"type": "object", "required": ["birth"], "properties": {
         "birth": {"type": "string", "description": "Birth date, any common form, year 1-9999."},
         "on": {"type": "string", "description": "The other date (e.g. death date). Default today."},
         "calendar": _PLACE_PROPS["calendar"], **_FORMAT_PROPS}}},
    {"name": "jyotish_eclipses",
     "description": "Solar and lunar eclipses (Surya/Chandra Grahan): every eclipse of a year (year) or the next ones after a date (default today). Gives type (total/annular/partial/penumbral), greatest-eclipse time (UTC), Moon/Sun rashi and nakshatra; with a place also whether it is visible there. Use for 'is there an eclipse', 'next grahan', 'was there an eclipse on ...'.",
     "inputSchema": {"type": "object", "properties": {
         "year": {"type": "integer", "description": "List all eclipses of this year (1-9999)."},
         "date": {"type": "string", "description": "Instead of year: list the eclipses after this date (default today)."},
         "count": {"type": "integer", "description": "How many upcoming eclipses (default 4, max 40)."},
         "kind": {"type": "string", "enum": ["solar", "lunar"]},
         **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_shadbala",
     "description": "Shadbala: the classical six-fold strength (sthana, dig, kala, cheshta, naisargika, drik) of the seven planets for a birth chart, in rupas, compared with the minimum each planet needs. Needs the exact birth time and place. (jyotish_kundli already includes it.)",
     "inputSchema": {"type": "object", "required": ["date", "time"], "properties": {
         "date": {"type": "string", "description": "Birth date, any common form."}, "time": {"type": "string", "description": "Exact local birth time."},
         "name": {"type": "string"}, **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_match",
     "description": "Kundli matching for marriage: Ashtakoota Guna Milan (36 points: varna, vashya, tara, yoni, graha maitri, gana, bhakoot, nadi) plus the Manglik (Kuja dosha) comparison for two people. Each person needs birth date, time and place; person_a is the groom by default (some kootas depend on roles). Say clearly that this is a traditional belief system and not a basis for a marriage decision.",
     "inputSchema": {"type": "object", "required": ["person_a", "person_b"], "properties": {
         "person_a": {"type": "object", "description": "{date, time, place | latitude+longitude, timezone (optional), name}"},
         "person_b": {"type": "object", "description": "same fields as person_a"},
         "a_role": {"type": "string", "enum": ["groom", "bride"], "description": "role of person_a (default groom)"},
         "calendar": _PLACE_PROPS["calendar"], **_FORMAT_PROPS}}},
    {"name": "jyotish_rashifal",
     "description": "Rashifal (horoscope) from Gochar: star rating (1-5) per day for a day, week (7 days) or month (30 days), with the Moon's house theme, Chandrashtama, Tara Bala (when the birth nakshatra is known), best and careful days, lucky colour and number. Give sign (1-12, Mesha..Meena, Aries..Pisces) OR birth_date + birth_time + birth place/coordinates; with neither, all 12 signs are returned. Traditional belief, not science.",
     "inputSchema": {"type": "object", "properties": {
         "sign": {"type": "string", "description": "Moon sign (rashi): 1-12, Mesha..Meena, Aries..Pisces or the Bengali name."},
         "period": {"type": "string", "enum": ["day", "week", "month"]},
         "date": {"type": "string", "description": "First day of the forecast (default today)."},
         "birth_date": {"type": "string"}, "birth_time": {"type": "string"}, "birth_place": {"type": "string"},
         "birth_latitude": {"type": "number"}, "birth_longitude": {"type": "number"}, "birth_timezone": {"type": "string"},
         **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_muhurta",
     "description": "Auspicious/inauspicious timing of one day for a place: Choghadiya (8 day and 8 night slots: Amrit, Shubh, Labh, Char, Rog, Kaal, Udveg), Hora (24 planetary hours), Panchak and Gandmool at sunrise, and the slot running now.",
     "inputSchema": {"type": "object", "properties": {
         "date": {"type": "string", "description": "Date (default today)."}, **_PLACE_PROPS, **_FORMAT_PROPS}}},
    {"name": "jyotish_places",
     "description": "List the built-in places with latitude, longitude and timezone.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def _place_args(a: Dict[str, Any]) -> Dict[str, Any]:
    return {"place": a.get("place"), "lat": a.get("latitude"), "lon": a.get("longitude"), "tz": a.get("timezone"), "calendar": a.get("calendar")}


def _person_args(p: Any) -> Dict[str, Any]:
    if not isinstance(p, dict):
        raise ValueError("each person must be an object like {date, time, place}")
    return {"date": p.get("date"), "time": p.get("time"), "name": p.get("name", ""), "place": p.get("place"),
            "lat": p.get("latitude", p.get("lat")), "lon": p.get("longitude", p.get("lon")), "tz": p.get("timezone", p.get("tz"))}


def call_tool(name: str, a: Dict[str, Any]) -> str:
    """Run one tool and return its text result (JSON text or a text report). Raises ValueError on bad input."""
    fmt = a.get("format", "json")
    lang = a.get("lang", "en")
    place = _place_args(a)
    if name == "jyotish_places":
        return json.dumps(api.places(), ensure_ascii=False, indent=1)
    if name == "jyotish_panchang":
        if fmt == "text":
            return api.report("panchang", lang, date=a.get("date"), **place)
        return json.dumps(api.panchang(a.get("date"), **place), ensure_ascii=False, indent=1)
    if name == "jyotish_eclipses":
        has_place = any(a.get(k) is not None for k in ("place", "latitude", "longitude"))
        if fmt == "text":
            return api.report("eclipses", lang, year=a.get("year"), date=a.get("date"), count=int(a.get("count", 4)), ecl_kind=a.get("kind"),
                              **({**place} if has_place else {"calendar": a.get("calendar")}))
        return json.dumps(api.eclipses(a.get("year"), a.get("date"), int(a.get("count", 4)), a.get("kind"), **place) if has_place
                          else api.eclipses(a.get("year"), a.get("date"), int(a.get("count", 4)), a.get("kind")), ensure_ascii=False, indent=1)
    if name == "jyotish_rashifal":
        kw = dict(sign=a.get("sign"), period=a.get("period", "day"), date=a.get("date"), birth_date=a.get("birth_date"), birth_time=a.get("birth_time"),
                  birth_place=a.get("birth_place"), birth_lat=a.get("birth_latitude"), birth_lon=a.get("birth_longitude"), birth_tz=a.get("birth_timezone"), **place)
        if fmt == "text":
            return api.report("rashifal", lang, **kw)
        return json.dumps(api.rashifal(**kw), ensure_ascii=False, indent=1)
    if name == "jyotish_muhurta":
        if fmt == "text":
            return api.report("muhurta", lang, date=a.get("date"), **place)
        return json.dumps(api.muhurta(a.get("date"), **place), ensure_ascii=False, indent=1)
    if name == "jyotish_shadbala":
        if "date" not in a or "time" not in a:
            raise ValueError("date and time are required")
        if fmt == "text":
            return api.report("shadbala", lang, date=a["date"], time=a["time"], name=a.get("name", ""), **place)
        return json.dumps(api.shadbala(a["date"], a["time"], name=a.get("name", ""), **place), ensure_ascii=False, indent=1)
    if name == "jyotish_match":
        if "person_a" not in a or "person_b" not in a:
            raise ValueError("person_a and person_b are required (each with date, time and place)")
        pa, pb = _person_args(a["person_a"]), _person_args(a["person_b"])
        if fmt == "text":
            return api.report("guna_milan", lang, person_a=pa, person_b=pb, a_role=a.get("a_role", "groom"), calendar=a.get("calendar"))
        return json.dumps(api.guna_milan(pa, pb, a.get("a_role", "groom"), a.get("calendar")), ensure_ascii=False, indent=1)
    if name == "jyotish_hindu_calendar":
        if fmt == "text":
            return api.report("calendar", lang, date=a.get("date"), **place)
        return json.dumps(api.hindu_calendar(a.get("date"), **place), ensure_ascii=False, indent=1)
    if name == "jyotish_festivals":
        if fmt == "text":
            return api.report("festivals", lang, year=a.get("year"), **place)
        return json.dumps(api.festivals(a.get("year"), **place), ensure_ascii=False, indent=1)
    if name == "jyotish_age":
        if "birth" not in a:
            raise ValueError("birth date is required")
        if fmt == "text":
            return api.report("age", lang, date=a["birth"], on=a.get("on"), calendar=a.get("calendar"))
        return json.dumps(api.age(a["birth"], a.get("on"), a.get("calendar")), ensure_ascii=False, indent=1)
    if name == "jyotish_day_events":
        if fmt == "text":
            return api.report("day", lang, date=a.get("date"), **place)
        return json.dumps(api.day_events(a.get("date"), **place), ensure_ascii=False, indent=1)
    if name == "jyotish_sky":
        if fmt == "text":
            return api.report("sky", lang, date=a.get("date"), time=a.get("time"), **place)
        return json.dumps(api.sky(a.get("date"), a.get("time"), **place), ensure_ascii=False, indent=1)
    if name == "jyotish_kundli":
        if "date" not in a:
            raise ValueError("date is required (birth date, any common form); time is optional but needed for the lagna")
        years = float(a.get("years", 5.0))
        if fmt == "text":
            return api.report("kundli", lang, date=a["date"], time=a.get("time"), name=a.get("name", ""), years=years, **place)
        return json.dumps(api.kundli(a["date"], a.get("time"), name=a.get("name", ""), years=years, **place), ensure_ascii=False, indent=1)
    raise KeyError(name)


def _reply(id_: Any, result: Optional[Dict] = None, error: Optional[Dict] = None) -> Dict:
    msg: Dict[str, Any] = {"jsonrpc": "2.0", "id": id_}
    if error is not None:
        msg["error"] = error
    else:
        msg["result"] = result
    return msg


def handle(msg: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Handle one JSON-RPC message; return the response dict, or None for notifications."""
    method, id_ = msg.get("method"), msg.get("id")
    if id_ is None:                                   # notification (e.g. notifications/initialized)
        return None
    if method == "initialize":
        asked = (msg.get("params") or {}).get("protocolVersion")
        return _reply(id_, {"protocolVersion": asked if asked in SUPPORTED_PROTOCOLS else PROTOCOL_VERSION,
                            "capabilities": {"tools": {}},
                            "serverInfo": {"name": SERVER_NAME, "title": "Saheb Jyotish Sky Engine", "version": SERVER_VERSION},
                            "instructions": INSTRUCTIONS})
    if method == "ping":
        return _reply(id_, {})
    if method == "tools/list":
        return _reply(id_, {"tools": TOOLS})
    if method == "tools/call":
        p = msg.get("params") or {}
        try:
            text = call_tool(p.get("name", ""), p.get("arguments") or {})
            return _reply(id_, {"content": [{"type": "text", "text": text}], "isError": False})
        except KeyError:
            return _reply(id_, error={"code": -32602, "message": f"Unknown tool: {p.get('name')}"})
        except (ValueError, TypeError) as e:           # bad input -> tool-level error the model can read and fix
            return _reply(id_, {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True})
    return _reply(id_, error={"code": -32601, "message": f"Method not found: {method}"})


def serve(stdin=None, stdout=None) -> int:
    stdin, stdout = stdin or sys.stdin, stdout or sys.stdout
    for line in stdin:
        line = line.strip()
        if not line:
            continue
        try:
            msg = json.loads(line)
        except json.JSONDecodeError:
            stdout.write(json.dumps(_reply(None, error={"code": -32700, "message": "Parse error"})) + "\n")
            stdout.flush()
            continue
        out = handle(msg) if isinstance(msg, dict) else _reply(None, error={"code": -32600, "message": "Invalid request"})
        if out is not None:
            stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
            stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(serve())
