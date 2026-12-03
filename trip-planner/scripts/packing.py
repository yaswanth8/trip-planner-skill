#!/usr/bin/env python3
"""Packing list sized to the trip: nights, weather, activities, laundry and bag.

Usage:
  packing.py --nights 9 --climate cold --rain --activities hiking,aurora \
             [--international] [--carry-on] [--laundry] [--flight] [--kids 0] \
             [--existing packing.json] [--json]

--climate: hot | warm | mild | cold | snow (comma-separated when a trip spans more than one)
--activities: beach, swim, hiking, city, business, formal, ski, camping, aurora, diving, gym, baby
--existing: a list of {"item", "group", "qty", "packed"}; items the user already has keep their
            "packed" tick and anything they added by hand is kept.
Prints markdown grouped by bag section, or JSON [{"item","group","qty","packed"}] with --json.
Quantities assume a fresh set per day up to a laundry cycle (7 days, or 4 with --laundry).
"""
import argparse
import json
import math

ORDER = ["Documents & money", "Clothes", "Shoes", "Toiletries", "Health", "Tech", "Gear", "Kids", "Carry-on"]


def build(a):
    climates = {c.strip().lower() for c in (a.climate or "mild").split(",") if c.strip()}
    acts = {x.strip().lower() for x in (a.activities or "").split(",") if x.strip()}
    days = a.nights + 1
    cycle = 4 if a.laundry else 7
    sets = min(days, cycle)
    if a.carry_on:
        sets = min(sets, 5 if a.laundry else 6)
    cold = bool(climates & {"cold", "snow"})
    hot = bool(climates & {"hot", "warm"})
    out = []

    def add(group, item, qty=1, note=""):
        if qty <= 0:
            return
        out.append({"item": item + (f" ({note})" if note else ""), "group": group, "qty": int(qty), "packed": False})

    G = "Documents & money"
    add(G, "Passport" if a.international else "ID / driver's license")
    if a.international:
        add(G, "Visa or entry authorization, if needed (check before you go)")
        add(G, "Travel insurance details")
        add(G, "Card with no foreign transaction fees")
    add(G, "Phone with bookings and boarding passes saved offline")
    add(G, "Credit/debit card + a backup card kept separately")
    add(G, "Some local cash")

    G = "Clothes"
    add(G, "Underwear", sets + 1)
    add(G, "Socks", sets + 1 + (2 if acts & {"hiking", "ski"} else 0), "wool" if cold or "hiking" in acts else "")
    tops = sets if hot else max(2, math.ceil(sets * 0.75))
    add(G, "T-shirts / tops", tops)
    bottoms = max(1, math.ceil(sets / 3)) + (1 if hot else 0)
    add(G, "Shorts" if hot and not cold else "Pants / jeans", min(bottoms, 3))
    if hot and cold:
        add(G, "Pants", 2)
    add(G, "Sleepwear")
    if cold:
        add(G, "Thermal base layers, top and bottom", 2 if a.nights > 4 else 1)
        add(G, "Fleece or wool mid-layer", 2 if a.nights > 6 else 1)
        add(G, "Insulated jacket")
        add(G, "Warm hat, gloves and scarf or neck gaiter")
    elif climates & {"mild"} or not hot:
        add(G, "Light sweater or fleece")
    if a.rain or cold or "hiking" in acts:
        add(G, "Waterproof shell jacket" + (" + rain pants" if "hiking" in acts or "snow" in climates else ""))
    if hot:
        add(G, "Sun hat")
    if acts & {"beach", "swim", "diving"}:
        add(G, "Swimsuit", 2 if a.nights > 3 else 1)
        add(G, "Cover-up or quick-dry towel")
    if acts & {"business", "formal"}:
        add(G, "Smart outfit" + ("s" if "business" in acts and a.nights > 2 else ""), 2 if "business" in acts and a.nights > 2 else 1)
    if "gym" in acts or "hiking" in acts:
        add(G, "Workout / hiking clothes", 2 if a.nights > 4 else 1, "quick-dry")
    if a.laundry and a.nights >= cycle:
        add(G, "Small bag for dirty laundry + a few detergent sheets")

    G = "Shoes"
    add(G, "Comfortable walking shoes" + (" (worn on the plane)" if a.flight else ""))
    if "hiking" in acts:
        add(G, "Waterproof hiking boots, broken in")
    if acts & {"beach", "swim"} or hot:
        add(G, "Sandals")
    if acts & {"business", "formal"}:
        add(G, "Dress shoes")
    if "snow" in climates and "hiking" not in acts:
        add(G, "Insulated waterproof boots")

    G = "Toiletries"
    if a.carry_on:
        add(G, "Clear quart-size bag, liquids 100 ml / 3.4 oz each")
    add(G, "Toothbrush, toothpaste, floss")
    add(G, "Deodorant")
    add(G, "Shampoo / soap" + (" (travel size or solid)" if a.carry_on else ""))
    if hot or acts & {"beach", "ski", "hiking"}:
        add(G, "Sunscreen")
    add(G, "Lip balm and hand cream" if cold else "Moisturizer / lip balm")
    add(G, "Razor, hairbrush, other daily items")

    G = "Health"
    add(G, "Prescription medicines, in original packaging, + a few extra days")
    add(G, "Pain reliever, antihistamine, stomach meds")
    add(G, "Small first-aid kit with blister plasters" if acts & {"hiking", "camping"} else "Plasters")
    if acts & {"hiking", "camping"} and hot:
        add(G, "Insect repellent")

    G = "Tech"
    add(G, "Phone charger and cable")
    add(G, "Power bank" + (" (carry-on only, not checked)" if a.flight else ""))
    if a.international:
        add(G, "Plug adapter for the destination")
    add(G, "Earbuds / headphones")
    if "aurora" in acts:
        add(G, "Camera or phone tripod for night shots")

    G = "Gear"
    add(G, "Day bag / small backpack")
    add(G, "Reusable water bottle")
    if "hiking" in acts:
        add(G, "Headlamp" if cold or "aurora" in acts else "Small flashlight or headlamp")
        add(G, "Trail snacks")
    if "ski" in acts:
        add(G, "Ski goggles, helmet (or rent), ski socks")
    if "camping" in acts:
        add(G, "Sleeping bag rated for the nights' low")
    if "aurora" in acts or cold:
        add(G, "Hand warmers")
    if "diving" in acts:
        add(G, "Certification card and dive log")

    if a.kids or "baby" in acts:
        G = "Kids"
        add(G, "Kids' clothes (one set per day + 2 spare)", sets + 2)
        add(G, "Snacks, a favorite toy and something for the flight")
        add(G, "Kids' medicine and thermometer")
        if "baby" in acts:
            add(G, "Diapers and wipes for the first 2 days (buy more there)")

    if a.flight:
        G = "Carry-on"
        add(G, "Change of clothes and meds in the carry-on")
        add(G, "Pen for arrival forms")
        if a.nights >= 1 and a.international:
            add(G, "Eye mask and neck pillow for a long flight")
    return out


def merge(new, old):
    key = lambda x: x["item"].split(" (")[0].strip().lower()
    have = {key(x): x for x in old}
    out = []
    for x in new:
        o = have.pop(key(x), None)
        if o:
            x["packed"] = bool(o.get("packed"))
        out.append(x)
    out += [dict(x, packed=bool(x.get("packed"))) for x in have.values()]  # user's own items stay
    return out


def markdown(items):
    lines = []
    for g in ORDER + sorted({x["group"] for x in items} - set(ORDER)):
        rows = [x for x in items if x["group"] == g]
        if not rows:
            continue
        lines.append(f"**{g}**")
        for x in rows:
            q = f"{x['qty']} × " if x["qty"] > 1 else ""
            lines.append(f"- [{'x' if x['packed'] else ' '}] {q}{x['item']}")
        lines.append("")
    return "\n".join(lines).rstrip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--nights", type=int, required=True)
    ap.add_argument("--climate", default="mild")
    ap.add_argument("--rain", action="store_true")
    ap.add_argument("--activities", default="")
    ap.add_argument("--international", action="store_true")
    ap.add_argument("--carry-on", dest="carry_on", action="store_true")
    ap.add_argument("--laundry", action="store_true")
    ap.add_argument("--flight", action="store_true")
    ap.add_argument("--kids", type=int, default=0)
    ap.add_argument("--existing")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    items = build(a)
    if a.existing:
        items = merge(items, json.load(open(a.existing, encoding="utf-8")))
    print(json.dumps(items, indent=1, ensure_ascii=False) if a.json else markdown(items))


if __name__ == "__main__":
    main()
