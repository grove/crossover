import json
from pathlib import Path
import unittest
from unittest.mock import MagicMock

from crossover.experiment import crossovers, measure, run
from crossover.feed import Feed, MAX_K

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"
ORDERS = json.loads((EXAMPLES / "orders.json").read_text())
FEED = Feed.parse(ORDERS)


class ExperimentTests(unittest.TestCase):
    def test_identical_indexes_and_exact_budget(self):
        spec = dict(ORDERS, candidate=ORDERS["baseline"])
        report = run(spec, [100, 1, 0, 1], 1.0)
        self.assertEqual(report["violations"], [])
        self.assertEqual(report["crossovers"], [])
        self.assertEqual([s["k"] for s in report["samples"]], [0, 1, 100])
        for sample in report["samples"]:
            self.assertEqual(sample["ratio"], 1)
            self.assertEqual(sample["plans"]["candidate"], sample["plans"]["baseline"])

    def test_partial_index_has_stable_work_on_sampled_data(self):
        spec = json.loads((EXAMPLES / "partial.json").read_text())
        report = run(spec, [0, 15, MAX_K], 1.0)
        self.assertEqual(report["violations"], [])
        self.assertEqual(len({s["candidate"] for s in report["samples"]}), 1)

    def test_custom_query_and_index_names(self):
        spec = {
            "query": "select ticket from inbox where org=77 and state IN ('new','read') "
                     "order by posted DESC limit 3;",
            "baseline": "create index a on inbox(org, state, posted desc)",
            "candidate": "create index b on inbox(org, posted desc, state)",
            "excluded": "archived",
        }
        report = run(spec, [0, 1000])
        self.assertEqual(report["expected_ids"], [3, 2, 1])
        self.assertIn("inbox", report["schema"])
        self.assertEqual(report["spec"], spec)

    def test_ties_and_nonmonotone_work(self):
        samples = [{"k": k, "baseline": 10, "candidate": cost}
                   for k, cost in enumerate([15, 9, 8, 10, 12, 15, 9, 11])]
        self.assertEqual(crossovers(samples), [{"win": 2, "loss": 4}, {"win": 6, "loss": 7}])

    def test_invalid_specs(self):
        for changes in [
            {"excluded": "open"},
            {"query": ORDERS["query"].replace("LIMIT 10", "LIMIT 0")},
            {"query": ORDERS["query"].replace("SELECT id", "SELECT status")},
            {"query": ORDERS["query"].replace("DESC", "ASC")},
            {"candidate": "CREATE INDEX wrong ON tickets (tenant)"},
            {"candidate": "CREATE INDEX wrong ON orders (tenant); SELECT 1"},
            {"extra": "unrecognized"},
        ]:
            with self.subTest(changes=changes), self.assertRaises(ValueError):
                Feed.parse({**ORDERS, **changes})

    def test_validate_rejects_changed_controls(self):
        rows = FEED.rows(4)
        FEED.validate(rows, 4)
        with self.assertRaisesRegex(ValueError, "wrong number"):
            FEED.validate(rows, 5)
        for index, field, value in [(0, 2, "pending"), (-1, 0, -1), (-1, 3, 0)]:
            corrupted = rows.copy()
            row = list(rows[index])
            row[field] = value
            corrupted[index] = tuple(row)
            with self.subTest(index=index, field=field), self.assertRaises(ValueError):
                FEED.validate(corrupted, 4)


class MeasurementTests(unittest.TestCase):
    def fake_db(self, answers, counts):
        db = MagicMock()
        db.execute.return_value.fetchall.side_effect = answers
        counts = iter(counts)

        def progress(callback, interval):
            if callback is not None:
                for _ in range(next(counts)):
                    callback()

        db.set_progress_handler.side_effect = progress
        return db

    def test_changed_order_rejected_after_warmup(self):
        db = self.fake_db([FEED.expected, FEED.expected[::-1]], [10])
        with self.assertRaisesRegex(ValueError, "ordered result"):
            measure(db, FEED)
        db.set_progress_handler.assert_called_with(None, 0)

    def test_unstable_and_empty_counts_rejected(self):
        for counts in ([10, 11, 10], [0, 0, 0]):
            db = self.fake_db([FEED.expected] * 4, counts)
            with self.subTest(counts=counts), self.assertRaisesRegex(ValueError, "inconclusive"):
                measure(db, FEED)
