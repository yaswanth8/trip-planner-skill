#!/usr/bin/env python3
"""Trip helper: skeleton, checks, budget, summary and fare/rate watches for one trip document.

Usage:
  trip.py new --name "Lisbon" --dest "Lisbon, Portugal" --start 2027-04-10 --end 2027-04-13 \
              [--travelers 2] [--currency USD] [--budget 2500] [--base Lisbon]
      -> a trip document with one empty day per date (JSON on stdout)
  trip.py check   trip.json [--today YYYY-MM-DD]   -> {"warnings": [...], "todo": [...]}
  trip.py budget  trip.json [--json]               -> budget table by category (markdown or JSON)
  trip.py summary trip.json [--today YYYY-MM-DD]   -> short markdown overview: dates, budget, to-dos
  trip.py price   trip.json --label "SFO-LIS" --price 642 [--url URL] [--store NAME] [--now ISO]
      -> records a new fare/rate reading on that watch and prints {"event", "message", "doc"}

Conventions (the same ones SKILL.md describes):
  - day item "cost" is per person; it is multiplied by travelers.
  - stays[].cost and transport[].cost are totals for the whole party.
  - costs[] are other totals (food, getting around, insurance, visas); "perPerson": true multiplies.
  - status of a cost: "estimate" | "quoted" | "paid". stays/transport use "booked": true/false.
Only the standard library. Never fails on a missing optional field.
"""
import argparse
import json
import math
import re
import sys
from datetime import date, datetime, timedelta, timezone

CATS = ["Flights", "Lodging", "Food", "Getting around", "Activities", "Other"]
ALIAS = {"local transport": "Getting around", "transport": "Getting around", "transit": "Getting around",
         "hotel": "Lodging", "hotels": "Lodging", "stay": "Lodging", "flight": "Flights", "dining": "Food",
         "meals": "Food", "tours": "Activities", "sightseeing": "Activities"}
SYM = {"USD": "$", "EUR": "€", "GBP": "£", "INR": "₹", "JPY": "¥", "CAD": "CA$", "AUD": "A$"}


def d(s):
    return date.fromisoformat(str(s)[:10])


def money(x, cur):
    s = SYM.get(cur, "")
    if cur in ("JPY", "INR") and abs(x) >= 1000:
        body = f"{x:,.0f}"
    else:
        body = f"{x:,.2f}" if x != int(x) else f"{x:,.0f}"
    return f"{s}{body}" if s else f"{body} {cur}"


def nights(t):
    return max(0, (d(t["end"]) - d(t["start"])).days)


def minutes(hhmm):
    m = re.match(r"^(\d{1,2}):(\d{2})$", str(hhmm or ""))
    return int(m.group(1)) * 60 + int(m.group(2)) if m else None


# ---------- new ----------

def cmd_new(a):
    s, e = d(a.start), d(a.end)
    if e < s:
        sys.exit("end is before start")
    days = []
    n = (e - s).days
    for i in range(n + 1):
        title = "Arrive" if i == 0 else ("Depart" if i == n else "")
        days.append({"date": (s + timedelta(days=i)).isoformat(), "title": title, "base": a.base or "", "items": []})
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
    doc = {
        "name": a.name, "destination": a.dest, "start": s.isoformat(), "end": e.isoformat(),
        "travelers": a.travelers, "currency": a.currency.upper(), "budget": a.budget,
        "status": "planning", "days": days, "stays": [], "transport": [], "costs": [],
        "packing": [], "watches": [], "notes": "", "created": now, "updated": now,
    }
    print(json.dumps(doc, indent=1, ensure_ascii=False))


# ---------- budget ----------

def budget(t):
    trav = int(t.get("travelers") or 1)
    cur = t.get("currency") or "USD"
    rows = {c: {"category": c, "total": 0.0, "paid": 0.0} for c in CATS}

    def add(cat, amt, paid):
        cat = cat if cat in rows else ALIAS.get(str(cat).lower(), "Other")
        rows[cat]["total"] += amt
        if paid:
            rows[cat]["paid"] += amt

    for x in t.get("transport", []):
        cat = "Flights" if (x.get("kind") or "flight") == "flight" else "Getting around"
        add(cat, float(x.get("cost") or 0), bool(x.get("booked")))
    for x in t.get("stays", []):
        add("Lodging", float(x.get("cost") or 0), bool(x.get("booked")))
    for day in t.get("days", []):
        for it in day.get("items", []):
            c = float(it.get("cost") or 0) * trav
            if c:
                add(it.get("category") or ("Food" if it.get("kind") == "food" else "Activities"), c, bool(it.get("booked")))
    for x in t.get("costs", []):
        amt = float(x.get("amount") or 0) * (trav if x.get("perPerson") else 1)
        add(x.get("category") or "Other", amt, x.get("status") == "paid")

    total = round(sum(r["total"] for r in rows.values()), 2)
    paid = round(sum(r["paid"] for r in rows.values()), 2)
    b = t.get("budget")
    n = nights(t)
    out = {
        "currency": cur, "travelers": trav, "nights": n, "total": total, "paid": paid,
        "pending": round(total - paid, 2), "budget": b,
        "left": round(b - total, 2) if b else None,
        "used_pct": round(total / b * 100) if b else None,
        "per_person": round(total / trav, 2),
        "per_day": round(total / max(1, n + 1), 2),
        "categories": [dict(r, total=round(r["total"], 2), paid=round(r["paid"], 2),
                            share=round(r["total"] / total * 100) if total else 0)
                       for r in rows.values() if r["total"]],
    }
    return out


def budget_md(b):
    cur = b["currency"]
    lines = ["| Category | Total | Paid / booked | Share |", "|---|---|---|---|"]
    for r in sorted(b["categories"], key=lambda r: -r["total"]):
        lines.append(f"| {r['category']} | {money(r['total'], cur)} | {money(r['paid'], cur)} | {r['share']}% |")
    lines.append(f"| **Total** | **{money(b['total'], cur)}** | {money(b['paid'], cur)} | |")
    head = f"Trip cost: {money(b['total'], cur)} ({money(b['per_person'], cur)} per person, {money(b['per_day'], cur)} a day)"
    if b["budget"]:
        if b["left"] >= 0:
            head += f", {money(b['left'], cur)} left of your {money(b['budget'], cur)} budget ({b['used_pct']}% used)."
        else:
            head += f", over your {money(b['budget'], cur)} budget by {money(-b['left'], cur)}."
    else:
        head += "."
    return head + "\n\n" + "\n".join(lines)


# ---------- check ----------

def check(t, today):
    w, todo = [], []
    s, e = d(t["start"]), d(t["end"])
    want = [(s + timedelta(days=i)).isoformat() for i in range((e - s).days + 1)]
    have = [x.get("date") for x in t.get("days", [])]
    for x in have:
        if x not in want:
            w.append(f"Day {x} is outside the trip dates ({t['start']} to {t['end']}).")
    for x in want:
        if x not in have:
            w.append(f"No plan for {x}.")
    if have != sorted(have):
        w.append("Days are out of order.")
    style = (t.get("style") or "").lower()
    cap = 3 if style == "relaxed" else 4
    for i, day in enumerate(t.get("days", [])):
        items = day.get("items", [])
        timed = sorted([(minutes(x.get("time")), int(x.get("dur") or 60), x.get("what", "?")) for x in items if minutes(x.get("time")) is not None])
        for (a0, ad, an), (b0, _, bn) in zip(timed, timed[1:]):
            if a0 + ad > b0:
                w.append(f"{day['date']}: '{an}' runs into '{bn}'.")
        busy = sum(int(x.get("dur") or 0) for x in items if x.get("kind") not in ("food", "rest"))
        anchors = [x for x in items if x.get("kind") not in ("food", "rest", "transit")]
        edge = day.get("date") in (t["start"], t["end"])
        if edge and len(anchors) > 2:
            w.append(f"{day['date']} is a travel day but has {len(anchors)} activities; keep it to 1 or 2.")
        elif len(anchors) > cap:
            w.append(f"{day['date']} has {len(anchors)} activities; {cap} is a comfortable most.")
        if busy > 9 * 60:
            w.append(f"{day['date']} is packed: {busy // 60}h of activities.")
        for x in items:
            if x.get("needsBooking") and not x.get("booked"):
                todo.append(f"Book {x.get('what')} ({day['date']}).")
    # lodging: every night start..end-1 needs exactly one stay
    stays = t.get("stays", [])
    covered = {}
    for st in stays:
        try:
            a, b = d(st["checkin"]), d(st["checkout"])
        except (KeyError, ValueError):
            w.append(f"Stay '{st.get('name', '?')}' has no check-in/check-out dates.")
            continue
        n = a
        while n < b:
            covered.setdefault(n.isoformat(), []).append(st.get("name", "?"))
            n += timedelta(days=1)
        if not st.get("booked"):
            todo.append(f"Book {st.get('name', 'a place to stay')} ({st['checkin']} to {st['checkout']}).")
    gaps = [x for x in want[:-1] if x not in covered]
    if stays or nights(t):
        for g in gaps:
            w.append(f"No place to stay on the night of {g}.")
    for k, v in sorted(covered.items()):
        if len(v) > 1:
            w.append(f"Two stays overlap on the night of {k}: {', '.join(v)}.")
    # ending somewhere other than where you started: is there a way back to the flight home?
    ds = t.get("days", [])
    first_base, last_base = (ds[0].get("base") if ds else ""), (ds[-1].get("base") if ds else "")
    tr = t.get("transport", [])
    home_flight = any((x.get("kind") or "flight") == "flight" and str(x.get("date", ""))[:10] == t["end"] for x in tr) or \
        any((x.get("kind") or "flight") == "flight" and ("⇄" in str(x.get("label", "")) or "round" in str(x.get("label", "")).lower()) for x in tr)
    if first_base and last_base and first_base != last_base and home_flight:
        moved = any((x.get("kind") or "flight") != "flight" and str(x.get("date", ""))[:10] >= ds[-2]["date"] for x in tr) if len(ds) > 1 else False
        transit_last = any(i.get("kind") == "transit" for i in ds[-1].get("items", []))
        if not (moved or transit_last):
            w.append(f"The trip ends in {last_base} but started in {first_base}: if the flight home leaves from {first_base}, add the trip back ({t['end']}) to the plan and budget.")
    if not any((x.get("kind") or "flight") == "flight" for x in t.get("transport", [])) and t.get("needsFlights"):
        todo.append("Find flights.")
    for x in t.get("transport", []):
        if not x.get("booked"):
            todo.append(f"Book {x.get('label') or x.get('kind', 'transport')} ({x.get('date', '?')}).")
    b = budget(t)
    if b["budget"] and b["left"] is not None and b["left"] < 0:
        w.append(f"Over budget by {money(-b['left'], b['currency'])}.")
    days_left = (s - today).days
    if 0 <= days_left <= 30 and todo:
        w.append(f"The trip starts in {days_left} days and {len(todo)} thing(s) are not booked yet.")
    if t.get("packing") and 0 <= days_left <= 3:
        left = [p["item"] for p in t["packing"] if not p.get("packed")]
        if left:
            todo.append(f"Pack {len(left)} item(s): {', '.join(left[:6])}{'…' if len(left) > 6 else ''}.")
    return {"days_until": days_left, "warnings": w, "todo": todo}


# ---------- summary ----------

def summary(t, today):
    c = check(t, today)
    b = budget(t)
    s, e = d(t["start"]), d(t["end"])
    when = f"{s:%b} {s.day}–{e.day}, {e.year}" if s.month == e.month else f"{s:%b} {s.day} – {e:%b} {e.day}, {e.year}"
    n = nights(t)
    head = f"**{t.get('name') or t.get('destination')}**, {when} ({n} night{'s' if n != 1 else ''}, {b['travelers']} traveler{'s' if b['travelers'] != 1 else ''})."
    if c["days_until"] > 0:
        head += f" Starts in {c['days_until']} days."
    out = [head, "", budget_md(b)]
    if c["todo"]:
        out += ["", "**Still to do:** " + " ".join(c["todo"])]
    if c["warnings"]:
        out += ["", "**Check:** " + " ".join(c["warnings"])]
    return "\n".join(out)


# ---------- price ----------

def price(t, label, p, url, store, now):
    ws = t.setdefault("watches", [])
    w = next((x for x in ws if x.get("label") == label), None)
    if w is None:
        w = {"label": label, "kind": "flight", "target": None, "history": []}
        ws.append(w)
    prev_low = w.get("lowest")
    w.setdefault("history", []).append({"t": now, "p": p, "s": store or w.get("store")})
    w["history"] = w["history"][-60:]
    w.update({"price": p, "lastChecked": now})
    if url:
        w["url"] = url
    if store:
        w["store"] = store
    cur = t.get("currency") or "USD"
    target = w.get("target")
    if prev_low is None:
        w["lowest"] = p
        ev, msg = "first", f"{label}: {money(p, cur)} today. Watching for drops."
    elif target is not None and p <= target and (w.get("alerted") is None or p < w["alerted"]):
        w["lowest"] = min(prev_low, p)
        w["alerted"] = p
        ev, msg = "hit", f"{label} is {money(p, cur)}, at or under your {money(target, cur)} target."
    elif p <= prev_low * 0.95 or (prev_low - p) >= 25:
        w["lowest"] = p
        ev, msg = "drop", f"{label} dropped to {money(p, cur)} (was {money(prev_low, cur)} lowest)."
    else:
        w["lowest"] = min(prev_low, p)
        ev = "up" if p > (w["history"][-2]["p"] if len(w["history"]) > 1 else p) else "same"
        msg = f"{label}: {money(p, cur)} ({'up' if ev == 'up' else 'no real change'}; lowest {money(w['lowest'], cur)})."
    t["updated"] = now
    return {"event": ev, "message": msg, "doc": t}


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("new")
    n.add_argument("--name", required=True)
    n.add_argument("--dest", required=True)
    n.add_argument("--start", required=True)
    n.add_argument("--end", required=True)
    n.add_argument("--travelers", type=int, default=1)
    n.add_argument("--currency", default="USD")
    n.add_argument("--budget", type=float)
    n.add_argument("--base")
    for name in ("check", "budget", "summary", "price"):
        p = sub.add_parser(name)
        p.add_argument("trip")
        p.add_argument("--today")
        p.add_argument("--json", action="store_true")
        if name == "price":
            p.add_argument("--label", required=True)
            p.add_argument("--price", type=float, required=True)
            p.add_argument("--url")
            p.add_argument("--store")
            p.add_argument("--now")
    a = ap.parse_args()
    if a.cmd == "new":
        return cmd_new(a)
    t = json.load(sys.stdin if a.trip == "-" else open(a.trip, encoding="utf-8"))
    today = d(a.today) if a.today else date.today()
    if a.cmd == "check":
        print(json.dumps(check(t, today), indent=1, ensure_ascii=False))
    elif a.cmd == "budget":
        b = budget(t)
        print(json.dumps(b, indent=1) if a.json else budget_md(b))
    elif a.cmd == "summary":
        print(summary(t, today))
    elif a.cmd == "price":
        now = a.now or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        print(json.dumps(price(t, a.label, a.price, a.url, a.store, now), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
