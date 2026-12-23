"""Command line and human-readable reporting."""

import argparse
import json
from pathlib import Path
import sqlite3
import sys

from .experiment import DEFAULT_POINTS, run


def render(report: dict) -> str:
    rows = report["samples"]
    worst = max(rows, key=lambda r: r["ratio"])
    lines = [
        f"Crossover  |  SQLite {report['sqlite_version']}  |  {len(rows)} matched datasets",
        report["spec"]["query"],
        "",
        f"Each index returned the same {len(report['expected_ids'])} IDs in order.",
        "k = excluded rows newer than all matches for this tenant.",
        "Counts approximate SQLite VM work, not elapsed time.",
        "",
    ]
    show = {rows[0]["k"], rows[-1]["k"], worst["k"], 10, 100, 1000}
    for change in report["crossovers"]:
        win, loss = change["win"], change["loss"]
        show.update([win, loss])
        lines.append(f"Crossover observed: candidate wins at k={win}, loses at k={loss}.")
    if not report["crossovers"]:
        lines.append("No win followed by a loss at the sampled points.")
    lines.append(f"Highest observed candidate/baseline: {worst['ratio']:.3f}x at k={worst['k']}.")
    if report["fail_above"] is not None:
        failures = report["violations"]
        if failures:
            show.add(failures[0])
            lines.append(f"Budget exceeded at {len(failures)} points, first observed at k={failures[0]}.")
        else:
            lines.append("Within budget at every sampled point.")

    lines.extend(["", "       k    baseline   candidate    ratio"])
    for r in rows:
        if len(rows) <= 12 or r["k"] in show:
            lines.append(f"{r['k']:8}  {r['baseline']:10}  {r['candidate']:10}  {r['ratio']:7.3f}x")
    if len(rows) > 12:
        lines.append("Selected rows shown. Use --json for every measurement and plan.")
    lines.append(f"\nPlans at k={worst['k']}")
    for label, details in worst["plans"].items():
        lines.append(f"  {label:<10} " + " / ".join(details))
    return "\n".join(lines)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Compare two SQLite indexes on a synthetic filtered feed."
    )
    parser.add_argument("experiment", type=Path, help="JSON experiment, e.g. examples/orders.json")
    parser.add_argument("--at", action="append", type=int, metavar="K",
                        help="only test this number of newer excluded rows (repeatable)")
    parser.add_argument("--fail-above", type=float, metavar="RATIO",
                        help="exit 1 if candidate work exceeds RATIO times baseline work")
    parser.add_argument("--json", action="store_true", help="emit the complete machine-readable report")
    args = parser.parse_args(argv)
    try:
        spec = json.loads(args.experiment.read_text(encoding="utf-8"))
        report = run(spec, args.at or DEFAULT_POINTS, args.fail_above)
    except (OSError, ValueError, sqlite3.Error) as exc:
        print(f"crossover: {exc}", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2) if args.json else render(report))
    return 1 if report["violations"] else 0


if __name__ == "__main__":
    sys.exit(main())
