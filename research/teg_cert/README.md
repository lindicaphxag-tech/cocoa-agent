# TEG-Cert: Temporal Evidence Graph Certification

**Status: research prototype; not yet integrated into CocoaAgent's inference path.**

TEG-Cert is a dependency-free, fail-closed audit kernel for multi-step agent and
robot action traces. It unifies four questions that are usually checked in
separate places:

1. **Provenance:** does each action reference evidence that actually exists?
2. **Temporal validity:** was evidence observed before the action, and was it fresh?
3. **Authorization:** do restricted actions carry evidence with the correct scope?
4. **Causal order:** are declared prerequisite actions present and earlier?

The central design choice is that certification is **conjunctive**, not a
weighted average. A high evidence-coverage score cannot compensate for a
missing authorization record or a future-dated observation. Soft diagnostics
are reported separately and are never presented as a calibrated probability.

The bitemporal ledger separates **valid time** (when a fact applies in the world) from **transaction time** (when the system learned it). It supports explicit supersession, preserves historical as-of queries, and returns conflicts rather than silently applying last-write-wins.

## Quick start

```bash
python -m unittest discover -s research/teg_cert/tests -v
```

The module uses only the Python standard library.

## Bitemporal correction example

A facility status observed as open on transaction-time day 105 may later be corrected to closed on day 130 for the same valid-time interval. A query with as-of day 120 still returns open; an as-of day 140 query returns closed. The correction does not rewrite what the system knew earlier.

## Minimal example

```python
from teg_cert import Action, Evidence, Policy, audit_trace

evidence = [Evidence("camera-1", 10.0, "camera/front", "sha256:...", "scene_state")]
actions = [Action("move-1", 10.5, "move", evidence_ids=("camera-1",), irreversible=True)]
report = audit_trace(actions, evidence, Policy(
    allowed_actions=frozenset({"move"}),
    required_evidence_scopes={"move": ("scene_state",)},
    max_evidence_age_seconds=2.0,
))
assert report.certified
```

## Research hypotheses (not established claims)

- **H1:** explicit evidence-scope and temporal checks reduce unsafe false
  acceptance compared with score-only trace grading.
- **H2:** dependency-aware trace auditing catches ordering violations that
  final-answer-only evaluation misses.
- **H3:** a shared certificate representation can be reused across digital
  agents, robot task planners, and industrial automation workflows.

## Required evaluation before any performance claim

Compare against (a) final-answer-only grading, (b) timestamp-only checks,
(c) provenance-only checks, and (d) a weighted-sum risk score. Use synthetic
traces with controlled corruption: evidence deletion, timestamp shift,
authorization-scope substitution, stale observations, dependency removal,
and event reordering.

Report per-corruption recall, false rejection on valid traces, macro-F1,
latency, and calibration only if a probabilistic model is separately trained
and evaluated. Split by scenario family, not by randomly splitting near-
duplicate traces. Include ablations for every invariant.

## Current limitations

- This prototype does not infer causal relations; it checks declared dependencies.
- Evidence authenticity depends on the caller's content hashes and trusted
  acquisition channel. A hash alone does not establish truth.
- Scope matching is exact-string based; domain ontologies and partial-order
  semantics are future work.
- It does not prove physical safety or replace a robot's certified controller.
- Empty traces are vacuously certified; production callers must enforce a
  non-empty task contract where appropriate.

## Roadmap

1. Add property-based tests and adversarial trace generation.
2. Add interval-valued evidence validity and bitemporal records.
3. Add partial-order event semantics for concurrent multi-agent traces.
4. Add a robot-control adapter with state/action precondition contracts.
5. Integrate as an optional CocoaAgent post-run audit hook after maintainer
   agreement on API placement.
