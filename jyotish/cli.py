# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""Command line: python -m jyotish kundli|panchang|sky|places|mcp ..."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date

from . import api
from .report import LANGS


def _add_place_args(p: argparse.ArgumentParser, ayanamsa: bool = True) -> None:
    p.add_argument("--place", help="built-in place name, e.g. kolkata, dhaka, delhi (see: jyotish places)")
    p.add_argument("--lat", type=float, help="latitude, north positive")
    p.add_argument("--lon", type=float, help="longitude, EAST positive")
    p.add_argument("--tz", help="IANA timezone (Asia/Kolkata) or offset (+05:30)")
    p.add_argument("--calendar", choices=["auto", "julian", "gregorian"], default="auto",
                   help="how to read the date: auto = Julian before 15 Oct 1582, Gregorian after (default)")
    p.add_argument("--lang", choices=LANGS, default="both",
                   help="en | bn | hi | both (en+bn, default) | all (en+bn+hi)")
    p.add_argument("--json", action="store_true", help="machine-readable JSON (for programs and AI assistants)")
    if ayanamsa:
        p.add_argument("--ayanamsa", default=None, metavar="NAME",
                       help="lahiri (default) | krishnamurti (kp) | raman | fagan_bradley; env JYOTISH_AYANAMSA also works")


def _dump(obj) -> None:
    json.dump(obj, sys.stdout, ensure_ascii=False, indent=2)
    sys.stdout.write("\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(
        prog="jyotish",
        description="Saheb Jyotish Sky Engine / সাহেব জ্যোতিষ স্কাই ইঞ্জিন / साहेब ज्योतिष स्काई इंजन "
                    "- created by Saheb Mondal (CC BY-NC-SA 4.0)")
    sub = ap.add_subparsers(dest="cmd")

    k = sub.add_parser("kundli", help="birth chart + panchang + dasha + forecast")
    k.add_argument("--date", required=True, help="birth date, any common form: 1992-01-27, 27/01/1992, '27 Jan 1992', Bengali/Hindi digits")
    k.add_argument("--time", default=None, help="birth time, any common form: 14:30, '2:30 PM', 'রাত ১০:৩০'; leave out if unknown")
    k.add_argument("--name", default="")
    k.add_argument("--years", type=float, default=5.0, help="forecast window in years (default 5, 0 = none)")
    k.add_argument("--now", help="pretend 'today' is this ISO date/time (UTC), for reproducible output")
    _add_place_args(k)

    p = sub.add_parser("panchang", help="panchang for a day")
    p.add_argument("--date", default=date.today().isoformat(), help="YYYY-MM-DD (default today)")
    _add_place_args(p)

    s = sub.add_parser("sky", help="the sky at one moment: all planets, nakshatra, moon phase, panchang")
    s.add_argument("--date", help="YYYY-MM-DD (default today)")
    s.add_argument("--time", help="HH:MM local (default now; 12:00 if only --date is given)")
    _add_place_args(s)

    dy = sub.add_parser("day", help="events of one day: moon-phase moments, sankranti/sign changes, retrograde turns, tithi/nakshatra/yoga timeline")
    dy.add_argument("--date", default=date.today().isoformat(), help="YYYY-MM-DD (default today)")
    _add_place_args(dy)

    ag = sub.add_parser("age", help="age between a birth date and another date (default today); old dates are read as Julian before 1582")
    ag.add_argument("--birth", required=True, help="birth date, any common form, any year 1-9999")
    ag.add_argument("--on", default=None, help="the other date (default today), e.g. the date of death")
    ag.add_argument("--calendar", choices=["auto", "julian", "gregorian"], default="auto")
    ag.add_argument("--lang", choices=LANGS, default="both")
    ag.add_argument("--json", action="store_true")

    hc = sub.add_parser("calendar", help="Hindu calendar of a day: lunar month (adhika), paksha, tithi, Vikram/Shaka/Kali, samvatsara, ritu, Bengali/Tamil/Malayalam/Odia/National dates, festivals")
    hc.add_argument("--date", default=date.today().isoformat(), help="date, any common form (default today)")
    _add_place_args(hc, ayanamsa=False)

    fe = sub.add_parser("festivals", help="Hindu festivals, Ekadashi, Purnima, Amavasya and Sankranti dates of a year")
    fe.add_argument("--year", type=int, default=date.today().year)
    _add_place_args(fe, ayanamsa=False)

    ec = sub.add_parser("eclipses", help="solar and lunar eclipses: a whole year (--year) or the next ones after a date (default today); with a place, also whether visible there")
    ec.add_argument("--year", type=int, default=None)
    ec.add_argument("--date", default=None, help="list the eclipses after this date (default today)")
    ec.add_argument("--count", type=int, default=4)
    ec.add_argument("--kind", choices=["solar", "lunar"], default=None)
    _add_place_args(ec)

    sb = sub.add_parser("shadbala", help="Shadbala: six-fold strength of the seven planets for a birth time and place")
    sb.add_argument("--date", required=True)
    sb.add_argument("--time", required=True)
    sb.add_argument("--name", default="")
    _add_place_args(sb)

    rf = sub.add_parser("rashifal", help="rashifal (Gochar horoscope) for a day/week/month: for a Moon sign (--sign), for a birth chart (--birth-date ...), or all 12 signs")
    rf.add_argument("--sign", default=None, help="Moon sign: 1-12, Mesha..Meena or Aries..Pisces (Bengali names also work)")
    rf.add_argument("--period", choices=["day", "week", "month"], default="day")
    rf.add_argument("--date", default=None, help="first day (default today)")
    rf.add_argument("--birth-date", default=None)
    rf.add_argument("--birth-time", default=None)
    rf.add_argument("--birth-place", default=None)
    rf.add_argument("--birth-lat", type=float, default=None)
    rf.add_argument("--birth-lon", type=float, default=None)
    rf.add_argument("--birth-tz", default=None)
    _add_place_args(rf)

    mu = sub.add_parser("muhurta", help="Choghadiya, Hora, Panchak and Gandmool of a day for a place")
    mu.add_argument("--date", default=None, help="date (default today)")
    _add_place_args(mu)

    gm = sub.add_parser("match", help="kundli matching: Ashtakoota Guna Milan (36 points) + Manglik for two people (--date1/--time1/--place1 ... --date2 ...)")
    for n in ("1", "2"):
        gm.add_argument(f"--date{n}", required=True)
        gm.add_argument(f"--time{n}", default=None)
        gm.add_argument(f"--name{n}", default="")
        gm.add_argument(f"--place{n}")
        gm.add_argument(f"--lat{n}", type=float)
        gm.add_argument(f"--lon{n}", type=float)
        gm.add_argument(f"--tz{n}")
    gm.add_argument("--person1-is", choices=["groom", "bride"], default="groom", help="role of person 1 (default groom; Varna/Vashya/Yoni/Gana/Tara depend on it)")
    gm.add_argument("--calendar", choices=["auto", "julian", "gregorian"], default="auto")
    gm.add_argument("--lang", choices=LANGS, default="both")
    gm.add_argument("--json", action="store_true")

    sub.add_parser("places", help="list built-in places (JSON)")
    sub.add_parser("mcp", help="run as an MCP server over stdio, so AI apps can use this engine as a tool")

    args = ap.parse_args(argv)
    if args.cmd is None:
        ap.print_help()
        return 2
    try:
        import os
        from . import astro
        astro.set_ayanamsa("lahiri" if args.cmd in ("calendar", "festivals") else
                           (getattr(args, "ayanamsa", None) or os.environ.get("JYOTISH_AYANAMSA") or "lahiri"))
        if args.cmd == "places":
            _dump(api.places())
            return 0
        if args.cmd == "mcp":
            from .mcp_server import serve
            return serve()
        if args.cmd == "match":
            pa = dict(date=args.date1, time=args.time1, name=args.name1, place=args.place1, lat=args.lat1, lon=args.lon1, tz=args.tz1)
            pb = dict(date=args.date2, time=args.time2, name=args.name2, place=args.place2, lat=args.lat2, lon=args.lon2, tz=args.tz2)
            if args.json:
                _dump(api.guna_milan(pa, pb, args.person1_is, args.calendar))
            else:
                sys.stdout.write(api.report("guna_milan", args.lang, person_a=pa, person_b=pb, a_role=args.person1_is, calendar=args.calendar))
            return 0
        place = dict(place=getattr(args, "place", None), lat=getattr(args, "lat", None), lon=getattr(args, "lon", None),
                     tz=getattr(args, "tz", None), calendar=getattr(args, "calendar", "auto"))
        if args.cmd == "panchang":
            if args.json:
                _dump(api.panchang(args.date, **place))
            else:
                sys.stdout.write(api.report("panchang", args.lang, date=args.date, **place))
            return 0
        if args.cmd == "rashifal":
            kw = dict(sign=args.sign, period=args.period, date=args.date, birth_date=args.birth_date, birth_time=args.birth_time, birth_place=args.birth_place,
                      birth_lat=args.birth_lat, birth_lon=args.birth_lon, birth_tz=args.birth_tz)
            kw = {**kw, **{k: v for k, v in place.items()}}
            if args.json:
                _dump(api.rashifal(**kw))
            else:
                sys.stdout.write(api.report("rashifal", args.lang, **kw))
            return 0
        if args.cmd == "muhurta":
            if args.json:
                _dump(api.muhurta(args.date, **place))
            else:
                sys.stdout.write(api.report("muhurta", args.lang, date=args.date, **place))
            return 0
        if args.cmd == "eclipses":
            if args.json:
                _dump(api.eclipses(args.year, args.date, args.count, args.kind, **place))
            else:
                sys.stdout.write(api.report("eclipses", args.lang, year=args.year, date=args.date, count=args.count, ecl_kind=args.kind, **place))
            return 0
        if args.cmd == "shadbala":
            if args.json:
                _dump(api.shadbala(args.date, args.time, name=args.name, **place))
            else:
                sys.stdout.write(api.report("shadbala", args.lang, date=args.date, time=args.time, name=args.name, **place))
            return 0
        if args.cmd == "calendar":
            if args.json:
                _dump(api.hindu_calendar(args.date, **place))
            else:
                sys.stdout.write(api.report("calendar", args.lang, date=args.date, **place))
            return 0
        if args.cmd == "festivals":
            if args.json:
                _dump(api.festivals(args.year, **place))
            else:
                sys.stdout.write(api.report("festivals", args.lang, year=args.year, **place))
            return 0
        if args.cmd == "age":
            if args.json:
                _dump(api.age(args.birth, args.on, args.calendar))
            else:
                sys.stdout.write(api.report("age", args.lang, date=args.birth, on=args.on, calendar=args.calendar))
            return 0
        if args.cmd == "day":
            if args.json:
                _dump(api.day_events(args.date, **place))
            else:
                sys.stdout.write(api.report("day", args.lang, date=args.date, **place))
            return 0
        if args.cmd == "sky":
            if args.json:
                _dump(api.sky(args.date, args.time, **place))
            else:
                sys.stdout.write(api.report("sky", args.lang, date=args.date, time=args.time, **place))
            return 0
        if args.json:
            _dump(api.kundli(args.date, args.time, name=args.name, years=args.years, now=args.now, **place))
        else:
            sys.stdout.write(api.report("kundli", args.lang, date=args.date, time=args.time, name=args.name,
                                        years=args.years, now=args.now, **place))
        return 0
    except ValueError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
