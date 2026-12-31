# Changelog

## 1.3.0 (2026-12-31)
- **Countdown**: `countdown` turns everything still open (bookings, passport, entry rules, packing) into dates, late ones first.
- **Money left**: `spent` shows what you've spent so far and what is left per day.
- **Fixed**: a plan that ran into a later one behind a short stop was missed; a red-eye asked for a hotel on the night you're in the air; a first fare already under your target was not reported.
- Shorter instructions; 4 back-test cases in `tests/test_backtest.py`, 1 new eval.

## 1.2.0 (2026-12-24)
- **Today view**: `trip.py today` shows what's next, rides, tonight's stay and what tomorrow needs, and flags anything not booked.
- **Settle up across currencies**: expenses can carry their own currency, with `rates` on the trip. An expense with no rate is left out and named, never guessed.
- **Fixed**: the skill description broke the YAML header rules (an unquoted colon and angle brackets), which could block an upload.
- Shorter instructions; 2 new tests, 1 new eval.

## 1.1.0 (2026-12-10)
- **Group expenses and settle-up**: `people[]` and `expenses[]` (even, named or weighted splits); `trip.py settle` gives balances and the fewest transfers.
- **Passport and visa check**: `documents[]` on the trip; `check` warns when a passport expires within 6 months of the return or a document expires before the trip ends.
- **Calendar file**: `trip.py ics` writes timed itinerary items, stays, flights and trains as calendar events.
- SKILL.md tightened; 3 new tests, 2 new evals.

## 1.0.0 (2026-12-03)
- `/trip-planner <trip>`: a day-by-day itinerary at a pace people can keep (2–3 anchors a day grouped by neighborhood, light arrival and departure days, closed days and sell-out tickets flagged).
- Budget by category with what is paid or booked versus estimated, per person and per day, and concrete swaps when it runs over.
- Packing list sized to nights, weather, activities, laundry and a carry-on-only bag; keeps ticks when regenerated.
- Flight and hotel prices with drop and target alerts, handed to the Price Watch skill when it is installed. Never books without a live yes.
- Private **Trips** dashboard artifact: countdown, cost vs budget, what's left to book, day cards, bookings, fare history and a packing checklist you tick off.
- Optional daily fare checks and a pre-trip reminder 3 days before leaving.
- Scripts: `trip.py` (new, check, budget, summary, price), `packing.py`, `check_update.py`. Tests in `tests/`, evals in `evals/`.
