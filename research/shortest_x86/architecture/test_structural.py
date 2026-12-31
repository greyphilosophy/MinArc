import copy
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from structural import ROOT, PLANS, generate
from runner import need


def audit(report):
    need(report["plans"] == json.loads(json.dumps(PLANS)), "plan order")
    bits = report["bits"]
    need(len(bits) == len(PLANS) and all(type(n) is int and n > 0 for n in bits),
         "invalid screen")
    rows = report["rows"]
    control = json.loads((ROOT/"report.json").read_text())
    need(rows[0] == next(r for r in control["prices"] if r["name"] == "10/2"),
         "wrong baseline")
    order = sorted(range(1, len(bits)), key=bits.__getitem__)
    need([r["name"] for r in rows[1:]] == [f"{i}/2" for i in order], "coverage")
    for r in rows[1:]:
        need(r["inner"] == r["handoff"], "bad handoff")
        need(r["pic"] == 18253 and r["total"] ==
             1082 + 37781 + 4573 + r["pic"] + r["packed"] + r["main"], "bill")
    need(report["winner"] == min(rows, key=lambda r: r["total"])["name"], "minimum")


class StructuralTests(unittest.TestCase):
    def test_grammar(self):
        self.assertEqual(len(set(PLANS)), 9)
        with self.assertRaises(ValueError):
            generate("", (65, 66, "unknown"))

    def test_receipts(self):
        data = json.loads((ROOT/"structural.json").read_text())
        audit(data)
        for key in ("main", "packed", "pic", "total", "handoff", "name"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                bad = copy.deepcopy(data)
                bad["rows"][1][key] = 0
                audit(bad)
        with self.assertRaises(ValueError):
            audit(dict(data, rows=data["rows"][:-1]))
        with self.assertRaises(ValueError):
            audit(dict(data, winner="unknown"))

    def test_state_generation(self):
        # Minimal upstream code containing the unique graph rewrite sites.
        seed = """U fails=0,hist=0,guess;
        U idx[]={577+(hist&255)};
        for(int k=0;k<Channels;k++)z+=a[k]*features[k];
        U v=U(prob*32768);
        void learn(U y){"""
        headers = [generate(seed, p) for p in PLANS]
        self.assertEqual(len(set(headers)), 9)
        self.assertNotIn("nest", headers[0])
        for (_, _, route), header in zip(PLANS[1:], headers[1:]):
            self.assertEqual(header.count("if(prefix==1)"), 1)
            self.assertIn("U c=hist&255", header)
            if route == "history":
                self.assertIn("577+((hist^(nest<<7))&255)", header)
            else:
                self.assertIn("correction[2][16]", header)
                self.assertIn("active=correction[nest&1]", header)
