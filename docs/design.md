# Technical design: a performance verification engine for coding agents

Status: proposed architecture. Only the SQLite proof of concept in the
README is implemented today.

## Design objective

Crossover should compound the value of a coding agent by giving it a
reusable, independently executable way to investigate the conditions under
which software becomes inefficient. An agent supplies domain knowledge and
hypotheses; Crossover supplies the experimental machinery. A different
agent, or a human, must be able to use the same machinery.

This is not a claim that agents cannot write such software. The point is
that the engine must provide capabilities that are expensive to reconstruct,
validate and maintain from scratch for every codebase. An LLM prompt,
benchmark wrapper or collection of agent recipes is not sufficient.

Crossover combines two independent forms of evidence: mathematical reasoning
about explicit performance models, and controlled experiments on the actual
implementation. Neither replaces the other. Its distinctive capability is
the reusable loop between the two: formal counterexample search, concrete
workload construction, measurement, model validation and replayable contracts.

## Division of responsibility

| Agent or human | Crossover engine |
| --- | --- |
| Understand implementation and intended workload | Validate a machine-readable experiment specification |
| Propose performance invariants, cost models, dimensions and controls | Validate the model and generate or validate matched workloads |
| Explain why a model approximates the implementation | Check mathematical claims and test model predictions against measurements |
| Select expected behavior or a semantic oracle | Execute and enforce declared correctness checks |
| Choose metrics, budgets and meaningful tolerances | Measure, search, compare and report coverage |
| Explain findings and propose changes | Preserve evidence and replay contracts without an LLM |

The engine does not infer universal correctness from equal outputs, invent
missing resource budgets or silently accept unverifiable assumptions.
Agents may propose new adapters, oracles or generators, but these are
ordinary code that must be reviewed, versioned and validated. Crossover
does not treat an agent's explanation as experimental evidence.

## The reusable core

The following are proposed components, with backend-neutral interfaces
where feasible. Each should have a standalone, testable implementation.

### 1. Experiment specification

A structured specification describes the subject and comparison variants,
one or more workload dimensions and their domains, a generator, declared
controls, correctness oracle, measurement metrics, search budget and
decision criteria. Examples of dimensions include data volume, cardinality,
skew, selectivity, working-set size and contention.

Make assumptions explicit. An experiment should define both what may vary
and what must remain fixed. Reject unsupported or contradictory
specifications rather than silently falling back to an ordinary benchmark.
Record the exact versions of any custom components.

Allow an optional, typed formal resource model and a performance invariant
alongside the empirical specification. The same declared dimensions,
constraints, metric identities and units must be used by both, with any
translation or approximation made explicit. See the formal reasoning
section below. Experiments without a model remain first-class.

### 2. Controlled workload engine

Generate reproducible workload instances from resolved coordinates and
seeds, and validate the declared control conditions. When comparing two
implementations at one coordinate, give both equivalent inputs and initial
state. Where the controls are unsatisfiable, record that coordinate as
invalid instead of treating it as evidence.

Provide reusable generators and control checks rather than requiring an
agent to hand-code every fixture. Support adapter-provided generators for
domain-specific cases. Property-based input generation (initially
[Hypothesis](https://hypothesis.readthedocs.io/)) can diversify realizations
and simplify failing cases, subject to the same constraints and controls.
Persist the concrete input or sufficient replay data; a random seed alone
is not a portable guarantee across generator versions. Any simplification
must retain the property violation, workload constraints and controls. Preserve workload identity and configuration so an
experiment can be reconstructed.

### 3. Execution, correctness and measurement engine

Use isolated, authorized test environments with explicit execution and
resource budgets. Adapters prepare inputs, execute the subject, check
declared expectations, collect metrics and clean up. Start with counters
such as work units and rows visited where repeatable; separately label
noisy measurements such as elapsed time and peak memory.

Compare only equivalent, valid observations. A result mismatch, violated
control, timeout, unsupported operation or unreliable measurement must not
be counted as a successful performance comparison. Record failures and
their reasons; do not erase them from the evidence.

Use exact comparisons for stable counters. For noisy metrics, predeclare
repeat counts or stopping rules, tolerances, aggregation and uncertainty
handling. Distinguish a directional difference from an inconclusive result.
An observed equivalence to a baseline is not proof that either
implementation is correct on every input.

### 4. Workload-space exploration and boundary search

Treat experiments as a search over conditions, not merely a list of
benchmark invocations. Provide reusable search policies that choose sample
points, update their next choices from measurements, refine observed
crossovers, seek anomalous growth and stop within budget.

Begin with systematic one-dimensional sweeps and bounded refinement.
Support multiple dimensions only when the engine can describe what was
covered. Do not assume monotonicity unless it is an explicit, justified
property of the experiment; sparse samples can miss additional crossings.
Report tested points, invalid and inconclusive points, remaining gaps,
and observed brackets, not invented exact thresholds or global guarantees.

Formal counterexamples and predicted boundaries may guide this search, but
must not substitute for coverage. Mix model-directed points with independent
exploration so a wrong cost model does not hide real regressions. Refine
observed brackets, and require a monotonicity justification before using a
binary search to claim a first or unique crossing.

The search policy must be reproducible given the same observations and
configuration. Its decisions must not depend on an LLM's interpretation.
Solver witnesses can vary across versions; persist selected witnesses and
decisions so a replay need not rediscover the same solver output.

### 5. Evidence and performance contracts

Emit structured, versioned reports that contain the resolved specification,
environment and adapter identity, sample coordinates, control and
correctness outcomes, raw measurements, search decisions, uncertainty,
boundary brackets and termination reason. For formal claims also preserve the model and its
assumptions, metric mapping, solver input/version/options, outcomes,
witnesses, model agreement checks and links to the concrete experiments.

Make reports replayable. Convert a validated finding into an executable
contract with explicit workload coordinates or domains, metrics and
thresholds. Rerun that contract independently of the original agent.
Distinguish reproducing an original experiment from intentionally testing
a changed implementation or environment. Preserve original evidence rather
than overwriting it when assumptions or measurements change.

Support CI-friendly statuses that distinguish pass, violation, invalid
and inconclusive. Do not let a missing measurement become a passing
contract.

## Formal performance reasoning

A **performance invariant** is a resource property that is required to hold
over a defined workload domain, subject to stated assumptions. A
correctness invariant says that a result or state must be valid; a
performance invariant says that a valid execution must not exceed a
resource bound, lose an intended optimization, or depend unnecessarily on
an unrelated workload dimension.

Examples:

- Query work is independent of the number of unrelated historical records
  when the relevant input and other controls are held fixed.
- A candidate algorithm uses no more than twice the baseline's work for
  inputs in a specified domain.
- Memory consumption stays below a specified bound for a given maximum
  working set.
- A modeled distributed operation sends at most a specified number of
  messages under the stated failure and scheduling assumptions.

These are candidate properties to investigate, not universal requirements
of all software. A cost function may describe operations, allocations,
network messages or another count with well-defined semantics. A ratio
contract must define the admissible denominator (or use a difference or
absolute budget where the baseline can be zero). Independence properties
can compare two allowed workloads that have equal controlled dimensions
but differ in the dimension under investigation.

### Solver interface and semantics

Start with [Z3](https://github.com/Z3Prover/z3) through a solver adapter.
The initial formal language should be deliberately small: bounded integer
workload dimensions, Boolean constraints, comparisons and exact integer or
rational affine/piecewise-affine cost expressions. Use a validated,
versioned, typed representation, not arbitrary agent-authored executable
code or unrestricted solver scripts. Require explicit domain, units,
assumptions, metric mapping and claim. Extend the language only as cases
justify it.

For a domain D, assumptions A and invariant P:

1. Check that D and A are jointly satisfiable. An empty or contradictory
   domain is invalid, not a meaningful proof.
2. Ask the solver whether D AND A AND NOT P is satisfiable.
3. If SAT, obtain a candidate counterexample and independently check that
   it satisfies the domain, assumptions and negated claim. A solver
   witness is a witness for the formal model only.
4. If UNSAT, record that P holds throughout the stated formal domain,
   conditional on the model and trusted solver. Do not claim an
   independently checked proof certificate unless one was actually
   produced and checked.
5. If UNKNOWN, timed out, unsupported or budget-exhausted, record that
   formal reasoning was inconclusive. Never promote it to a proof.

For optimization or exact threshold claims, require a witness and a
separate check that a better feasible value cannot exist within the
stated domain (or otherwise report a bound). Use explicit budgets and
record solver version, normalized formula, options, outcome and witness.
Solver success says nothing about whether the model accurately describes
the actual implementation.

### Model-to-measurement feedback loop

The agent or human proposes a formal model, its connection to real
instrumentation and a performance invariant. Crossover checks the
invariant, turns candidate counterexamples into concrete workload
coordinates and exercises the actual implementations.

For each witness, the workload engine must establish that the modeled
coordinates can be realized by a valid input satisfying the experimental
controls. If this fails, mark the witness unrealized; it is not an
implementation regression. Only compare measured costs after independent
correctness and control checks pass.

Compare predictions against observations using the stated metric mapping
and predeclared tolerance. A formal resource bound and an empirical
measurement of a different resource are not interchangeable. If the
prediction is contradicted, retain the observation, flag the model as
inconsistent with that evidence, and do not transfer the formal conclusion
to the implementation. A later agent or human may propose a revised
model; version it and repeat the check, retaining the prior evidence.
The core must support this loop with or without an LLM; it does not need
to infer a correct model automatically.

Validation includes independently chosen points not used to construct or
calibrate the model. Agreement at sampled points increases confidence in
its usefulness but does not prove model-to-code correspondence. Judicious
model-guided experiments should reduce the sampling cost without hiding
unexpected behavior.

### Reference case: SQLite index comparison

Use the existing experiment as the first end-to-end demonstration.
Its controlled workload varies k, the number of newer closed orders,
while preserving the matching rows and their order. A deliberately
illustrative model suggested by the existing measurements is:

    k: integer, 0 <= k <= 10000
    baseline(k) = 155
    candidate(k) = 84 + 5*k
    invariant: candidate(k) <= baseline(k)

For this model, a solver can establish that the invariant holds through
k = 14, and that k = 15 is the smallest violating integer in the declared
domain. These equations are illustrative approximations suggested by
observations, not proven SQLite instruction semantics. The actual metric
is SQLite progress callbacks, an approximation of virtual-machine work,
not wall-clock time.

Crossover should generate realizations at k = 14 and 15, check matching
ordered results and controls, run both variants, and report their
observed costs. Test additional independent coordinates, including
domain endpoints. The existing README reports counts of 155 vs. 154 and
155 vs. 159 at the two boundary points on its stated SQLite build.
Different environments may disagree; the prescribed response is to
report the discrepancy, not force the data to match the model.

The result is two linked but separate claims: an exact boundary in the
formal model and an experimentally observed bracket in the real system.

### Evidence classes and trust boundary

Every conclusion carries its scope, provenance and an explicit status:

| Evidence class | Meaning |
| --- | --- |
| Proven (model) | Property holds in the stated formal model and domain under the recorded assumptions; identify the trusted solver or checked certificate. |
| Verified experimentally | A finding is supported by valid actual executions at explicitly listed coordinates under recorded conditions and uncertainty. |
| Predicted | Derived from an unvalidated model, extrapolation or proposed witness; not yet verified on the implementation. |
| Unknown / inconclusive | Insufficient information, unsupported reasoning, failed realization, unstable measurement or exhausted budget. |

A model counterexample may itself be verified mathematically for the
model, while still only predicting an implementation failure. Record
model-check outcomes (holds, counterexample, unknown), experiment outcomes
(pass, violation, invalid, inconclusive), and model agreement or
disagreement separately; don't collapse them into one confidence score.
Report raw evidence for contradictory findings. A formal claim about the
actual code would require a separately established correspondence to the
formal semantics; sampled agreement is not that correspondence.

### Existing engines and Crossover-owned capabilities

Reuse mathematical and measurement engines through narrow adapters rather
than implement general-purpose solvers or model checkers.

| Engine | Role | Integration priority |
| --- | --- | --- |
| [Z3](https://github.com/Z3Prover/z3) | Satisfiability, resource constraints, counterexamples and model thresholds | First formal backend |
| [Hypothesis](https://hypothesis.readthedocs.io/) | Property-based workload variation and reduction | Early controlled-generator integration |
| Native SQLite instrumentation | Actual repeatable work proxy and result checking | Existing adapter |
| [PostgreSQL EXPLAIN](https://www.postgresql.org/docs/current/sql-explain.html) | Actual rows returned, rows filtered where available, loops and buffers; metrics kept distinct | First database portability target |
| [SciPy](https://docs.scipy.org/doc/scipy/) | Numerical analysis, optimization and sampling where appropriate | Optional after simple search policies are measured |
| [TLC / TLA+](https://github.com/tlaplus/tlaplus) | Finite-state system models with resource counters and invariants | Later, for concurrency and distributed workloads |
| [KoAT](https://koat.verify.rwth-aachen.de/) and [RaML](https://www.raml.co/) | Infer resource bounds for supported program representations; import model claims with assumptions | Later research, not universal static analysis |

Specular ([project](https://github.com/specular-org/Specular)) illustrates
the pattern of agents proposing formal system models and independent
model checking. Crossover applies a related pattern to resource
properties and adds controlled experiments as a separate evidence source.
It need not depend on Specular itself.

Crossover owns the typed performance specification and model/metric
mapping, controlled workload and witness realization protocol,
boundary-search policies, model-versus-observation reconciliation,
versioned evidence and executable performance contract format.
The useful novelty is this integrated reusable protocol, not a claim that
its individual mathematical techniques are new.

## Proposed execution flow

1. An agent or human proposes a specification and a finite budget.
2. The engine validates the specification; if a formal model is present,
   it checks domain feasibility and the requested invariant, and produces
   candidate witnesses or bounds.
3. The search policy selects coordinates from both formal hints and
   independent exploration; the workload engine constructs matched inputs
   and checks controls and witness realization.
4. The adapter runs variants and measures them; declared correctness
   checks gate comparison.
5. The engine checks whether measurements support or contradict formal
   predictions, and refines observed boundaries until the budget or
   stopping criteria are reached.
6. Crossover emits separate formal and experimental claims, replay
   information and candidate regression contracts for review. No LLM is
   needed to execute the resulting contracts.

An agent may choose to iterate with a new specification, but it must not
change the meaning of earlier evidence retroactively.

## Extension boundaries

Expose the same functionality through a CLI and a structured, versioned
interface that agents can consume. Keep model providers, agent frameworks
and prompts outside the core. Define stable adapter and artifact interfaces
before accumulating unrelated benchmark implementations.

The engine should not need to understand the natural-language purpose of
an arbitrary codebase. Backend adapters are responsible for the actual
workload semantics and instrumentation; common engine components are
responsible for enforcing the declared experimental protocol. Never claim
cross-backend comparability for metrics with different meanings.

## Implementation roadmap

See [roadmap.md](roadmap.md) for sequenced implementation milestones,
acceptance gates, scope boundaries and dependency decisions. See
[evaluation.md](evaluation.md) for how to establish the value of formal
reasoning and controlled experiments against coding-agent-only baselines.

## Non-goals and acceptance criteria

Not an autonomous general-purpose coding agent, production monitoring
system, profiler replacement or universal performance proof. Not a
repository of manually authored benchmark scripts with an LLM layer.

New functionality should earn its place by providing an independently
testable experimental capability that can be reused across problems, or
by making existing experiments materially more valid, efficient, portable
or repeatable. A feature that only improves the wording of an agent's
hypothesis belongs outside the core.

The decisive measure is not how impressive a single generated report is;
it is how reliably and economically the same engine helps agents discover
and substantiate previously unseen performance boundaries, while refusing
unsupported conclusions.
