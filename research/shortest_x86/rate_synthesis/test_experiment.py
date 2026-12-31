"""Exercise the research driver without launching native executables."""
import unittest
from pathlib import Path
from unittest.mock import patch

import experiment
import verify_record
from link import for_stream


class ExperimentTests(unittest.TestCase):
    def test_reproduce_archived_sources_and_certificate(self):
        verify_record.verify()

    def test_reject_ambiguous_pointer(self):
        for source in ("", "bbStart=packet+539607;" * 2):
            with self.assertRaises(ValueError):
                for_stream(source, 100)

    def test_order_workers_and_inputs(self):
        cache, corpus = Path("signals"), Path("calgary")
        with patch.object(experiment, "batch") as batch:
            experiment.run(cache, corpus)
        self.assertEqual([(call.args[0], len(call.args[1]), call.args[2])
                          for call in batch.call_args_list],
                         [("control", 1, 1), ("learned", 6, 3), ("shared", 4, 2)])
        for call in batch.call_args_list:
            self.assertEqual(call.kwargs, {"cache": cache, "corpus": corpus})
            expected = verify_record.load(Path("out") / (call.args[0] + ".json"))
            self.assertEqual(call.args[1], [row["plan"] for row in expected["rows"]])

    def test_reject_reordered_ledger(self):
        def load(path):
            data = verify_record.load(path)
            data["rows"].reverse()
            return data

        with self.assertRaisesRegex(ValueError, "learned"):
            experiment.records(load, Path("out"))
