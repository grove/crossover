"""End-to-end checks against the public module entry point."""

import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = "examples/orders.json"


class CliTests(unittest.TestCase):
    def invoke(self, *args, expected=0):
        result = subprocess.run(
            [sys.executable, "-m", "crossover", *args],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=30,
        )
        self.assertEqual(result.returncode, expected, result.stderr or result.stdout)
        if expected == 2:
            self.assertTrue(result.stderr.strip())
            self.assertNotIn("Traceback", result.stderr)
        return result.stdout

    def test_advisory_run_reports_observed_reversal(self):
        report = json.loads(self.invoke(EXAMPLE, "--json", "--at", "0", "--at", "1000"))
        self.assertEqual(report["sqlite_version"], sqlite3.sqlite_version)
        win, loss = report["samples"]
        self.assertEqual([win["k"], loss["k"]], [0, 1000])
        for row in (win, loss):
            for key in ("baseline", "candidate"):
                self.assertIsInstance(row[key], int)
                self.assertGreater(row[key], 0)
        self.assertLess(win["candidate"], win["baseline"])
        self.assertGreater(loss["candidate"], loss["baseline"])
        (crossing,) = report["crossovers"]
        self.assertEqual((crossing["win"], crossing["loss"]), (0, 1000))

    def test_budget_breach_does_not_require_a_prior_win(self):
        output = self.invoke(
            EXAMPLE, "--json", "--at", "1000", "--fail-above", "2", expected=1
        )
        report = json.loads(output)
        self.assertEqual(report["crossovers"], [])
        (row,) = report["samples"]
        self.assertGreater(row["candidate"], 2 * row["baseline"])

    def test_budget_pass_with_text_output(self):
        output = self.invoke(EXAMPLE, "--at", "0", "--fail-above", "2")
        self.assertTrue(output.strip())

    def test_invalid_arguments(self):
        for flag, value in (
            ("--at", "-1"),
            ("--at", "1000000000"),
            ("--at", "1.5"),
            ("--fail-above", "0"),
            ("--fail-above", "nan"),
            ("--fail-above", "inf"),
        ):
            with self.subTest(flag=flag, value=value):
                self.invoke(EXAMPLE, flag, value, expected=2)

    def test_invalid_manifest(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "case.json"
            for content in ("{", "{}"):
                with self.subTest(content=content):
                    path.write_text(content, encoding="utf-8")
                    self.invoke(str(path), expected=2)
