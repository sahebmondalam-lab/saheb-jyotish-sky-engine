# Saheb Jyotish Sky Engine - Copyright (c) Saheb Mondal
# Licensed under CC BY-NC-SA 4.0 (see LICENSE and NOTICE). Credit to "Saheb Mondal" must be kept.
"""Readable (English / Bengali / Hindi) text for Rashifal, Muhurta, Yogini dasha, Bhava Chalit and Arudha padas."""
from __future__ import annotations

from typing import Dict

from . import astro as A
from .report_calendar import T


def _t(d: Dict[str, str]) -> str:
    return T(d["en"], d["bn"], d["hi"])


def _hm(iso: str) -> str:
    return iso[11:16]


def _stars(n: int) -> str:
    return "*" * n + "." * (5 - n)


def yogini_block(o, y: Dict) -> None:
    from .report import _title
    _title(o, "Yogini dasha", "যোগিনী দশা", "योगिनी दशा")
    b = y["balance_at_birth"]
    o.add(f"Birth yogini: {_t(b['yogini'])} ({_t(b['planet'])}), {b['years_left']} years left at birth", f"জন্মের যোগিনী: {_t(b['yogini'])} ({_t(b['planet'])}), জন্মে বাকি {b['years_left']} বছর",
          f"जन्म की योगिनी: {_t(b['yogini'])} ({_t(b['planet'])}), जन्म पर शेष {b['years_left']} वर्ष")
    cur = y.get("current")
    if cur:
        m, a = cur["mahadasha"], cur["antardasha"]
        o.add(f"Now: {_t(m['yogini'])} dasha ({m['start']} to {m['end']}); antardasha {_t(a['yogini'])} ({a['start']} to {a['end']})",
              f"এখন: {_t(m['yogini'])} দশা ({m['start']} থেকে {m['end']}); অন্তর্দশা {_t(a['yogini'])} ({a['start']} থেকে {a['end']})",
              f"अभी: {_t(m['yogini'])} दशा ({m['start']} से {m['end']}); अंतर्दशा {_t(a['yogini'])} ({a['start']} से {a['end']})")
        mm = m["meaning"]
        o.add("  " + mm["en"], "  " + mm["bn"], "  " + mm["hi"])
    for p in y["mahadashas"][:8]:
        o.add(f"  {_t(p['yogini'])} ({_t(p['planet'])}, {p['years']}y): {p['start']} - {p['end']}", f"  {_t(p['yogini'])} ({_t(p['planet'])}, {p['years']} বছর): {p['start']} - {p['end']}",
              f"  {_t(p['yogini'])} ({_t(p['planet'])}, {p['years']} वर्ष): {p['start']} - {p['end']}")
    o.add("(Traditional 36-year cycle; belief, not science.)", "(ঐতিহ্যগত ৩৬ বছরের চক্র; বিশ্বাস, বিজ্ঞান নয়।)", "(पारंपरिक 36 वर्ष का चक्र; मान्यता, विज्ञान नहीं।)")


def bhava_block(o, b: Dict) -> None:
    from .report import _title
    _title(o, "Bhava Chalit (Sripati houses) and Arudha padas", "ভাব চলিত (শ্রীপতি) ও আরূঢ় পদ", "भाव चलित (श्रीपति) व आरूढ़ पद")
    sh = [p for p in b["bhava_chalit"]["planets"] if p["shifted"]]
    if sh:
        for p in sh:
            o.add(f"{_t(p)} moves from house {p['rashi_house']} (rashi) to house {p['chalit_house']} (chalit)", f"{_t(p)} রাশি-ভাব {p['rashi_house']} থেকে চলিত-ভাব {p['chalit_house']}-এ সরে যায়",
                  f"{_t(p)} राशि-भाव {p['rashi_house']} से चलित-भाव {p['chalit_house']} में जाता है")
    else:
        o.add("No planet changes house in the Chalit chart.", "চলিত কুণ্ডলিতে কোনো গ্রহের ভাব বদলায় না।", "चलित कुंडली में किसी ग्रह का भाव नहीं बदलता।")
    for a in b["arudha_padas"]["padas"]:
        if a["key"] in ("AL", "A7", "A10", "UL"):
            mm = a["meaning"]
            o.add(f"{a['key']}: {_t(a['sign'])} - {mm['en']}", f"{a['key']}: {_t(a['sign'])} - {mm['bn']}", f"{a['key']}: {_t(a['sign'])} - {mm['hi']}")
    o.add("(Jaimini Arudha with a simplified lord rule for Scorpio/Aquarius; all 12 padas are in the JSON.)",
          "(জৈমিনি আরূঢ়; বৃশ্চিক/কুম্ভে সরল অধিপতি নিয়ম; ১২টি পদই JSON-এ আছে।)", "(जैमिनी आरूढ़; वृश्चिक/कुंभ में सरल स्वामी नियम; सभी 12 पद JSON में हैं।)")


def render_muhurta(m: Dict, lang: str) -> str:
    from .report import Out, _title
    o = Out(lang)
    _title(o, f"Muhurta of {m['date']}", f"মুহূর্ত: {m['date']}", f"मुहूर्त: {m['date']}")
    for w in m.get("warnings", []):
        o.add("* " + w, "* " + w, "* " + w)
    mo = m["moon_at_sunrise"]
    o.add(f"Moon at sunrise: {_t(mo['nakshatra'])}" + ("  | PANCHAK" if mo["panchak"] else "") + ("  | GANDMOOL nakshatra" if mo["gandmool"] else ""),
          f"সূর্যোদয়ে চন্দ্র: {_t(mo['nakshatra'])}" + ("  | পঞ্চক" if mo["panchak"] else "") + ("  | গণ্ডমূল নক্ষত্র" if mo["gandmool"] else ""),
          f"सूर्योदय पर चंद्र: {_t(mo['nakshatra'])}" + ("  | पंचक" if mo["panchak"] else "") + ("  | गण्डमूल नक्षत्र" if mo["gandmool"] else ""))
    for key, en, bn, hi in (("day", "Choghadiya - day", "চৌঘড়িয়া - দিন", "चौघड़िया - दिन"), ("night", "Choghadiya - night", "চৌঘড়িয়া - রাত", "चौघड़िया - रात")):
        o.add(en + ":", bn + ":", hi + ":")
        for s in m["choghadiya"][key]:
            o.add(f"  {_hm(s['from'])}-{_hm(s['to'])}  {_t(s['name'])}: {s['quality_text']['en']}", f"  {_hm(s['from'])}-{_hm(s['to'])}  {_t(s['name'])}: {s['quality_text']['bn']}",
                  f"  {_hm(s['from'])}-{_hm(s['to'])}  {_t(s['name'])}: {s['quality_text']['hi']}")
    o.add("Hora:", "হোরা:", "होरा:")
    for h in m["hora"]:
        o.add(f"  {_hm(h['from'])}-{_hm(h['to'])}  {_t(h['planet'])}", f"  {_hm(h['from'])}-{_hm(h['to'])}  {_t(h['planet'])}", f"  {_hm(h['from'])}-{_hm(h['to'])}  {_t(h['planet'])}")
    rn = m.get("running_now")
    if rn:
        o.add(f"Running now: {_t(rn['choghadiya']['name'])} ({rn['choghadiya']['quality_text']['en']})", f"এখন চলছে: {_t(rn['choghadiya']['name'])} ({rn['choghadiya']['quality_text']['bn']})",
              f"अभी चल रहा: {_t(rn['choghadiya']['name'])} ({rn['choghadiya']['quality_text']['hi']})")
    o.add("(Times are local. Traditional timing aids, not science.)", "(সময় স্থানীয়। ঐতিহ্যগত সময়-নির্দেশিকা, বিজ্ঞান নয়।)", "(समय स्थानीय। पारंपरिक समय-संकेत, विज्ञान नहीं।)")
    return o.text()


def render_rashifal(r: Dict, lang: str) -> str:
    from .report import Out, _title
    o = Out(lang)
    ttl = {"day": ("Rashifal (daily)", "রাশিফল (দৈনিক)", "राशिफल (दैनिक)"), "week": ("Rashifal (7 days)", "রাশিফল (সাপ্তাহিক)", "राशिफल (साप्ताहिक)"),
           "month": ("Rashifal (30 days)", "রাশিফল (মাসিক)", "राशिफल (मासिक)")}[r["period"]]
    _title(o, f"{ttl[0]} from {r['from']}", f"{ttl[1]} - {r['from']} থেকে", f"{ttl[2]} - {r['from']} से")
    for w in r.get("warnings", []):
        o.add("* " + w, "* " + w, "* " + w)
    for s in r["signs"]:
        sg = s["sign"]
        o.add(f"{_t(sg)}  {_stars(round(s['average_stars']))}  (avg {s['average_stars']})", f"{_t(sg)}  {_stars(round(s['average_stars']))}  (গড় {s['average_stars']})",
              f"{_t(sg)}  {_stars(round(s['average_stars']))}  (औसत {s['average_stars']})")
        days = s["days"]
        if len(days) == 1:
            d = days[0]
            th = d["moon_theme"]
            o.add(f"  Moon in your {d['moon_house']}th house: focus on {th['en']}", f"  চন্দ্র আপনার {d['moon_house']} নম্বর ঘরে: মনোযোগ {th['bn']}", f"  चंद्र आपके {d['moon_house']}वें भाव में: ध्यान {th['hi']}")
            if d["chandrashtama"]:
                o.add("  Chandrashtama: traditionally a day for caution.", "  চন্দ্রাষ্টম: ঐতিহ্যগতভাবে সাবধান থাকার দিন।", "  चंद्राष्टम: परंपरा में सावधानी का दिन।")
            if d.get("tara_bala"):
                tb = d["tara_bala"]
                o.add(f"  Tara Bala: {_t(tb['tara'])} ({'favourable' if tb['favourable'] else 'unfavourable'})", f"  তারা বল: {_t(tb['tara'])} ({'শুভ' if tb['favourable'] else 'অশুভ'})",
                      f"  तारा बल: {_t(tb['tara'])} ({'शुभ' if tb['favourable'] else 'अशुभ'})")
            if d["favourable_planets"]:
                o.add("  Supportive: " + ", ".join(_t(p) for p in d["favourable_planets"]), "  সহায়ক: " + ", ".join(_t(p) for p in d["favourable_planets"]),
                      "  सहायक: " + ", ".join(_t(p) for p in d["favourable_planets"]))
            if d["unfavourable_planets"]:
                o.add("  Testing: " + ", ".join(_t(p) for p in d["unfavourable_planets"]), "  পরীক্ষামূলক: " + ", ".join(_t(p) for p in d["unfavourable_planets"]),
                      "  चुनौतीपूर्ण: " + ", ".join(_t(p) for p in d["unfavourable_planets"]))
        else:
            o.add("  " + " ".join(f"{d['date'][5:]}:{d['stars']}" for d in days), "  " + " ".join(f"{d['date'][5:]}:{d['stars']}" for d in days), "  " + " ".join(f"{d['date'][5:]}:{d['stars']}" for d in days))
            o.add("  Best days: " + ", ".join(s["best_days"]) + "  |  Careful: " + ", ".join(s["careful_days"]), "  ভালো দিন: " + ", ".join(s["best_days"]) + "  |  সাবধান: " + ", ".join(s["careful_days"]),
                  "  अच्छे दिन: " + ", ".join(s["best_days"]) + "  |  सावधान: " + ", ".join(s["careful_days"]))
        lk = s["lucky"]
        o.add(f"  Lucky colour {lk['colour']['en']}, number {lk['number']}", f"  শুভ রঙ {lk['colour']['bn']}, সংখ্যা {lk['number']}", f"  शुभ रंग {lk['colour']['hi']}, अंक {lk['number']}")
    o.add("(Gochar rules from the Moon sign; a traditional belief, not science. Stars are a simple weighted count.)", "(চন্দ্ররাশি থেকে গোচর নিয়ম; ঐতিহ্যগত বিশ্বাস, বিজ্ঞান নয়। তারা = সরল ওজনযুক্ত গণনা।)",
          "(चंद्र राशि से गोचर नियम; पारंपरिक मान्यता, विज्ञान नहीं। सितारे = सरल भारित गणना।)")
    return o.text()
