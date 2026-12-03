# Building an itinerary that works on the ground

Read this when drafting or reworking the day-by-day plan.

## Pace

- **Anchors, not lists.** A day has 2 or 3 anchors (a museum, a hike, a neighborhood walk, a food market) plus meals. A relaxed or family trip: 2. "Pack it in" when the user asks: 4, never more. Ten sights a day looks impressive in chat and falls apart by 2 PM.
- **Travel days are light.** Arrival day: check in, one easy walk near the stay, an early dinner. After a long-haul flight east, nothing that needs a ticket before 3 PM. Departure day: breakfast and at most one thing near the stay or the airport.
- **One rest block** after every 3 full days on longer trips: a slow morning, a spa, a park.
- **Group by area.** Put sights that are close together on the same day and order them as a walking line, so the day isn't spent crossing the city. Say the area in the day's title ("Alfama and Baixa").
- **Time each item roughly**: `time` (24h) and `dur` in minutes, including the queue. Leave 30–60 minutes between areas for transit. Big museums: 2–3 hours, not 1.
- **Meals are part of the plan.** One named lunch or dinner idea per day is enough; mark it `kind: "food"`. Don't fill every meal.

## Things that break plans

Check these for every anchor with a web search when the session has one; otherwise flag them as "check before you go":
- **Closed days.** Many museums close Mondays (Paris: Louvre Tuesdays; Lisbon: most museums Mondays). Holidays (Dec 25, Jan 1, local festivals, Golden Week, Ramadan hours) change everything.
- **Timed tickets that sell out**: e.g. Alhambra, Sagrada Família, Last Supper, Ghibli Museum, Uffizi, Anne Frank House, Machu Picchu, popular sunset slots. Set `needsBooking: true` and say how far ahead they sell out.
- **Seasonal**: Northern lights need dark, clear skies (Sep–Mar); many mountain roads and huts open only in summer; monsoon and hurricane seasons; beach towns that shut in winter.
- **Distances**: don't pair places more than about 90 minutes apart on one day unless the transit is the point (a scenic train).

## Multi-city trips

- At least 2 nights per base; 3+ is better. Each move costs half a day.
- Put the move on the day's plan as `kind: "transit"` and the ticket in `transport[]`.
- Open-jaw flights (in to one city, out of another) usually beat backtracking. With a round trip, the last night must be within easy reach of the departure airport, or the plan needs the trip back on the departure day (time and cost).

## What to write into each day

```json
{"date": "2027-04-11", "title": "Alfama and Baixa", "base": "Lisbon",
 "items": [
   {"time": "09:30", "dur": 90, "what": "Castelo de São Jorge", "where": "Alfama", "kind": "sight",
    "cost": 15, "needsBooking": false, "booked": false, "url": "https://...", "note": "go at opening, queue later"},
   {"time": "13:00", "dur": 75, "what": "Lunch at Time Out Market", "kind": "food", "cost": 25}
 ]}
```

`kind`: sight, walk, food, tour, nature, night, transit, rest. `cost` is per person in the trip currency; leave it out when free. Only real places with real names: if you are not sure a place exists or is open, search, or leave it out.
