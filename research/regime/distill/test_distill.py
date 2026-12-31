import unittest
from audit import audit, check, read


class Distill(unittest.TestCase):
    def test_receipts(self):
        self.assertEqual(audit(), 571350)

    def test_reject_mutations(self):
        for field in ("cost", "rule", "layout", "replay", "external"):
            with self.subTest(field=field):
                builds = read("links.json")
                layouts = read("build-twice/compact.json")
                replay = read("build-twice/verified.json")
                blob = None
                if field == "cost":
                    builds["build-control"]["packed"] -= 1
                if field == "rule":
                    builds["build-twice"]["rules"][0][1] += 1
                if field == "layout":
                    layouts["rows"].pop()
                if field == "replay":
                    replay["input_sha"] = ""
                if field == "external":
                    blob = bytes(571350)
                with self.assertRaises(ValueError):
                    check(builds, layouts, replay, blob)
