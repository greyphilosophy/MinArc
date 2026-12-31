import json
import unittest
from . import joint as j


class JointTests(unittest.TestCase):
    def setUp(self):
        self.d = json.loads((j.r.HERE / "joint.json").read_text())
        self.n = json.loads((j.r.HERE / "joint_native.json").read_text())

    def test_published(self):
        self.assertEqual(j.published()["bytes"], 3141622)

    def test_missing_model(self):
        self.d["full"].pop()
        with self.assertRaises(ValueError):
            j.audit(self.d, self.n)

    def test_cost(self):
        self.d["full"][0]["images"][1]["packed"] += 1
        with self.assertRaises(ValueError):
            j.audit(self.d, self.n)

    def test_trace_only(self):
        self.n["mode"] = "trace"
        with self.assertRaises(ValueError):
            j.audit(self.d, self.n)

    def test_member(self):
        self.n["files"][-1]["size"] -= 1
        with self.assertRaises(ValueError):
            j.audit(self.d, self.n)
