"""Back-test: everyday cases the 1.2.0 release got wrong, plus the commands added in 1.3.0."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(os.environ.get("SKILL_ROOT") or Path(__file__).resolve().parent.parent)
SCRIPTS = ROOT / "trip-planner" / "scripts"


def run(script, *args, stdin=None, **files):
    """Run a script in a fresh folder holding `files` (name__ext=content); return its text."""
    with tempfile.TemporaryDirectory() as d:
        for name, content in files.items():
            text = content if isinstance(content, str) else json.dumps(content)
            (Path(d) / name.replace("__", ".")).write_text(text)
        r = subprocess.run([sys.executable, str(SCRIPTS / script), *map(str, args)], cwd=d, input=stdin,
                           capture_output=True, text=True)
        out = r.stdout + "".join(p.read_text() for p in Path(d).glob("*.ics"))
        return out if r.returncode in (0, 1) and out else out + r.stderr


def data(*args, **kw):
    return json.loads(run(*args, **kw))


TRIP = {"name": "Lisbon", "destination": "Lisbon, Portugal", "start": "2027-04-10", "end": "2027-04-14", "travelers": 2, "currency": "USD", "budget": 2500,
        "transport": [{"kind": "flight", "label": "JFK-LIS", "date": "2027-04-10T21:00", "arrive": "2027-04-11T09:00", "cost": 900, "booked": True}],
        "stays": [{"name": "Alfama flat", "checkin": "2027-04-11", "checkout": "2027-04-14", "cost": 600, "booked": False}],
        "documents": [{"who": "Ana", "type": "passport", "expires": "2027-08-01"}], "rates": {"EUR": 1.1},
        "expenses": [{"what": "Dinner", "amount": 50, "currency": "EUR", "paidBy": "Ana", "category": "Food"}, {"what": "Tram", "amount": 12, "paidBy": "Ben", "category": "transit"}],
        "watches": [{"label": "hotel", "kind": "hotel", "target": 200, "history": []}],
        "days": [{"date": "2027-04-10", "items": []}, {"date": "2027-04-11", "items": [
            {"time": "10:00", "what": "Sintra tour", "dur": 360}, {"time": "11:00", "what": "Coffee", "dur": 30, "kind": "food"},
            {"time": "14:00", "what": "Castle", "dur": 90, "needsBooking": True}]}]
        + [{"date": f"2027-04-{d}", "items": []} for d in (12, 13, 14)]}


class Fixes(unittest.TestCase):
    def test_overlap_behind_a_short_stop_and_the_red_eye_night(self):
        out = run("trip.py", "check", "t.json", "--today", "2027-02-01", t__json=TRIP)
        self.assertIn("'Sintra tour' runs into 'Castle'", out)
        self.assertNotIn("night of 2027-04-10", out)

    def test_first_fare_under_target_is_a_hit(self):
        self.assertEqual(data("trip.py", "price", "t.json", "--label", "hotel", "--price", 180, t__json=TRIP)["event"], "hit")


class Features(unittest.TestCase):
    def test_countdown(self):
        out = run("trip.py", "countdown", "t.json", "--today", "2027-02-20", t__json=TRIP)
        self.assertLess(out.index("passport"), out.index("Alfama flat"))
        self.assertIn("Castle", out)

    def test_spent(self):
        out = run("trip.py", "spent", "t.json", "--today", "2027-04-12", t__json=TRIP)
        self.assertIn("$67", out)
        self.assertIn("$766.50 a day", out)


if __name__ == "__main__":
    unittest.main()
