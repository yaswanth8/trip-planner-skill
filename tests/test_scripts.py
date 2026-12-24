"""Run with: python3 -m unittest discover tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = os.path.join(ROOT, "trip-planner", "scripts")
F = os.path.join(ROOT, "evals", "files")
TOKYO = os.path.join(F, "tokyo-trip.json")


def dump(obj, path):
    with open(path, "w") as f:
        json.dump(obj, f)


def run(script, *args, stdin=None):
    r = subprocess.run([sys.executable, os.path.join(S, script), *args], input=stdin, capture_output=True, text=True, check=True)
    return r.stdout


class New(unittest.TestCase):
    def test_skeleton(self):
        t = json.loads(run("trip.py", "new", "--name", "Lisbon", "--dest", "Lisbon, Portugal", "--start", "2027-04-10", "--end", "2027-04-13", "--travelers", "2", "--budget", "2500"))
        self.assertEqual([d["date"] for d in t["days"]], ["2027-04-10", "2027-04-11", "2027-04-12", "2027-04-13"])
        self.assertEqual((t["days"][0]["title"], t["days"][-1]["title"], t["travelers"], t["budget"]), ("Arrive", "Depart", 2, 2500))


class Budget(unittest.TestCase):
    def test_tokyo(self):
        b = json.loads(run("trip.py", "budget", TOKYO, "--json"))
        cats = {c["category"]: c["total"] for c in b["categories"]}
        self.assertEqual((b["total"], b["paid"], b["left"]), (7508, 3608, -1508))
        self.assertEqual(cats, {"Flights": 2380, "Lodging": 2680, "Food": 1760, "Getting around": 440, "Activities": 128, "Other": 120})
        self.assertEqual(b["per_person"], 3754)

    def test_markdown(self):
        md = run("trip.py", "budget", TOKYO)
        self.assertIn("over your $6,000 budget by $1,508", md)
        self.assertIn("| Lodging | $2,680 | $1,040 | 36% |", md)


class Check(unittest.TestCase):
    def test_tokyo(self):
        c = json.loads(run("trip.py", "check", TOKYO, "--today", "2026-12-03"))
        w = " ".join(c["warnings"])
        self.assertEqual(c["days_until"], 21)
        self.assertIn("No place to stay on the night of 2026-12-28", w)
        self.assertIn("'Meiji Shrine' runs into 'Ghibli Museum'", w)
        self.assertIn("2026-12-26 has 5 activities", w)
        self.assertIn("Over budget by $1,508", w)
        self.assertEqual(len(c["todo"]), 4)
        self.assertNotIn("2026-12-27", w)  # covered by the Tokyo hotel
        self.assertIn("ends in Kyoto but started in Tokyo", w)

    def test_travel_day_and_overlap_stays(self):
        t = json.loads(run("trip.py", "new", "--name", "x", "--dest", "x", "--start", "2027-01-01", "--end", "2027-01-03"))
        t["days"][0]["items"] = [{"what": a, "kind": "sight"} for a in "abc"]
        t["stays"] = [{"name": "A", "checkin": "2027-01-01", "checkout": "2027-01-03", "booked": True},
                      {"name": "B", "checkin": "2027-01-02", "checkout": "2027-01-03", "booked": True}]
        c = json.loads(run("trip.py", "check", "-", "--today", "2026-06-01", stdin=json.dumps(t)))
        w = " ".join(c["warnings"])
        self.assertIn("travel day but has 3 activities", w)
        self.assertIn("Two stays overlap on the night of 2027-01-02", w)

    def test_summary(self):
        s = run("trip.py", "summary", TOKYO, "--today", "2026-12-03")
        self.assertTrue(s.startswith("**Tokyo & Kyoto**, Dec 24 – Jan 2, 2027 (9 nights, 2 travelers). Starts in 21 days."))
        self.assertIn("Book Ryokan in Higashiyama", s)


class Price(unittest.TestCase):
    def test_events(self):
        with open(TOKYO) as f:
            t = json.load(f)
        t["watches"] = [{"label": "SFO-HND", "kind": "flight", "target": 2000, "history": []}]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.json")
            evs = []
            for price in (2380, 2350, 2240, 2400, 1990):
                dump(t, p)
                r = json.loads(run("trip.py", "price", p, "--label", "SFO-HND", "--price", str(price), "--now", "2026-12-03T00:00:00Z"))
                evs.append(r["event"])
                t = r["doc"]
        self.assertEqual(evs, ["first", "drop", "drop", "up", "hit"])
        w = t["watches"][0]
        self.assertEqual((w["lowest"], len(w["history"])), (1990, 5))



class NewInV11(unittest.TestCase):
    def trip(self):
        with open(os.path.join(F, "tokyo-trip.json")) as f:
            return json.load(f)

    def test_settle_up(self):
        t = self.trip()
        t["people"] = ["Ana", "Ben", "Cy"]
        t["expenses"] = [{"what": "Dinner", "amount": 90, "paidBy": "Ana"},
                         {"what": "Taxi", "amount": 30, "paidBy": "Ben", "split": ["Ben", "Cy"]},
                         {"what": "Hotel", "amount": 300, "paidBy": "Cy", "shares": {"Ana": 1, "Ben": 1, "Cy": 1}}]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.json")
            dump(t, p)
            r = json.loads(run("trip.py", "settle", p, "--json"))
            md = run("trip.py", "settle", p)
        bal = {x["name"]: x["balance"] for x in r["people"]}
        self.assertEqual(bal, {"Ana": -40.0, "Ben": -115.0, "Cy": 155.0})
        self.assertEqual(sorted((m["from"], m["to"], m["amount"]) for m in r["transfers"]), [("Ana", "Cy", 40.0), ("Ben", "Cy", 115.0)])
        self.assertIn("To settle:", md)

    def test_passport_six_months(self):
        t = self.trip()
        t["documents"] = [{"who": "Ana", "type": "passport", "expires": "2027-05-01"},
                          {"who": "Ben", "type": "passport", "expires": "2030-01-01"},
                          {"type": "visa", "expires": "2026-12-30"}]
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.json")
            dump(t, p)
            w = json.loads(run("trip.py", "check", p, "--today", "2026-12-01"))["warnings"]
        self.assertTrue(any("Ana's passport" in x and "6 months" in x for x in w))
        self.assertFalse(any("Ben's" in x for x in w))
        self.assertTrue(any("visa expires 2026-12-30" in x for x in w))

    def test_ics(self):
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "t.ics")
            run("trip.py", "ics", os.path.join(F, "tokyo-trip.json"), "--out", out)
            with open(out) as f:
                text = f.read()
        self.assertIn("SUMMARY:teamLab Planets", text)
        self.assertIn("SUMMARY:SFO ⇄ HND round trip", text)
        self.assertIn("SUMMARY:Stay: ", text)
        self.assertEqual(text.count("BEGIN:VEVENT"), text.count("END:VEVENT"))

class Packing(unittest.TestCase):
    def items(self, *args):
        return json.loads(run("packing.py", "--json", *args))

    def test_iceland_carry_on_laundry(self):
        x = self.items("--nights", "9", "--climate", "cold", "--rain", "--activities", "hiking,aurora", "--international", "--carry-on", "--laundry", "--flight")
        q = {i["item"].split(" (")[0]: i["qty"] for i in x}
        self.assertEqual(q["Underwear"], 5)
        self.assertLessEqual(q["T-shirts / tops"], 4)
        for need in ("Passport", "Thermal base layers, top and bottom", "Waterproof shell jacket + rain pants", "Headlamp", "Plug adapter for the destination", "Clear quart-size bag, liquids 100 ml / 3.4 oz each"):
            self.assertIn(need, q)
        self.assertNotIn("Sandals", q)

    def test_beach_domestic(self):
        x = self.items("--nights", "4", "--climate", "hot", "--activities", "beach")
        names = [i["item"] for i in x]
        self.assertIn("ID / driver's license", names)
        self.assertIn("Sunscreen", names)
        self.assertNotIn("Passport", names)
        self.assertFalse(any("Thermal" in n for n in names))

    def test_existing_keeps_ticks_and_own_items(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "old.json")
            dump([{"item": "Passport", "group": "Documents & money", "qty": 1, "packed": True},
                  {"item": "Wedding outfit", "group": "Clothes", "qty": 1, "packed": False}], p)
            x = self.items("--nights", "3", "--international", "--existing", p)
        by = {i["item"]: i for i in x}
        self.assertTrue(by["Passport"]["packed"])
        self.assertIn("Wedding outfit", by)



class OnTheRoad(unittest.TestCase):
    def test_today(self):
        x = run("trip.py", "today", TOKYO, "--today", "2026-12-26", "--at", "10:30")
        self.assertIn("Day 3 of 10", x)
        self.assertNotIn("Meiji Shrine", x)
        self.assertIn("**Now** 10:00 Ghibli Museum (not booked yet)", x)
        self.assertIn("Tonight: Hotel Gracery Shinjuku", x)
        x = run("trip.py", "today", TOKYO, "--today", "2026-12-28")
        self.assertIn("no stay saved", x)
        self.assertIn("Shinkansen Tokyo → Kyoto, NOT BOOKED", x)
        self.assertIn("starts in 4 days", run("trip.py", "today", TOKYO, "--today", "2026-12-20"))

    def test_settle_in_two_currencies(self):
        t = {"currency": "USD", "people": ["Ana", "Ben"], "rates": {"jpy": 0.01}, "expenses": [
            {"what": "Dinner", "amount": 10000, "currency": "JPY", "paidBy": "Ana"},
            {"what": "Taxi", "amount": 20, "paidBy": "Ben"},
            {"what": "Tea", "amount": 5, "currency": "EUR", "paidBy": "Ben"}]}
        r = json.loads(run("trip.py", "settle", "-", "--json", stdin=json.dumps(t)))
        self.assertEqual(r["transfers"], [{"from": "Ben", "to": "Ana", "amount": 40.0}])
        self.assertEqual(r["skipped"], ["Tea (no EUR rate)"])
        self.assertIn("Left out: Tea", run("trip.py", "settle", "-", stdin=json.dumps(t)))


class Frontmatter(unittest.TestCase):
    def test_description_can_be_uploaded(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "trip-planner", "SKILL.md"), encoding="utf-8") as f:
            desc = next(l for l in f if l.startswith("description: "))[len("description: "):].strip()
        self.assertLessEqual(len(desc), 1024)
        self.assertNotIn(": ", desc)  # an unquoted colon breaks the YAML header
        self.assertNotRegex(desc, "[<>]")


if __name__ == "__main__":
    unittest.main()
