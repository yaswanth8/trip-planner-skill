# Trip planner: a Claude skill

Version 1.3.0 · [Changelog](CHANGELOG.md)

Tell Claude where you're going and when. You get a day-by-day plan you can actually keep up with, an honest budget, a packing list for the weather and your bag, and flight and hotel prices watched until you book, all on a private **Trips** dashboard.

```
/trip-planner 4 days in Lisbon in April for two, about $2,500 without flights
/trip-planner packing list for Iceland, 9 nights in late October, carry-on only
/trip-planner how's my Tokyo budget and what's left to book?
/trip-planner watch flights SFO to Lisbon Apr 9–14 and tell me when they drop
```

You don't need to type the skill name: "plan our honeymoon in Bali" or "what should I pack for Banff?" works too.

## What you get

```
Sat Apr 10 · Arrive, Chiado — check in, sunset at Miradouro de Santa Catarina, dinner at Cervejaria Ramiro (book ahead).
Sun Apr 11 · Alfama — 9:30 Castelo de São Jorge (€15) · lunch at Time Out Market · tram 28 to Graça · fado at night.
...
About $2,380 for two (excluding flights), $120 under your $2,500. Food and transit are estimates.
```

```
Tokyo & Kyoto, Dec 24 – Jan 2 (9 nights, 2 travelers). Starts in 21 days.
Trip cost: $7,508, over your $6,000 budget by $1,508.
Still to do: book the Kyoto ryokan, the Shinkansen, the Ghibli Museum and the kaiseki dinner.
Check: no place to stay on the night of Dec 28.
```

- **What to do when.** Everything left to book or sort out, with a date for each.
- **Money left per day.** Log what you spend and see what the rest of the trip can cost.
- **A "today" view on the road.** What's next, tonight's hotel, tomorrow's first thing, and anything not booked yet.
- **Settle up in any currency.** Dinner in yen, taxi in dollars, one fair total.
- **A plan that works on the ground.** Two or three things a day grouped by neighborhood, easy arrival and departure days, real queue times, and warnings for closed days and tickets that sell out.
- **An honest budget.** Flights, rooms, food, getting around and activities, with what's paid or booked kept apart from estimates, per person and per day. Over budget, it offers concrete swaps with what each saves.
- **A packing list that fits the bag.** Sized to the nights, the forecast, your activities and whether you have a washer; carry-on rules included. Tick items off on the dashboard.
- **Fare and rate watching.** Flights and hotels with alerts on real drops or your target price. If the [Price Watch](https://github.com/yaswanth8/price-watch-skill) skill is installed, it does the watching. It never books or pays without your yes.
- **Split costs and settle up.** Log who paid what (even or uneven splits) and get the fewest payments to square up at the end.
- **Passport and visa check.** Warns when a passport expires within 6 months of your return, or any document before the trip ends.
- **Itinerary in your calendar.** A `.ics` file with timed plans, stays, flights and trains.
- **A private dashboard.** On plans with artifacts, every trip lands on one **Trips** page: countdown, cost against budget, what's left to book, the days, your bookings, fare history and the packing checklist. Nobody else can see it unless you share it.
- **Reminders, if you want them.** Where Claude can schedule tasks: a daily fare check, and a pre-trip check 3 days before you leave.

Works on any Claude plan that has skills, including Free. Without a dashboard, it gives you the plan plus one `TRIP | …` line to paste back later.

## Install

- **Claude.ai, any plan including Free**:
  1. Download [`dist/trip-planner.zip`](dist/trip-planner.zip).
  2. In Settings → Capabilities, turn on **Code execution and file creation** (called **Create and edit files** in newer layouts).
  3. Upload the zip in **Customize → Skills**.
- **Claude Code**: copy the `trip-planner/` folder into `~/.claude/skills/`.

## Inside

```
trip-planner/
├── SKILL.md                  the workflow: plan, budget, pack, prices, save, check
├── assets/trips.html         the Trips dashboard (an artifact with a small private database)
├── scripts/trip.py           new trip, checks, budget, summary, fare readings
├── scripts/packing.py        packing list from nights, weather, activities, bag and laundry
├── scripts/check_update.py   tells you when a newer version is on GitHub
├── VERSION                   the installed version
└── references/
    ├── itinerary.md          pacing, closures, timed tickets, multi-city (loaded when needed)
    ├── budget.md             where costs go and rough daily costs by destination
    ├── prices.md             flights and hotels, alerts, the Price Watch hand-off, booking rules
    └── scheduling.md         daily fare checks and the pre-trip reminder
```

## Updates

Once per chat the skill reads this repo's `trip-planner/VERSION` file (a few bytes). If a newer version is out, it adds one line to its reply with the download link; re-upload the new zip to update. Your trips are never sent anywhere.

## Development

```
python3 -m unittest discover tests   # script tests
python3 tools/build.py               # rebuild dist/ after any change in trip-planner/
python3 tools/build.py --check       # CI: VERSION, SKILL.md, CHANGELOG and dist agree
```

`evals/evals.json` holds the test prompts and checks used to compare the skill against plain Claude (96% vs 70% of checks passed in the first round).

To release: bump `trip-planner/VERSION` and the `Version:` line in `SKILL.md`, add a CHANGELOG entry, run `tools/build.py`, and push.

Not a booking service. Check visa and entry rules with official sources.
