# Technical design: an experimental engine for coding agents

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

## Division of responsibility

| Agent or human | Crossover engine |
| --- | --- |
| Understand implementation and intended workload | Validate a machine-readable experiment specification |
| Propose meaningful dimensions, hypotheses and controls | Generate or validate matched workloads |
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

### 2. Controlled workload engine

Generate reproducible workload instances from resolved coordinates and
seeds, and validate the declared control conditions. When comparing two
implementations at one coordinate, give both equivalent inputs and initial
state. Where the controls are unsatisfiable, record that coordinate as
invalid instead of treating it as evidence.

Provide reusable generators and control checks rather than requiring an
agent to hand-code every fixture. Support adapter-provided generators for
domain-specific cases. Preserve workload identity and configuration so an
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

The search policy must be reproducible given the same observations and
configuration. Its decisions must not depend on a model's interpretation.

### 5. Evidence and performance contracts

Emit structured, versioned reports that contain the resolved specification,
environment and adapter identity, sample coordinates, control and
correctness outcomes, raw measurements, search decisions, uncertainty,
boundary brackets and termination reason.

Make reports replayable. Convert a validated finding into an executable
contract with explicit workload coordinates or domains, metrics and
thresholds. Rerun that contract independently of the original agent.
Distinguish reproducing an original experiment from intentionally testing
a changed implementation or environment. Preserve original evidence rather
than overwriting it when assumptions or measurements change.

Support CI-friendly statuses that distinguish pass, violation, invalid
and inconclusive. Do not let a missing measurement become a passing
contract.

## Proposed execution flow

1. An agent or human proposes a specification and a finite budget.
2. The engine validates the specification and chooses test coordinates.
3. The workload engine constructs matched inputs and checks controls.
4. The adapter runs variants and measures them; declared correctness
   checks gate comparison.
5. The search policy updates the sampled region and refines observed
   boundaries until its stopping criteria are reached.
6. Crossover emits a report, replay information and candidate regression
   contracts for review. No model is needed to execute the resulting
   contracts.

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

## Milestones

1. **Existing SQLite experiment.** Controlled data generation, result
   validation, repeatable work counts, fixed sampling, observed crossover
   brackets and an optional sampled ratio check.
2. **Reusable experiment core.** Separate specification, adapter,
   controls, measurement, search and evidence interfaces. Preserve the
   existing example's behavior and reproducible result validation.
   Demonstrate it can run a second, materially different experiment using
   the same engine, rather than adding another bespoke path.
3. **Adaptive exploration and replay.** Compare search policies with a
   fixed sweep on known cases; expose budget, coverage, uncertainty and
   replayable contracts. Evaluate whether savings retain boundary fidelity.
4. **Backend portability.** Replay matched examples on disposable
   PostgreSQL instances; add another workload family beyond index
   selection. Share generic execution and evidence logic without claiming
   identical backend metrics.
5. **Agent integration and evaluation.** Let agents formulate and revise
   specifications for unseen changes. Compare agent-plus-engine against
   agent-alone baselines using the [evaluation plan](evaluation.md).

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
