"""Measure actual SQLite queries, then compare only validated runs."""

from contextlib import closing
import math
import sqlite3

from .feed import Feed, MAX_K

DEFAULT_POINTS = (*range(65), 100, 1_000, MAX_K)
REPEATS = 3


def measure(db: sqlite3.Connection, feed: Feed) -> tuple[int, list[str]]:
    plan = [r[3] for r in db.execute("EXPLAIN QUERY PLAN " + feed.query)]
    expected = feed.expected
    if db.execute(feed.query).fetchall() != expected:
        raise ValueError("unexpected ordered result during warm-up")

    def tick():
        nonlocal count
        count += 1
        return 0

    counts = []
    for _ in range(REPEATS):
        count = 0
        db.set_progress_handler(tick, 1)
        try:
            result = db.execute(feed.query).fetchall()
        finally:
            db.set_progress_handler(None, 0)
        if result != expected:
            raise ValueError("unexpected ordered result during measurement")
        counts.append(count)
    if not counts[0] or len(set(counts)) != 1:
        raise ValueError(f"inconclusive SQLite work counts: {counts}")
    return counts[0], plan


def sample(feed: Feed, k: int) -> dict:
    rows = feed.rows(k)
    feed.validate(rows, k)
    result = {"k": k, "plans": {}}
    with closing(sqlite3.connect(":memory:")) as db:
        db.execute(feed.schema)
        db.executemany(f'INSERT INTO "{feed.table}" VALUES (?,?,?,?)', rows)
        db.commit()
        # Preserve the same table and autoindexes, with one trial index at a time.
        for role in ("baseline", "candidate"):
            db.execute("SAVEPOINT trial")
            db.execute(getattr(feed, role))
            result[role], result["plans"][role] = measure(db, feed)
            db.execute("ROLLBACK TO trial")
            db.execute("RELEASE trial")
    result["ratio"] = result["candidate"] / result["baseline"]
    return result


def crossovers(samples: list[dict]) -> list[dict]:
    """Bracket every observed win followed by a loss. Ties are neutral."""
    found = []
    win = None
    for row in samples:
        if row["candidate"] < row["baseline"]:
            win = row["k"]
        elif row["candidate"] > row["baseline"] and win is not None:
            found.append({"win": win, "loss": row["k"]})
            win = None
    return found


def run(spec: dict, points=DEFAULT_POINTS, fail_above: float | None = None) -> dict:
    if fail_above is not None and (not math.isfinite(fail_above) or fail_above <= 0):
        raise ValueError("--fail-above must be a positive finite number")
    feed = Feed.parse(spec)
    points = sorted(set(points))
    if not points or points[0] < 0 or points[-1] > MAX_K:
        raise ValueError(f"choose at least one k in 0..{MAX_K}")
    samples = [sample(feed, k) for k in points]
    failures = [s["k"] for s in samples if fail_above is not None and s["ratio"] > fail_above]
    return {
        "format_version": 1,
        "sqlite_version": sqlite3.sqlite_version,
        "spec": spec,
        "schema": feed.schema,
        "metric": "sqlite_progress_callbacks_interval_1",
        "repeats": REPEATS,
        "excluded_rows_per_tenant": MAX_K,
        "expected_ids": [row[0] for row in feed.expected],
        "samples": samples,
        "crossovers": crossovers(samples),
        "fail_above": fail_above,
        "violations": failures,
    }
