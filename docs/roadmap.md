# Implementation roadmap

Status: planned work unless explicitly labeled implemented. This roadmap
sequences the development of an agent-independent performance verification
engine, not a particular agent framework. The technical contract is in
[design.md](design.md); [evaluation.md](evaluation.md) defines the product
success test.

## Guiding priorities

- Make the model-to-experiment loop work end to end on one narrow example
  before expanding the number of backends.
- Reuse existing mathematical engines; invest in the workload realization,
  boundary exploration, evidence and contract layers that connect them.
- Preserve a useful empirical-only path. A model is an optional source of
  hypotheses and formal claims, not a prerequisite for benchmarking.
- Prefer repeatable work metrics, explicit limitations and independently
  executable artifacts. Do not claim a proof of real implementation
  behavior from a proof of an approximate model.
- Each milestone must leave something runnable and testable without an
  LLM. Dependencies are justified by working use cases, not by adding
  impressive names to the architecture.

## M0 — Existing SQLite proof of concept (implemented)

Controlled SQLite data generation, baseline/candidate index comparison,
ordered-result checks, repeated progress-callback counts, fixed sampling,
observed crossover brackets and optional sampled ratio budget. Preserve
the current examples, CLI behavior and tests.

Not implemented: generic workload families, mathematical verification,
adaptive exploration, a general artifact/contract protocol, PostgreSQL or
agent-driven discovery.

## M1 — Shared specification and experiment core (next)

Extract the current SQLite experiment into reusable primitives without
changing the meaning of the measurements. Define:

- A versioned experiment specification with workload dimensions, domains,
  constraints, controls, correctness expectations, variants, metric
  identifiers and units, budgets and optional formal model.
- A backend adapter protocol for workload realization, controlled
  execution, checking, measurement and cleanup.
- A shared search interface and structured evidence with coordinates,
  invalid/inconclusive cases, measurement scope and termination reason.
- An engine-independent contract representation with explicit pass,
  violation, invalid and inconclusive outcomes.

**Acceptance gate:** existing CLI and tests still pass; a second small,
materially different workload (e.g. two in-memory algorithms measured by
explicit operation counters) uses the same orchestration and evidence
logic; invalid controls or incorrect outputs cannot yield a passing
performance comparison. No new external service or LLM is needed.

## M2 — First mathematical backend (Z3)

Add a narrow, validated model language with bounded integer dimensions,
Boolean constraints and exact affine/piecewise-affine resource expressions.
Implement the Z3 adapter for domain feasibility, invariant checking and
counterexample generation. Record normalized solver inputs, model
identities, assumptions, versions, results and witnesses. Use an optional
dependency so empirical-only use still works without the solver.

Initial claims: a cost bound, candidate versus baseline inequality,
and resource independence (using two matched symbolic coordinates).
Support explicit UNKNOWN and finite budgets. Start with exact discrete
thresholds, not general nonlinear optimization.

**Acceptance gate:** known satisfiable and unsatisfiable cases, an
inconsistent/empty domain, ties, nonmonotonic piecewise costs and
inconclusive solver outcomes have tests. The illustrative SQLite model
from the design yields a smallest modeled violating integer of 15,
with both a satisfying witness and an exclusion of all smaller
violating values. No model result is labeled proof of real SQLite
behavior. Missing solver dependency is explicit when formal checks are
requested and does not break the empirical path.

## M3 — Formal-to-concrete witness realization and model validation

Connect solver witnesses to the workload engine and execute the actual
implementation. Verify that each concrete input realizes the specified
coordinates, preserves controls and returns the expected results. Compare
measurements with predictions using the declared mapping and tolerance.

Use [Hypothesis](https://hypothesis.readthedocs.io/) as an optional
development/integration dependency for controlled variation and reduced
counterexamples once the workload protocol supports this. Store realized
input identity and replay data. Select independent validation cases,
including endpoints and points not used to build a model.

**Acceptance gate:** an end-to-end command on the original SQLite
example records separate model proof/counterexample and observed
boundary claims, and verifies the actual counts near the predicted
boundary on the test environment. A deliberately incorrect model and
an unrealizable witness are both handled without a false implementation
claim. A changed query result or broken control invalidates the
comparison. A replay requires no LLM.

This is the first meaningful demonstration of Crossover as a
mathematical-plus-experimental engine rather than a benchmark wrapper.

## M4 — Adaptive boundary discovery

Combine solver-directed exploration with model-independent search.
Use deterministic fixed sweeps as a reference; add bounded coarse-to-fine
refinement, explicit coverage, and budget enforcement. Preserve ties,
multiple crossings, nonmonotonic domains and unresolved intervals.
Use SciPy selectively only if a measured need for numerical optimization,
sampling or analysis justifies the dependency.

**Acceptance gate:** on reference functions with known boundaries, compare
model-guided search, model-free adaptive search and fixed sweeps using
identical measurement budgets. Quantify sample savings, bracket fidelity
and missed crossings. Include cases where a wrong model would hide a
regression if only its predicted points were sampled. Prove no global
claims from sparse sampling; report remaining unknowns.

## M5 — Evidence, replay and performance contracts

Harden the versioned artifacts from earlier milestones. Persist model
claims, solver witnesses, workloads, observations, provenance,
environment versions, search decisions, coverage and uncertainty.
Materialize reviewed findings as executable contracts that distinguish
replaying an original result from checking a new code revision. Keep the
original artifacts immutable across changed assumptions.

**Acceptance gate:** an independently started process can replay an
experiment without an LLM and detect a deliberate performance regression
using a saved contract. Changed environments or unsupported capabilities
are explicitly handled. Invalid/inconclusive evidence never becomes a
passing contract. Demonstrate empirical-only and formal-plus-empirical
reports with separate outcomes.

## M6 — Backend and workload portability

Add PostgreSQL on disposable test instances, using native execution plan
and buffer instrumentation. Replay the matched SQLite workload shape
where practical, preserving semantic controls but not claiming identical
metric units. Extend to another material workload family (beyond index
selection), using the same specification, orchestration, formal backend,
search, evidence and replay interfaces.

**Acceptance gate:** document metric semantics and version requirements;
reproduce valid findings on both database engines and an additional
workload family; quantify the amount of reused machinery versus adapter
code. Keep the solver and runtime backends independent. No claim that
SQLite operation proxies correspond to PostgreSQL buffer or row counts.

## M7 — Agent integration and comparative evaluation

Expose a stable CLI and machine-readable interface for proposing
specifications, running formal checks and experiments, inspecting evidence
and replaying contracts. Let any coding agent or human perform the
hypothesis/model revision loop outside the engine.

Compare capable agents using ordinary tools, agents using Crossover's
empirical-only mode, and agents using the full mathematical-plus-empirical
engine under comparable budgets, as described in the evaluation plan.

**Acceptance gate:** demonstrate a material, predeclared advantage on
held-out tasks (discovery, validity, cost or reproducibility) without
degrading correctness or misclassifying model claims. Test failure and
no-boundary cases too. If the engine does not add value over ordinary
agent workflows, improve its reusable primitives or narrow the scope.

## Later research tracks (not commitments)

- TLC/TLA+ adapters for bounded concurrency and distributed-system models
  with explicit resource counters.
- KoAT and RaML adapters where their supported program abstractions and
  resource semantics are appropriate.
- Multi-dimensional constrained search, probabilistic or noisy resource
  models, and uncertainty-aware statistical validation.
- Stronger model-to-code correspondence, including verified abstractions
  or independently checked certificates where realistic.

Each should have a demonstrated workload, an explicit semantics mapping,
a finite resource budget and an independently testable value proposition
before becoming a core dependency. None is required to ship the first
formal-plus-empirical workflow.

## What to build next

M1, then M2 and M3. Do not begin by integrating every solver, rewriting
the runner around an LLM or building a general-purpose formal language.
The near-term target is a working reusable interface that takes a formal
performance invariant, derives a model counterexample, runs a matching
controlled experiment on the real software, and saves both evidence
types without confusing them.
