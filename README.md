# Crossover

**Discover the limits of your software before you hit them in production.**

Crossover's goal is to automatically discover the conditions under which
software becomes inefficient, find out where its performance assumptions
break down, and turn those discoveries into reproducible performance checks.

Software can work correctly and still become prohibitively slow or expensive
as data grows, workloads change, or concurrent users compete for resources.
An optimization that works today may make things worse tomorrow. Crossover
aims to identify those conditions before they become production problems.

## Why not just use a coding agent?

**Crossover is an experimental engine for coding agents, not another coding
agent.** An agent can write benchmarks, make hypotheses and interpret
results. It can even build its own experimental machinery. But it has to
rebuild and validate that machinery for each new problem if no reusable
engine exists.

Crossover's job is to provide that missing machinery: software that can
systematically vary workload conditions, enforce experimental controls,
measure costs, verify observed results, locate performance boundaries and
replay the evidence without relying on an LLM's judgment.

| Coding agent alone | Coding agent with Crossover |
| --- | --- |
| Writes problem-specific benchmarks | Uses a reusable experiment specification and runner |
| Chooses individual scenarios to try | Searches a defined workload space within a budget |
| Interprets measurements | Gets validated measurements, observed boundary brackets and coverage |
| Writes a performance review | Saves replayable evidence and executable performance contracts |
| Must rebuild the process on the next change | Reuses experiments, engine adapters and contracts |

The goal is a tool that lets agents discover and substantiate performance
failures they would otherwise miss, with less bespoke code and fewer
unreliable conclusions. Those advantages must be demonstrated against a
capable agent using ordinary tools, not assumed.

Crossover must work with different agents or no agent at all. Once an
experiment is specified, its execution, validation and evidence generation
should not require an LLM. Deterministic measurements should be preferred;
noisy measurements require explicit uncertainty and repeatability checks.

**Product test:** if Crossover merely wraps an agent that writes and runs
benchmarks, it has failed. Its value must reside in the reusable
mathematical and experimental engines and accumulated executable evidence.

See [technical design](docs/design.md), the [implementation roadmap](docs/roadmap.md)
and the [evaluation plan](docs/evaluation.md) for the architecture, development
sequence and test of Crossover's advantage over a coding agent alone.

## How it should work

Point Crossover at a codebase or a proposed change. Coding agents and
specialized analysis and measurement engines work together to:

1. **Discover assumptions.** Identify what the software implicitly assumes
   about data size, distribution, access patterns, concurrency and resources.
2. **Formalize performance invariants.** Where possible, express resource
   assumptions as mathematical properties over an explicit workload domain.
   Use a solver to derive bounds or find counterexamples in that model.
3. **Design and run experiments.** Realize those counterexamples as concrete
   workloads, explore other conditions independently, and measure actual
   cost while checking experimental controls and correctness.
4. **Find the boundaries.** Compare predictions with actual measurements and
   identify when work, memory, I/O, latency or cost grows unexpectedly, or
   when an optimization becomes a net regression.
5. **Preserve the evidence.** Produce reproducible experiments and executable
   performance contracts that can be rerun as the code and workloads evolve.

For example, a performance invariant might say that query work must not
increase as unrelated historical records grow. A mathematical engine like
[Z3](https://github.com/Z3Prover/z3) can identify a violation of the proposed
cost model. Crossover then constructs matched workloads and tests the real
implementation. If the measurements disagree with the model, Crossover
records the discrepancy rather than treating the model as ground truth.

A mathematical proof about an abstraction is not automatically a proof
about the implementation. Reports will distinguish proven model claims,
experimentally verified observations, predictions and unknowns. Formal
reasoning is optional when meaningful models are unavailable.

The agent proposes what to investigate; the engines establish what can be
supported by evidence. The objective is not another AI-generated code review
or a collection of predefined benchmarks. It is a system that actively
discovers *which conditions matter*, tests its hypotheses, and makes the
findings repeatable. It should report the limits of its evidence rather than
claim that every possible workload has been checked.

The long-term vision is language- and technology-agnostic: algorithms,
databases, distributed systems and other software whose cost depends on
the conditions in which it runs.

## Current status

Crossover is an early proof of concept, not yet an autonomous performance
discovery system. Its first experiment compares two SQLite indexes under
controlled changes in data distribution.

An index that avoids a sort can make a query cheaper. What if the rows you
want are buried beneath thousands of recent rows that don't match?

Crossover runs the same query against two indexes on controlled synthetic
datasets. It checks the answer at every step and reports where the proposed
index goes from doing less work to doing more.

This is one concrete demonstration of the larger idea. The experiment
runner exists today; the generic experiment core, formal model and solver
integration, witness realization, adaptive search, and automatic discovery
of performance assumptions remain to be developed.

## Try it

From a checkout, use Python 3.10+ with SQLite. No database server, account,
or third-party runtime dependencies are needed.

```sh
python3 -m crossover examples/orders.json
```

The example asks for a tenant's ten most recent open or pending orders.
Only the number of **newer closed orders** for that tenant changes. Here
are selected results from SQLite 3.55.0. Counts and plans can vary by build.

| Newer closed orders (k) | Original index | Reordered index | Reordered / original |
| ---: | ---: | ---: | ---: |
| 0 | 155 | 84 | 0.54× |
| 14 | 155 | 154 | 0.99× |
| 15 | 155 | 159 | 1.03× |
| 100 | 155 | 584 | 3.77× |
| 10,000 | 155 | 50,084 | 323.12× |

The original index groups orders by status, then sorts the matches. The
candidate reads newest first and skips closed orders until it has ten matches.
Both returned the same ten IDs in the same order. The counts approximate
SQLite virtual machine work, **not elapsed time**.

```sh
# Reproduce the two sides of the observed crossover
python3 -m crossover examples/orders.json --at 14 --at 15

# Try an index containing only active orders
python3 -m crossover examples/partial.json

# Collect every measurement, query plan and result expectation
python3 -m crossover examples/orders.json --json > report.json

# Optional regression check: this example intentionally exits 1
python3 -m crossover examples/orders.json --fail-above 2
```

For a standalone command, install with `python3 -m pip install .` in a
virtual environment and run `crossover examples/orders.json`.

## Try a different query

Copy [orders.json](examples/orders.json) and change these four fields:

```json
{
  "query": "SELECT ticket FROM inbox WHERE org = 7 AND state IN ('new', 'read') ORDER BY posted DESC LIMIT 20",
  "baseline": "CREATE INDEX by_state ON inbox (org, state, posted DESC)",
  "candidate": "CREATE INDEX by_time ON inbox (org, posted DESC, state)",
  "excluded": "archived"
}
```

This prototype supports the query shape shown above. Use four distinct,
unquoted ASCII identifiers for the integer primary key, tenant, category
and unique integer timestamp. Use a nonnegative integer tenant, a list
of simple single-quoted text values and a limit from 1 to 1,000. The
excluded value must be outside that list. Indexes may use those columns,
optional ASC/DESC and an optional WHERE column IN (...) predicate. The
[partial index](examples/partial.json) illustrates this last option.
Unsupported query shapes are rejected.

## Reading the evidence

- **Controls.** Each in-memory database contains exactly LIMIT matching
  rows and 10,000 excluded rows per tenant for two tenants. Only the first
  tenant has matches. Swapping timestamps between excluded rows keeps each
  column's overall value distribution, the matching rows and their order
  fixed. The generator checks those controls before each trial.
- **Measurement.** One index is installed at a time on the same table.
  Crossover warms the query and counts [SQLite progress callbacks](https://sqlite.org/c3ref/progress_handler.html)
  at interval one on three executions. Each must match the expected ordered
  IDs. A changed answer or inconsistent counts invalidate the run.
- **Coverage.** The default sweep checks every integer from 0 through 64,
  then 100, 1,000 and 10,000. Repeat `--at K` to replace this sweep with
  selected points in 0..10,000. A crossover brackets an observed win and
  subsequent loss. Ties are neutral. Unsampled points remain unknown.
- **Exit codes.** By default a completed report exits 0. With
  `--fail-above R`, any sampled candidate/baseline ratio strictly greater
  than R exits 1, even without a prior win. Input and measurement errors
  exit 2. A successful report does not certify unseen workloads.

## Scope and next steps

The workload hypothesis is built in. Crossover extracts column roles from
the query and generates the experiment. It does not yet discover arbitrary
performance assumptions, connect to PostgreSQL, or measure writes, storage
or production latency. A partial index that wins here may be a poor fit for
other queries.

The next milestone is a reusable experiment core, followed by a small
Z3-backed model checker and an end-to-end loop that realizes mathematical
counterexamples as controlled SQLite experiments. Adaptive search,
replayable contracts, PostgreSQL portability and agent integration follow.
The [implementation roadmap](docs/roadmap.md) includes acceptance gates
for each milestone; the [design](docs/design.md) and
[evaluation plan](docs/evaluation.md) specify how the capabilities should
be tested.

## Development

```sh
python3 -m unittest discover -v
```

[Apache License 2.0](LICENSE)
