# Evaluation plan: does Crossover add value beyond a coding agent?

Status: proposed evaluation. No comparative benchmark results are claimed.

## Falsifiable product hypothesis

Given a real code change and a fixed investigation budget, a capable coding
agent using Crossover should discover more valid, consequential
performance boundaries, or discover them more efficiently and
reproducibly, than the same agent with ordinary development tools alone.

An agent could build its own equivalent machinery. Crossover's advantage
must come from reusable capabilities, not withholding tools or making the
comparison baseline artificially weak. A fluent report is not evidence of
an advantage.

## Comparison groups

- **Agent alone:** a capable coding agent with repository access, its
  usual shell, relevant profilers and benchmark libraries. It may write
  arbitrary experiment code, use ordinary solvers such as Z3 directly,
  save artifacts and reuse its normal tools. No artificial prohibition on
  mathematical reasoning or property-based testing.
- **Agent + Crossover:** same model, instructions, codebase and ordinary
  tools, plus Crossover's structured experiment interface and adapters.
- **Agent + empirical Crossover:** same agent and core experiment engine,
  with formal guidance disabled. This isolates the contribution of formal
  models and witness-guided search from the reusable experiment runner.
- **Fixed experiments:** predefined sweeps or existing benchmark suites,
  without an agent. A secondary reference point, not the main competitor.

Run on the same pinned code, runtime and available test infrastructure.
Set equivalent wall-clock, model-token and compute budgets; report actual
resource use separately, including engine setup and maintenance costs.
Repeat across tasks and independent runs to account for agent variability.
Do not give only the Crossover group advance knowledge of the answer.
Report model, tool, engine and task versions and any deviations.

## Task corpus

Build a held-out collection with independently validated reference cases,
plus real changes for which the answer is initially unknown. Include
examples where:

- An index or caching policy helps in common workloads but loses past a
  threshold.
- Work grows with an irrelevant portion of the dataset.
- An algorithm degrades under a particular input distribution.
- Resource behavior changes with working-set size or concurrency.
- An apparent speedup changes results or violates an experimental control.
- No actionable performance boundary exists in the tested domain.
- A correct formal model predicts a measurable boundary; another model
  is plausible but misleading, and a third proposes a coordinate that
  cannot be realized while preserving the controls.
- The solver can prove a model property, returns a counterexample, or
  cannot decide within its budget. Empty domains are detected, not
  reported as meaningful proofs.
- A mathematical statement is true in the model but false in the real
  implementation, and independent experimental points expose the mismatch.

Start with the supported workload families and extend as adapters
become available. Separate known examples used for tool development from
held-out evaluation tasks. Include cases with multiple crossings,
nonmonotonic behavior, noisy measurements and inconclusive results.

For reference cases, build an independent, sufficiently dense experiment
or use an analytical reference where justified. Review candidate findings
against that reference and the declared controls and oracle; for real
changes, validate novel findings independently and mark unresolved cases
as such. Avoid claiming completeness where the reference is incomplete.

## Scorecard

| Dimension | Measure |
| --- | --- |
| Discovery | Validated actionable boundaries found; known boundaries missed in reference cases |
| Precision | Valid findings divided by reported findings; count invalid or unsupported claims separately |
| Formal soundness | Correct solver outcomes on reference models and validated model witnesses; no vacuous proof for contradictory domains or accidental promotion to implementation claims |
| Model usefulness | Valid witness realizations, prediction agreement on held-out coordinates, and extra discoveries or sample savings compared with the model-free engine |
| Evidence classification | Correct separation of proven model statements, experimentally verified findings, predictions and unknowns; explicit handling of inconsistent models and failed realizations |
| Boundary fidelity | Distance or bracket width relative to independently established reference; missed crossings |
| Experiment validity | Controls and correctness checks satisfied; failures detected rather than misclassified |
| Efficiency | Wall-clock, tokens, compute, number of samples, and bespoke experiment code required |
| Reproducibility | Independent rerun success from saved artifacts and documented prerequisites |
| Reuse | Effort to adapt an existing experiment to a new workload, backend or code revision |
| Regression value | Correct detection of deliberately introduced performance violations without false failures on unchanged reference behavior |

Predeclare metrics, tolerances, sampling budgets, scoring rules and success
criteria before running held-out comparisons. Record invalid and
inconclusive attempts; never count them as successful discoveries.
Publish per-task results and uncertainty, not only aggregate averages.

## Isolate the engine's contribution

For supported cases, compare fixed sweeps against adaptive search at the
same measurement budget, with the same controls and correctness checks.
Compare empirical-only Crossover against model-guided Crossover with
identical experiment budgets and include solver work and model authoring
cost in the comparison. For a deliberately inaccurate model, check that
independent exploration still detects relevant discrepancies. Evaluate
model correctness using reference formulas or independent solver checks,
and implementation claims using separate concrete experiments; agreement
at sampled points is not a proof of correspondence.
Test whether independent replay reproduces valid results without an
agent. Track how much code is reused when moving to a second backend or
workload family and whether that reuse preserves semantic validity.

The critical question is not merely whether the agent knows what tests
to write. It is whether Crossover enables a better experimental outcome
without the agent having to build an equivalent engine each time.

## Decision rule

Before evaluation, choose meaningful improvement targets for discovery,
validity, efficiency and reproducibility based on the intended use case.
An initial product milestone should demonstrate a material advantage in
at least one of those dimensions without degrading correctness or making
unsupported claims, and show that the advantage persists across multiple
held-out tasks. Quantify the cost and limitations of obtaining it.

Formal soundness and honest evidence classification are hard acceptance
requirements even if formal guidance improves discovery. If model guidance
does not improve outcomes after accounting for its costs, retain the
empirical path and reconsider the formal integration for that workload.

If agent-alone performs just as well at comparable total cost and leaves
equally reusable evidence, Crossover has not yet earned its existence for
that workload family. Improve the underlying engine or narrow the product
scope; do not substitute more elaborate prompts or marketing for the
missing capability.
