# Estimating a trip budget

Read this when the user asks what a trip will cost, gives a budget, or asks you to fit one.

## Where each cost goes in the trip document

| Cost | Where | Amount means |
|---|---|---|
| Flights | `transport[]` with `kind: "flight"` | total for the whole party |
| Trains, ferries, rental car between cities | `transport[]` with `kind: "train"` etc. | total for the party |
| Hotels, rentals | `stays[]` with `checkin`, `checkout` | total for the stay, taxes and fees included |
| Tickets, tours, a special dinner | the day item's `cost` | **per person** |
| Everyday food, local transit, insurance, visas, tips, SIM | `costs[]` | total, or `perPerson: true` |

Every cost carries how sure it is: stays and transport have `booked`; `costs[]` have `status`: `estimate`, `quoted` (a real price you saw today) or `paid`. Say which numbers are estimates when you report a budget.

## Estimating when nothing is booked

Use a real current price when you can afford one search (a hotel or flight search page result). Otherwise estimate from these daily ranges per person, mid-range comfort, and say they are rough:

| Cost level | Examples | Food a day | Getting around a day | Mid-range room a night (for 2) |
|---|---|---|---|---|
| Low | Vietnam, India, Mexico (outside resort areas), Portugal inland | $20–35 | $5–10 | $50–100 |
| Medium | Portugal (Lisbon, Porto), Spain, Greece, Japan, Thailand islands | $40–70 | $10–15 | $110–200 |
| High | Paris, London, NYC, Iceland, Switzerland, Norway, Hawaii | $80–120 | $15–30 | $220–400 |

Adjust: peak season and holidays +30–60% on rooms; budget style roughly ×0.6; luxury ×2–3. Activities: sum the tickets you planned. Always add a small "buffer" line in `costs[]` (about 10%) when the user gave a hard budget.

## Fitting a budget

If the plan comes in over budget, say by how much and offer two or three concrete swaps with their savings, biggest first: a cheaper area to stay, one fewer night in the priciest city, train instead of flight, a free alternative to a paid sight, lunch as the main meal. Don't cut things the user said they care about.

## With code

`python3 scripts/trip.py budget trip.json` prints the category table (Flights, Lodging, Food, Getting around, Activities, Other), paid vs pending, per person, per day and what's left of the budget. Use its numbers rather than adding by hand.
