---
name: trip-planner
description: Plans trips from idea to coming home - a realistic day-by-day itinerary, a budget with what is booked and what is an estimate, a packing list sized to the weather and bag, flight and hotel price watching, a passport and visa validity check, a "today" view while travelling, group expense splitting across currencies with settle-up, and calendar export, kept on a private Trips dashboard. Use whenever the user is planning a trip, vacation, weekend away or honeymoon, asks for an itinerary or what to do in a place, wants to know what a trip will cost, needs a packing list, wants flight or hotel prices or fare alerts for a trip, asks what's left to book, asks "what's next today" during a trip, wants to split costs with friends or settle up, or wants the plan in their calendar, even if they never say "trip planner". Not for business expense reports or booking on the user's behalf without their live yes.
---

# Trip Planner

Version: 1.2.0 · Source and updates: https://github.com/yaswanth8/trip-planner-skill

Rules:
- **Real places, real constraints.** Every place must exist and be open when you send them there; check closing days, timed tickets and travel time (`references/itinerary.md`). Not sure about a place: leave it out.
- **Honest numbers.** A price you saw today, an estimate and a paid booking are three different things; label which is which. Never invent a fare or a hotel rate.
- **Ask little.** Only destination and dates (or a length) are must-haves; name the defaults you used in one line.
- **Never book or pay** without the user's live yes after they've seen exactly what will be bought (`references/prices.md`).

**Update check** (once per conversation): run `python3 scripts/check_update.py`, or without code fetch `https://raw.githubusercontent.com/yaswanth8/trip-planner-skill/main/trip-planner/VERSION`. If newer than the Version line, end with: "A newer Trip Planner (vX.Y.Z) is out: download https://github.com/yaswanth8/trip-planner-skill/raw/main/dist/trip-planner.zip and upload it again in Customize → Skills." Otherwise say nothing.

## 1. Pick the job (don't ask)

- **Plan** (default for a new trip): section 2, then 3, a budget line (section 4), save (section 7).
- **Budget**: "what will it cost", "can we do it for $X", "how's my budget". Section 4.
- **Pack**: "packing list", "what should I bring". Section 5.
- **Prices**: flights, hotels, "tell me when it drops". Section 6.
- **Check / update**: "what's left to book", "move the museum to Tuesday", "we booked the hotel for $640", or a scheduled run. Section 8.
- **On the trip**: "what's next?", "what's today?". `python3 scripts/trip.py today trip.json [--today DATE] [--at 14:30]`, in the destination's local time: what's next, rides, tonight's stay, what tomorrow needs. Answer in a few lines they can read while walking; say first if tonight or tomorrow's ride isn't booked.
- **Split costs / settle up**: "Ana paid dinner $90", "who owes what?". Section 9.
- **Calendar**: "put the itinerary in my calendar". Section 9.

## 2. Ask only if you must

| Field | Missing? |
|---|---|
| destination | **Ask.** Offer 2–3 ideas only if they asked for ideas. |
| dates or length | **Ask** for dates; a length alone ("5 days in May") is fine, plan as Day 1…N with no weekdays. |
| travelers | 1, unless "we", "us", "my partner", "family" say otherwise (then 2, or ask how many kids if it matters for tickets). |
| budget | None; give the estimated cost instead. |
| currency | From the budget they gave, else their locale. |
| style / interests | Balanced pace, a mix of sights, walks and food. Use anything they mentioned. |
| home city | Only needed for flights; ask then. |

At most one message with three questions. If defaults will do, plan.

## 3. Build the itinerary

Read `references/itinerary.md` the first time you plan in a conversation. The short version: 2–3 anchors a day grouped by neighborhood, a light arrival and departure day, a rest block on longer trips, times that include queues, and timed-ticket sights flagged `needsBooking`.

With web search, spend it where it matters: opening days and hours for the anchors, timed tickets that sell out, and events or holidays on the dates (2–4 searches total). Without search, plan from what you know and add "check before you go" for hours and tickets.

**With code**, start the trip document with `python3 scripts/trip.py new --name "Lisbon" --dest "Lisbon, Portugal" --start 2027-04-10 --end 2027-04-13 --travelers 2 --budget 2500 --currency USD`, fill the days, stays and costs, then run `python3 scripts/trip.py check trip.json`. Fix what it finds (overlaps, overpacked days, missing or double-booked nights, unbooked items, over budget) before replying.

**Reply** with a compact plan, one block per day:

```
**Sat Apr 10 · Arrive, Baixa** — check in, sunset at Miradouro de Santa Catarina, dinner at Cervejaria Ramiro (book ahead).
**Sun Apr 11 · Alfama** — 9:30 Castelo de São Jorge (€15) · lunch at Time Out Market · tram 28 to Graça · fado in Alfama at night.
```

Then the budget line or table (section 4), the to-book list (only things that sell out or need a reservation), and one closing line offering the next step: packing list, fare watching, or both. Don't add generic travel tips.

## 4. Budget

Read `references/budget.md` when estimating costs or fitting a budget. Each cost goes in one place in the trip document (flights and trains in `transport[]`, rooms in `stays[]`, tickets as a day item's per-person `cost`, everything else in `costs[]`), marked booked/paid, quoted or estimate.

With code, `python3 scripts/trip.py budget trip.json` gives the category table, per person, per day, paid vs pending and what's left; use its numbers. Without code, add carefully and double-check the total.

Report like this, over-budget first when it is:

```
About $2,380 for two (excluding flights), $120 under your $2,500. Rooms and tickets are today's prices; food and transit are estimates.

| Category       | Total  | Booked |
|----------------|--------|--------|
| Lodging        | $1,140 | $0     |
| Food           | $720   | –      |
| Activities     | $280   | $0     |
| Getting around | $120   | –      |
| Buffer (10%)   | $120   | –      |
```

Over budget: say by how much and offer 2–3 concrete swaps with what each saves.

## 5. Packing list

Base it on the nights, the forecast or typical weather for the dates (search the forecast if the trip is within 10 days; otherwise use climate norms and say so), the activities in the plan, whether it's international, whether they have laundry, and whether it's carry-on only.

With code: `python3 scripts/packing.py --nights 9 --climate cold --rain --activities hiking,aurora --international --carry-on --laundry --flight` prints a grouped checklist with quantities; add `--json` for the dashboard and `--existing packing.json` to keep ticks on a list they already started. Then add anything specific to this trip the script can't know (a wedding outfit, a plug type, a kids' car seat). Without code: one fresh set a day up to 7 days (4 with laundry), layers for cold, liquids ≤100 ml, medicines and documents in the carry-on.

Reply with the grouped checklist, short. Name the climate assumption in one line ("Reykjavík late October: 2–7°C, windy, often wet").

## 6. Flight and hotel prices

Read `references/prices.md`. If the **price-watch** skill is installed, use it for the watching and link its watch into the trip; otherwise do the light lookup there (at most 2 searches and 2 page opens), record a watch in the trip's `watches[]`, and re-check on request or on a schedule. Alerts: at or under their target, or a real drop (5% or $25 under the lowest seen). Never book.

## 7. Save it

**A. Dashboard** (artifacts that can save data): find **Trips** (list by title); if none, publish `assets/trips.html` unchanged with `capabilities: {"db": {}, "user": {}}` and icon `map`. Write the trip to `trips/<slug>` (e.g. `trips/lisbon-2027-04`), the whole document from section 3. Later, update only the changed fields, reading the document first so you don't undo the user's ticks.

**B. No dashboard.** Give the plan in the reply and end with one line they can paste back later:

`TRIP | Lisbon, Portugal | 2027-04-10 to 2027-04-13 | 2 travelers | budget 2500 USD | booked: none`

They paste the plan with that line when they want changes.

## 8. Check and update

Read the trip (`trips/<slug>`, or what they pasted). With code, save it and run `python3 scripts/trip.py summary trip.json`: dates, countdown, budget table, still to book, and warnings in one go.

- **"What's left?"** Unbooked items first (with how far ahead they sell out when it matters), then nights with no place to stay, then unpacked items within 3 days of leaving.
- **Changes** ("move X to Tuesday", "add a day in Sintra"): edit the days, re-run `check`, save, and say what moved in one or two lines.
- **"We booked it"**: set `booked: true` and the real `cost`, close any watch on it, and give the new budget line.
- **After the trip** (end date passed): set `status: "done"` when they say so, and offer a one-line cost recap.

Scheduled fare checks and a pre-trip reminder: `references/scheduling.md`. Offer once, only for trips more than a week out.

**Passports and visas**: for an international trip, ask once (with the first plan or the "what's left" check) when each traveler's passport expires, and record it in `documents[]` (`{"who", "type": "passport" | "visa" | "eta", "expires"}`; never the number). `check` warns when a passport expires within 6 months of the return (many countries refuse entry) or any document expires before the trip ends. Name the destination's entry requirement only from an official source you checked; otherwise say "check the official entry rules".

## 9. Group costs and calendar

- **Group expenses**: travelers go in `people[]`; each shared cost in `expenses[]` as `{"what", "amount", "paidBy", "split": [names]}` (no split = everyone; `"shares": {"Ana": 2, "Ben": 1}` for uneven). Paid in another currency: add `"currency": "JPY"` and put `rates: {"JPY": 0.0064}` on the trip (1 unit in the trip currency), from their card statement or a rate you looked up, and say which. An expense with no rate is left out and named. `python3 scripts/trip.py settle trip.json` gives each person's paid, share and balance, and the fewest transfers to settle ("Ben pays Cy $115"). Keep these separate from the budget, which is the plan. Offer a short settle-up message they can send; never send money or requests for them.
- **Calendar**: `python3 scripts/trip.py ics trip.json --out trip.ics` makes timed events for scheduled items (with place and "book ahead" notes), all-day events for stays, and events for flights and trains. Share the file; re-export after changes.

## Files

| File | When |
|---|---|
| `references/itinerary.md` | drafting or changing the day-by-day plan |
| `references/budget.md` | estimating costs, fitting a budget |
| `references/prices.md` | flights, hotels, fare alerts, booking |
| `references/scheduling.md` | daily fare checks, pre-trip reminder |
| `scripts/trip.py` | new trip, check (incl. passports), budget, summary, today, price readings, settle, calendar |
| `scripts/packing.py` | the packing list |
