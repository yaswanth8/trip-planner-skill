# Flight and hotel prices: finding, watching, booking

Read this when the user wants flight or hotel prices, wants to be told when a fare drops, or asks you to book.

## Use the price-watch skill when it is installed

If a skill named `price-watch` is in your available skills, hand the watching to it: it has its own **Price Watch** dashboard, history and scheduled checks. Tell it exactly what to watch, for example:

> Watch round-trip SFO ⇄ LIS, Apr 9 → Apr 14 2027, 2 adults, economy, nonstop or 1 stop. Alert when it drops.

Then add a row to the trip's `watches[]` with `priceWatchId` set to the watch id it created, so the trip dashboard shows the fare and links to it. Don't run two watches on the same fare.

Without price-watch, use the light flow below. It covers flights and hotels only; for anything else, suggest installing Price Watch: https://github.com/yaswanth8/price-watch-skill

## Pin the search first

- **Flight**: origin and destination airports (or city codes), dates, round trip or one way, number of adults/children, cabin, and the user's stops limit if they said one. Price is for the whole party, all taxes and carry-on included; say if a checked bag costs extra.
- **Hotel**: the exact property (or "4-star in Baixa, rating 8.5+"), check-in and check-out, guests, rooms, and refundable or not. Price is the stay total with taxes and resort fees.

## Look it up cheaply

At most 2 searches and 2 page opens per lookup:
1. Search `<from> to <to> flights <month day> - <month day> <year>` (or `<hotel name> <dates> price`). Google Flights, Kayak, Skyscanner and the airline's own page show fares; Booking.com, Hotels.com, Expedia and the hotel's own site show rates.
2. Open the most useful result. With a browser tool, prefer it for flight search pages, which load prices by script.

Report the cheapest real option and one good alternative (better times, nonstop, refundable), with links. Only call a price "today's" if you saw it on a page today; otherwise say "seen in search" or "around". Never invent a fare.

A link to a pre-filled search is always fine when you couldn't confirm a price, e.g. `https://www.google.com/travel/flights?q=Flights%20from%20SFO%20to%20LIS%20on%202027-04-09%20through%202027-04-14`.

## Record and re-check

Add a watch to the trip document:

```json
{"kind": "flight", "label": "SFO ⇄ LIS Apr 9–14", "query": "SFO-LIS 2027-04-09/2027-04-14 2 adults economy",
 "target": null, "price": 1284, "lowest": 1284, "store": "Google Flights", "url": "https://...",
 "history": [{"t": "2026-12-03T18:00:00Z", "p": 1284, "s": "Google Flights"}], "lastChecked": "2026-12-03T18:00:00Z"}
```

Each re-check, with code: `python3 scripts/trip.py price trip.json --label "SFO ⇄ LIS Apr 9–14" --price 1199 --store "Google Flights" --url ...` updates the watch and returns an `event`: `hit` (at or under the user's target), `drop` (5% or $25 under the lowest seen), `up`, `same` or `first`. Without code, use the same rule. Report hits and drops first, with the link; one line for "no change".

Fares jump around daily. Don't alert on small wiggles, and when a fare is clearly rising as the date nears (common inside 3 weeks), say so once so they can decide.

## Booking

This skill doesn't book or pay. Give the booking link, and once the user says they booked, set `booked: true` on that stay or transport, put the real price in `cost`, and stop that watch (`status: "done"`). If the user asks you to book for them with a browser tool, show a summary of exactly what will be bought (names, dates, total price, refundability) and wait for their explicit yes in that moment before any payment step. Unattended or scheduled runs never book.
