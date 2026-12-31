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
  trip.py settle  trip.json [--json]               -> group expenses: who paid, each share, who pays whom
  trip.py today   trip.json [--today YYYY-MM-DD] [--at HH:MM]
      -> the day on one screen: what's next, rides, tonight's bed, what tomorrow needs
  trip.py countdown trip.json [--today YYYY-MM-DD] -> what to book or do by which date, from what is still open
  trip.py spent   trip.json [--today YYYY-MM-DD]   -> money spent on the trip vs the budget, and what's left per day
  trip.py ics     trip.json --out trip.ics         -> itinerary as calendar events (timed items, stays, transport)

Group expenses: t["people"] = ["Ana", "Ben", "Cy"]; t["expenses"] = [{"what": "Dinner", "amount": 90,
  "paidBy": "Ana", "split": ["Ana", "Ben"]}] (no split = everyone; "shares": {"Ana": 2, "Ben": 1} for uneven).
  Paid in another currency: "currency": "JPY" on the expense and t["rates"] = {"JPY": 0.0064}
  (what 1 unit is worth in the trip currency). No rate = left out and reported, never guessed.
  "category" on an expense is used by spent. Put money spent on the trip here and booked things in stays/transport,
  so nothing counts twice. transport "arrive": "2027-04-11T09:00" on a red-eye covers that night's bed.
  Day item "bookAhead": days before the trip to book it (default 21).
Documents: t["documents"] = [{"who": "Ana", "type": "passport", "expires": "2027-06-01"}, {"type": "visa", ...}];
  check warns when a passport expires within 6 months of the return date, or any document before it.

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
        until, holder = -1, ""
        for a0, ad, an in timed:  # against the latest end so far, not only the item just before
            if a0 < until:
                w.append(f"{day['date']}: '{holder}' runs into '{an}'.")
            if a0 + ad > until:
                until, holder = a0 + ad, an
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
    for x in t.get("transport", []):  # a red-eye or night train is that night's bed
        a, b = str(x.get("date") or "")[:10], str(x.get("arrive") or "")[:10]
        if a and b > a:
            covered.setdefault(a, [])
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
    for doc in t.get("documents") or []:
        exp = d(doc.get("expires")) if doc.get("expires") else None
        if not exp:
            continue
        who = f"{doc.get('who')}'s " if doc.get("who") else ""
        kind = doc.get("type") or "document"
        if exp <= e:
            w.append(f"{who}{kind} expires {exp.isoformat()}, before the trip ends: renew it first.")
        elif kind == "passport" and t.get("international", True) and exp < e + timedelta(days=183):
            w.append(f"{who}passport expires {exp.isoformat()}, within 6 months of the return; many countries refuse entry. Check the destination's rule and renew if needed.")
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


# ---------- group expenses ----------

def settle(t):
    people = list(t.get("people") or [])
    for x in t.get("expenses") or []:
        for n in [x.get("paidBy")] + list(x.get("split") or []) + list((x.get("shares") or {}).keys()):
            if n and n not in people:
                people.append(n)
    paid = {p: 0.0 for p in people}
    owes = {p: 0.0 for p in people}
    skipped = []
    home = str(t.get("currency") or "USD").upper()
    rates = {str(k).upper(): v for k, v in (t.get("rates") or {}).items()}
    for x in t.get("expenses") or []:
        try:
            amt = float(x.get("amount"))
        except (TypeError, ValueError):
            skipped.append(x.get("what"))
            continue
        cur = str(x.get("currency") or home).upper()
        if cur != home:
            try:
                amt *= float(rates[cur])
            except (KeyError, TypeError, ValueError):
                skipped.append(f"{x.get('what')} (no {cur} rate)")
                continue
        payer = x.get("paidBy")
        if payer not in paid:
            skipped.append(x.get("what"))
            continue
        weights = {k: float(v) for k, v in (x.get("shares") or {}).items() if float(v) > 0} or \
            {p: 1.0 for p in (x.get("split") or people)}
        tot = sum(weights.values())
        paid[payer] += amt
        for p, wgt in weights.items():
            owes[p] += amt * wgt / tot
    bal = {p: round(paid[p] - owes[p], 2) for p in people}
    cred = sorted([[p, v] for p, v in bal.items() if v > 0.004], key=lambda x: -x[1])
    debt = sorted([[p, -v] for p, v in bal.items() if v < -0.004], key=lambda x: -x[1])
    moves = []
    i = j = 0
    while i < len(debt) and j < len(cred):
        m = round(min(debt[i][1], cred[j][1]), 2)
        if m > 0:
            moves.append({"from": debt[i][0], "to": cred[j][0], "amount": m})
        debt[i][1] -= m
        cred[j][1] -= m
        if debt[i][1] < 0.005:
            i += 1
        if cred[j][1] < 0.005:
            j += 1
    return {"currency": t.get("currency", "USD"), "total": round(sum(paid.values()), 2),
            "people": [{"name": p, "paid": round(paid[p], 2), "share": round(owes[p], 2), "balance": bal[p]} for p in people],
            "transfers": moves, "skipped": skipped}


def settle_md(r):
    cur = r["currency"]
    if not r["people"]:
        return "No group expenses yet."
    out = [f"Group spend {money(r['total'], cur)}.", "", "| Person | Paid | Share | Balance |", "|---|---:|---:|---:|"]
    out += [f"| {p['name']} | {money(p['paid'], cur)} | {money(p['share'], cur)} | {'+' if p['balance'] > 0 else ''}{money(p['balance'], cur)} |" for p in r["people"]]
    out += ["", "To settle: " + ("; ".join(f"{m['from']} pays {m['to']} {money(m['amount'], cur)}" for m in r["transfers"]) or "everyone is even") + "."]
    if r["skipped"]:
        out += ["", "Left out: " + ", ".join(str(s) for s in r["skipped"]) + "."]
    return "\n".join(out)


# ---------- countdown ----------

def countdown(t, today):
    """What to do by when, from what is still open: (date, task), overdue ones first."""
    s, e = d(t["start"]), d(t["end"])
    away = str(t.get("international", True)) != "False"
    rows = []

    def add(days, what):
        by = s - timedelta(days=days)
        rows.append({"by": by.isoformat(), "what": what, "late": by < today, "inDays": (by - today).days})
    for doc in t.get("documents") or []:
        exp = d(doc["expires"]) if doc.get("expires") else None
        if exp and (exp <= e or (doc.get("type") == "passport" and away and exp < e + timedelta(days=183))):
            add(75, f"renew {str(doc.get('who') or 'the') + ('' if not doc.get('who') else chr(39) + 's')} {doc.get('type')} (expires {exp.isoformat()})")
    if away and not any(x.get("type") in ("visa", "eta") for x in t.get("documents") or []):
        add(60, "check the entry rules (visa or online permit) on the official site")
    for x in t.get("transport", []):
        if not x.get("booked"):
            fly = (x.get("kind") or "flight") == "flight"
            add(45 if fly and away else 28 if fly else 14, f"book {x.get('label') or x.get('kind') or 'transport'}")
    for x in t.get("stays", []):
        if not x.get("booked"):
            add(30, f"book {x.get('name', 'a place to stay')} ({x.get('checkin')})")
    for day in t.get("days", []):
        for x in day.get("items", []):
            if x.get("needsBooking") and not x.get("booked"):
                add(int(x.get("bookAhead") or 21), f"book {x.get('what')} ({day['date']})")
    if away:
        add(7, "tell the bank, sort phone roaming or an eSIM, save tickets offline")
    left = [p for p in t.get("packing") or [] if not p.get("packed")]
    if left or not t.get("packing"):
        add(2, f"pack ({len(left)} left)" if left else "pack")
    if any((x.get("kind") or "flight") == "flight" for x in t.get("transport", [])):
        add(1, "check in for the flight and recheck its time")
    return {"start": t["start"], "days": (s - today).days, "rows": sorted(rows, key=lambda r: r["by"])}


def countdown_md(r):
    if r["days"] < 0:
        return "The trip has already started. Ask \"what's next today?\" instead."
    out = [f"{r['days']} days to go."]
    late = [x for x in r["rows"] if x["late"]]
    if late:
        out += ["", "**Do now**"] + [f"- {x['what']}" for x in late]
    soon = [x for x in r["rows"] if not x["late"]]
    if soon:
        out += ["", "**Coming up**"] + [f"- by {d(x['by']):%b} {d(x['by']).day}: {x['what']}" for x in soon]
    return "\n".join(out)


# ---------- spending so far ----------

def spent(t, today):
    """Money actually spent on the trip against the budget, and what is left per day."""
    s, e = d(t["start"]), d(t["end"])
    home = str(t.get("currency") or "USD").upper()
    rates = {str(k).upper(): v for k, v in (t.get("rates") or {}).items()}
    cats, skipped = {}, []
    for x in t.get("expenses") or []:
        cur = str(x.get("currency") or home).upper()
        try:
            amt = float(x["amount"]) * (1 if cur == home else float(rates[cur]))
        except (KeyError, TypeError, ValueError):
            skipped.append(x.get("what"))
            continue
        cat = x.get("category") or "Other"
        cat = cat if cat in CATS else ALIAS.get(str(cat).lower(), "Other")
        cats[cat] = round(cats.get(cat, 0) + amt, 2)
    b = budget(t)
    booked = sum(r["paid"] for r in b["categories"])
    out = sum(cats.values())
    day = min(max((today - s).days + 1, 0), (e - s).days + 1)
    days_left = max((e - today).days, 0) if today >= s else (e - s).days + 1
    left = round(t["budget"] - booked - out, 2) if t.get("budget") else None
    return {"currency": home, "booked": round(booked, 2), "spent": round(out, 2), "byCategory": cats, "day": day,
            "perDay": round(out / day, 2) if day else None, "budget": t.get("budget"), "left": left, "daysLeft": days_left,
            "leftPerDay": round(left / days_left, 2) if left is not None and days_left else None, "skipped": skipped}


def spent_md(r):
    cur = r["currency"]
    out = [f"Spent {money(r['spent'], cur)} so far" + (f" ({money(r['perDay'], cur)} a day)" if r["perDay"] else "") + f", plus {money(r['booked'], cur)} already booked."]
    if r["left"] is not None:
        out.append(f"{money(r['left'], cur)} left of {money(r['budget'], cur)}" + (f": {money(r['leftPerDay'], cur)} a day for {r['daysLeft']} more day{'s' if r['daysLeft'] != 1 else ''}."
                   if r["left"] >= 0 and r["leftPerDay"] is not None else ".") if r["left"] >= 0 else f"Over the {money(r['budget'], cur)} budget by {money(-r['left'], cur)}.")
    if r["byCategory"]:
        out.append(", ".join(f"{k} {money(v, cur)}" for k, v in sorted(r["byCategory"].items(), key=lambda kv: -kv[1])) + ".")
    if r["skipped"]:
        out.append("Left out (no amount or rate): " + ", ".join(str(x) for x in r["skipped"]) + ".")
    return "\n".join(out)


# ---------- today ----------

def day_view(t, today, at=None):
    s, e = d(t["start"]), d(t["end"])
    if today < s:
        return f"{t.get('name') or 'The trip'} starts in {(s - today).days} days, on {s:%a %b} {s.day}."
    if today > e:
        return f"{t.get('name') or 'The trip'} ended on {e:%b} {e.day}."
    by = {str(x.get("date"))[:10]: x for x in t.get("days", [])}
    iso, nxt = today.isoformat(), (today + timedelta(days=1)).isoformat()
    day, now = by.get(iso, {}), minutes(at)
    order = lambda x: (minutes(x.get("time")) is None, minutes(x.get("time")) or 0)
    items = sorted(day.get("items", []), key=order)
    out = [f"**Day {(today - s).days + 1} of {(e - s).days + 1}: {today:%a %b} {today.day}**"
           + "".join(f", {v}" for v in (day.get("base"), day.get("title")) if v), ""]
    upcoming = False
    for x in items:
        m = minutes(x.get("time"))
        if now is not None and m is not None and m + int(x.get("dur") or 60) <= now:
            continue
        tag = ""
        if now is not None and m is not None and not upcoming:
            tag, upcoming = ("**Now** " if m <= now else "**Next** "), True
        flags = [v for v in (x.get("where"), x.get("note"), x.get("ref"),
                             "booked" if x.get("booked") else "not booked yet" if x.get("needsBooking") else "") if v]
        out.append(f"- {tag}{x.get('time') or 'Any time'} {x.get('what', 'Plan')}" + (f" ({'; '.join(flags)})" if flags else ""))
    rides = lambda date_: [x for x in t.get("transport", []) if str(x.get("date", ""))[:10] == date_]
    ride = lambda x: " ".join(v for v in (str(x.get("date", ""))[11:16], x.get("label") or x.get("kind", "ride")) if v) \
        + (f", ref {x['ref']}" if x.get("ref") else "") + ("" if x.get("booked") else ", NOT BOOKED")
    out += [f"- Ride: {ride(x)}" for x in rides(iso)]
    if len(out) == 2:
        out.append("Nothing more planned today.")
    if today < e:
        bed = next((x for x in t.get("stays", []) if x.get("checkin") and x.get("checkout")
                    and str(x["checkin"])[:10] <= iso < str(x["checkout"])[:10]), None)
        out += ["", f"Tonight: {bed.get('name', 'stay')}" + "".join(f", {v}" for v in (bed.get("address"), bed.get("ref") and f"ref {bed['ref']}") if v)
                + ("" if bed.get("booked") else " (NOT BOOKED)") if bed else "Tonight: no stay saved for this night."]
        first = sorted(by.get(nxt, {}).get("items", []), key=order)[:1]
        tom = [f"{x.get('time') or ''} {x.get('what', 'Plan')}".strip() for x in first] + [ride(x) for x in rides(nxt)]
        tom += [f"still to book: {x.get('what')}" for x in by.get(nxt, {}).get("items", []) if x.get("needsBooking") and not x.get("booked")]
        if tom:
            out.append("Tomorrow: " + "; ".join(tom) + ".")
    return "\n".join(out)


# ---------- calendar ----------

def ics(t):
    esc = lambda x: re.sub(r"([,;\\])", r"\\\1", str(x or "")).replace("\n", "\\n")
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    slug = re.sub(r"[^a-z0-9]+", "-", (t.get("name") or "trip").lower()).strip("-")
    L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//trip-planner//EN", "CALSCALE:GREGORIAN"]
    n = 0

    def ev(start, end, title, desc="", where="", allday=False):
        nonlocal n
        n += 1
        L.extend(["BEGIN:VEVENT", f"UID:{slug}-{n}@trip-planner", f"DTSTAMP:{stamp}",
                  f"DTSTART;VALUE=DATE:{start}" if allday else f"DTSTART:{start}",
                  f"DTEND;VALUE=DATE:{end}" if allday else f"DTEND:{end}", f"SUMMARY:{esc(title)}"]
                 + ([f"DESCRIPTION:{esc(desc)}"] if desc else []) + ([f"LOCATION:{esc(where)}"] if where else []) + ["END:VEVENT"])

    for day in t.get("days", []):
        ds = day.get("date", "").replace("-", "")
        for x in day.get("items", []):
            m = minutes(x.get("time"))
            if m is None or not ds:
                continue
            dur = int(x.get("dur") or 60)
            st = datetime.strptime(ds, "%Y%m%d") + timedelta(minutes=m)
            en = st + timedelta(minutes=dur)
            note = " · ".join(v for v in [x.get("note"), "booked" if x.get("booked") else ("book ahead" if x.get("needsBooking") else "")] if v)
            ev(st.strftime("%Y%m%dT%H%M00"), en.strftime("%Y%m%dT%H%M00"), x.get("what", "Plan"), note, x.get("where") or day.get("base", ""))
    for stay in t.get("stays", []):
        if stay.get("checkin") and stay.get("checkout"):
            ev(stay["checkin"].replace("-", ""), stay["checkout"].replace("-", ""), f"Stay: {stay.get('name', '')}",
               "booked" if stay.get("booked") else "not booked yet", stay.get("address", ""), allday=True)
    for x in t.get("transport", []):
        dt_ = str(x.get("date", ""))
        if len(dt_) >= 16:
            st = datetime.strptime(dt_[:16], "%Y-%m-%dT%H:%M")
            ev(st.strftime("%Y%m%dT%H%M00"), (st + timedelta(minutes=int(x.get("dur") or 120))).strftime("%Y%m%dT%H%M00"),
               x.get("label") or x.get("kind", "Transport"), x.get("ref", ""))
        elif len(dt_) == 10:
            nxt = (d(dt_) + timedelta(days=1)).isoformat().replace("-", "")
            ev(dt_.replace("-", ""), nxt, x.get("label") or x.get("kind", "Transport"), x.get("ref", ""), allday=True)
    L.append("END:VCALENDAR")
    return "\r\n".join(L) + "\r\n"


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
    if prev_low is None and not (target is not None and p <= target):
        w["lowest"] = p
        ev, msg = "first", f"{label}: {money(p, cur)} today. Watching for drops."
    elif target is not None and p <= target and (w.get("alerted") is None or p < w["alerted"]):
        w["lowest"] = p if prev_low is None else min(prev_low, p)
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
    for name in ("check", "budget", "summary", "price", "settle", "ics", "today", "countdown", "spent"):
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
        if name == "today":
            p.add_argument("--at")
        if name == "ics":
            p.add_argument("--out", default="trip.ics")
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
    elif a.cmd == "today":
        print(day_view(t, today, a.at))
    elif a.cmd in ("countdown", "spent"):
        r = countdown(t, today) if a.cmd == "countdown" else spent(t, today)
        print(json.dumps(r, indent=1, ensure_ascii=False) if a.json else (countdown_md if a.cmd == "countdown" else spent_md)(r))
    elif a.cmd == "settle":
        r = settle(t)
        print(json.dumps(r, indent=1, ensure_ascii=False) if a.json else settle_md(r))
    elif a.cmd == "ics":
        with open(a.out, "w", encoding="utf-8", newline="") as f:
            f.write(ics(t))
        print(json.dumps({"wrote": a.out}))
    elif a.cmd == "price":
        now = a.now or datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")
        print(json.dumps(price(t, a.label, a.price, a.url, a.store, now), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
