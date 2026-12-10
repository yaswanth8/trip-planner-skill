# Changelog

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
