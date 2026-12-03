# Scheduled checks (optional)

Offer once, in one line, after a trip is saved and it is more than a week away: "Want me to check fares daily and remind you to pack 3 days before?" Set up only on a yes, and only if the session has a scheduler. Look for the tools with ToolSearch before deciding none exists.

## The prompts

Daily fare/rate check (only while the trip has active watches):
```
Trip planner price check: use the trip-planner skill to re-check the flight and hotel
watches on my trip "<trip name>" (<dashboard URL>). Report drops and target hits with links;
one line if nothing changed. Do not book anything.
```

Pre-trip reminder, 3 days before the start date:
```
Trip planner pre-trip check: use the trip-planner skill on my trip "<trip name>" (<dashboard URL>):
what's not booked yet, what's not packed, the weather forecast for the first days, and
anything to do before leaving (check-in opens, passport, adapters). Keep it short.
```

Each run starts fresh, so the trip name and dashboard URL must be in the prompt (or the pasted `TRIP |` line when there is no dashboard).

## Pick a scheduler

| Environment | Tool | Notes |
|---|---|---|
| Claude Code on the web / cloud sessions | `create_trigger` (claude-code-remote) | Cron routine; each run is a new session. |
| Claude Code CLI or desktop | `CronCreate`, or the app's scheduled tasks | Runs while the app or machine is on. |
| Claude.ai / Cowork with scheduled tasks | the scheduled-task tool or Schedule button | Same prompts. |
| None | Tell the user | "Ask me 'check my trip' any time." |

## When

Daily fare check at 9:17 AM local time: cron `17 9 * * *`. The pre-trip reminder runs once: on the date 3 days before `start`, at 6:43 PM. Use an odd minute so runs don't all start on the hour. Say the times in the user's time zone; if unknown and the scheduler needs one, use UTC and say so.

Before creating, list existing jobs (`list_triggers`, `CronList`) and reuse one that already checks this trip. Delete the daily check once every watch is booked or the trip has started, and tell the user.
