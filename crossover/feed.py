"""Recognize a small feed query and synthesize matched, ordered inputs."""

from dataclasses import dataclass
import re

NAME = r"[A-Za-z_][A-Za-z_0-9]*"
VALUE = r"'[A-Za-z0-9 _-]+'"
VALUES = rf"{VALUE}(?:\s*,\s*{VALUE})*"
COLUMN = rf"{NAME}(?:\s+(?:ASC|DESC))?"
FLAGS = re.IGNORECASE | re.ASCII | re.VERBOSE

# An allowlist for one SQL shape. Let SQLite check the actual column references.
QUERY = re.compile(
    rf"""\s*SELECT\s+(?P<key>{NAME})\s+FROM\s+(?P<table>{NAME})
         \s+WHERE\s+(?P<scope>{NAME})\s*=\s*(?P<tenant>[0-9]+)
         \s+AND\s+(?P<category>{NAME})\s+IN\s*\(\s*(?P<values>{VALUES})\s*\)
         \s+ORDER\s+BY\s+(?P<time>{NAME})\s+DESC
         \s+LIMIT\s+(?P<limit>[0-9]+)\s*;?\s*""",
    FLAGS,
)
INDEX = re.compile(
    rf"""\s*CREATE\s+INDEX\s+{NAME}\s+ON\s+(?P<table>{NAME})
         \s*\(\s*{COLUMN}(?:\s*,\s*{COLUMN})*\s*\)
         (?:\s*WHERE\s+{NAME}\s+IN\s*\(\s*{VALUES}\s*\))?\s*;?\s*""",
    FLAGS,
)

MAX_K = 10_000
Row = tuple[int, int, str, int]


@dataclass(frozen=True)
class Feed:
    query: str
    baseline: str
    candidate: str
    excluded: str
    table: str
    schema: str
    tenant: int
    statuses: tuple[str, ...]
    limit: int

    @classmethod
    def parse(cls, spec: dict) -> "Feed":
        keys = {"query", "baseline", "candidate", "excluded"}
        if not isinstance(spec, dict) or set(spec) != keys or not all(
            isinstance(v, str) and v.strip() for v in spec.values()
        ):
            raise ValueError("expected four strings: query, baseline, candidate, excluded")
        q = QUERY.fullmatch(spec["query"])
        if not q:
            raise ValueError("unsupported query shape (see examples/orders.json)")
        for name in ("baseline", "candidate"):
            index = INDEX.fullmatch(spec[name])
            if not index or index["table"].lower() != q["table"].lower():
                raise ValueError(f"{name} must be a supported CREATE INDEX on {q['table']}")
        columns = q.group("key", "scope", "category", "time")
        if len({c.lower() for c in columns}) != 4:
            raise ValueError("the query requires four distinct columns")
        limit, tenant = int(q["limit"]), int(q["tenant"])
        if not 1 <= limit <= 1000 or tenant >= 2**63 - 1:
            raise ValueError("expected LIMIT 1..1000 and room for a second integer tenant")
        statuses = tuple(s[1:-1] for s in re.findall(VALUE, q["values"]))
        if spec["excluded"] in statuses:
            raise ValueError("excluded must be a value outside the IN filter")
        schema = (
            f'CREATE TABLE "{q["table"]}" ('
            f'"{q["key"]}" INTEGER PRIMARY KEY, "{q["scope"]}" INTEGER NOT NULL, '
            f'"{q["category"]}" TEXT NOT NULL, "{q["time"]}" INTEGER NOT NULL UNIQUE)'
        )
        return cls(**spec, table=q["table"], schema=schema, tenant=tenant,
                   statuses=statuses, limit=limit)

    @property
    def expected(self) -> list[tuple[int]]:
        return [(i,) for i in range(self.limit, 0, -1)]

    def rows(self, k: int) -> list[Row]:
        """Swap timestamps only between excluded rows of the two tenants."""
        if not 0 <= k <= MAX_K:
            raise ValueError(f"k must be between 0 and {MAX_K}")
        rows = [
            (i, self.tenant, self.statuses[(i - 1) % len(self.statuses)], MAX_K + i)
            for i in range(1, self.limit + 1)
        ]
        for i in range(1, MAX_K + 1):
            early, late = i, MAX_K + self.limit + i
            a, b = (late, early) if i <= k else (early, late)
            rows.append((self.limit + i, self.tenant, self.excluded, a))
            rows.append((self.limit + MAX_K + i, self.tenant + 1, self.excluded, b))
        return rows

    def validate(self, rows: list[Row], k: int) -> None:
        """Independently check the fixed rows, marginal counts and perturbation."""
        if len(rows) != 2 * MAX_K + self.limit:
            raise ValueError("fixture changed the row count")
        # Check the fixed identity, tenant and category of every row. The first
        # LIMIT rows are the only matches and keep their timestamps as well.
        for key, row in enumerate(rows, start=1):
            if key <= self.limit:
                status = self.statuses[(key - 1) % len(self.statuses)]
                if row != (key, self.tenant, status, MAX_K + key):
                    raise ValueError("fixture changed an active row")
            else:
                offset = key - self.limit - 1
                tenant = self.tenant + offset % 2
                expected_key = self.limit + offset // 2 + 1 + (offset % 2) * MAX_K
                if row[:3] != (expected_key, tenant, self.excluded):
                    raise ValueError("fixture changed an excluded row's fixed columns")
        if {r[3] for r in rows} != set(range(1, len(rows) + 1)):
            raise ValueError("fixture changed the timestamp distribution")
        newer = sum(t == self.tenant and ts > MAX_K + self.limit for _, t, _, ts in rows)
        if newer != k:
            raise ValueError("fixture moved the wrong number of rows")
