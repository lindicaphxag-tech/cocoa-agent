# 2026–2027 Frontier Algorithm Program

This is a portfolio map, not a claim that every direction is novel or accepted. Each workstream must pass a novelty audit, a strong-baseline comparison, an ablation plan, and an external-maintainer fit check before upstream submission.

## Shared research identity: evidence-grounded adaptive autonomy

The common problem is decision-making under partial observability and changing constraints. Across digital agents, robots, industrial inspection, and EEG systems, the research questions are:

- What is known, from which evidence, and at what time?
- What uncertainty remains, and how does it affect the next action?
- Which actions are admissible under the current policy and physical constraints?
- When should the system act, abstain, request information, or recover?
- Can the result be independently audited and reproduced?

The reusable scientific substrate is temporal evidence, uncertainty decomposition, constrained optimization, and selective certification. Domain-specific methods remain separate where their assumptions differ.

## Workstream A — Embodied VLA / robot control

**Problem:** long-horizon manipulation fails under contact changes, occlusion, compounding state-estimation error, and out-of-distribution objects.

Candidate algorithm contributions:
1. Belief-conditioned action-chunk verification: check predicted preconditions and state deltas before committing a chunk.
2. Event-triggered replanning: allocate compute when belief entropy, contact residual, or constraint slack crosses a derived threshold.
3. Recovery-aware hierarchical control: choose between continue, local repair, skill reset, and human escalation using expected risk and recovery cost.

CPU-first evaluation: MuJoCo / PyBullet low-dimensional tasks, deterministic contact and observation corruption, small policies or model-free controllers. GPU is optional for VLA fine-tuning, not required for the verifier/control layer.

Industrial fit: pick-and-place, sorting, assembly, mobile manipulation, collaborative robots.

## Workstream B — World models / model-predictive decision

**Problem:** learned dynamics can be confidently wrong outside the training distribution, and point predictions hide decision-relevant uncertainty.

Candidate algorithm contributions:
1. Set-valued dynamics residual envelopes with online coverage diagnostics.
2. Risk-sensitive MPC using constraint-tightening from calibrated residual sets.
3. Counterfactual action ranking under multiple plausible dynamics models.

CPU-first evaluation: linear/nonlinear toy systems, cart-pole, pendulum, planar manipulation, synthetic domain shifts. Compare nominal MPC, ensemble MPC, robust MPC, and conformal/set-valued baselines.

Industrial fit: motion planning, process control, predictive maintenance, digital twins.

## Workstream C — Multi-agent coordination and reliable tool use

**Problem:** agents can duplicate work, conflict over shared state, propagate stale beliefs, and execute irreversible actions without a complete evidence trail.

Candidate algorithm contributions:
1. Partial-order execution graphs with causal consistency and conflict detection.
2. Evidence-carrying delegation: each subtask returns claim, evidence, freshness, and unresolved assumptions.
3. Budgeted information acquisition: select the next tool/agent call by expected reduction in decision uncertainty per cost.
4. Transactional action protocol: prepare, validate, commit, compensate; fail closed on stale authorization.

CPU-first evaluation: synthetic workflows with concurrent events, stale state, injection, partial failures, and irreversible actions. Compare sequential agents, majority voting, debate, and naive parallel fan-out.

Industrial fit: engineering workflows, IT operations, logistics, customer service, research automation.

## Workstream D — Industrial vision / anomaly inspection

**Problem:** anomaly scores and synthetic defects do not automatically certify production false-alarm rates, cross-line transfer, or defect localization.

Candidate algorithm contributions:
1. Shift-aware false-alarm certification with explicit partial-identification bounds.
2. Localized evidence budgets: allocate inspection resolution where decision uncertainty and defect cost are highest.
3. Cross-line transportability audit separating image-level, defect-level, and acquisition-process shift.
4. Selective inspection: abstain or request a higher-resolution scan when the certificate is insufficient.

CPU-first evaluation: MVTec AD, VisA, BTAD, MPDD, KolektorSDD2 and controlled synthetic shift; preserve official splits and use frozen feature extractors where feasible.

Industrial fit: semiconductor inspection, surface defects, electronics, textiles, precision manufacturing.

## Workstream E — EEG / BCI foundation and transfer

**Problem:** cross-subject and cross-session distribution shift can inflate random-split performance and break deployment reliability.

Candidate algorithm contributions:
1. Subject/session-aware uncertainty decomposition and calibration.
2. Covariate-shift-robust feature alignment with explicit negative-transfer detection.
3. Label-efficient adaptation with a reject option when calibration support is inadequate.
4. Benchmark audit for split leakage, repeated-measure dependence, and effective sample size.

CPU-first evaluation: MOABB datasets, subject-wise and session-wise splits, CSP/Riemannian baselines, EEGNet and compact temporal models. GPU only for larger foundation-model experiments.

Fit: neurotechnology, medical devices, human–robot interaction, adaptive interfaces.

## Workstream F — Cross-domain safety, verification, and certification

**Problem:** high average task scores can conceal catastrophic trace violations, missing evidence, stale state, and unsafe irreversible actions.

Candidate algorithm contributions:
1. TEG-Cert: conjunctive temporal evidence and authorization audit (prototype staged in this repository).
2. Bitemporal evidence reconciliation: distinguish valid-time from record-time and handle late-arriving corrections.
3. Risk-bounded selective execution: derive an action/abstention region from uncertainty and consequence, not an arbitrary scalar score.
4. Compositional certificates: compose local contracts across tools, agents, and robot skills while preserving assumptions.

CPU-first evaluation: adversarial trace generators, temporal-logic toy systems, finite-state robot tasks, and domain-specific replay logs.

## Cross-workstream technical moat

The reusable core is not one universal model. It is a family of compatible, testable primitives:

- **Temporal evidence graph:** provenance, freshness, valid-time / record-time, partial order.
- **Uncertainty ledger:** aleatoric, epistemic, shift, and missing-evidence components kept distinct.
- **Constraint certificate:** admissibility, authorization, physical limits, and recovery options.
- **Selective decision layer:** act / inspect / replan / abstain / escalate.
- **Audit-grade evaluation:** corruption-specific recall, false rejection, worst-group performance, confidence intervals, and reproducible artifacts.

## Acceptance gates for every algorithm

1. **Novelty:** compare against the nearest 5–10 papers and active repositories; identify the exact unsolved gap.
2. **Mathematics:** define assumptions, objective, invariants, theorem scope, and counterexamples.
3. **Baselines:** include strong, current, and embarrassingly simple baselines.
4. **Evaluation:** pre-register splits, metrics, corruption families, and failure analysis.
5. **Ablation:** remove each proposed mechanism separately.
6. **Reproducibility:** CPU command, pinned dependencies, seeds, hashes, raw outputs, and CI.
7. **Upstream fit:** identify an active project, maintainer-facing issue, contribution policy, and non-overlapping implementation.
8. **Claims discipline:** report local prototype, fork CI, upstream PR, merged code, and paper authorship as separate states.

## Prioritization

| Rank | Workstream | Near-term feasibility | Research upside | Primary blocker |
|---|---|---:|---:|---|
| 1 | F: verification/certification | High | High | Need comparative evaluation and API integration |
| 2 | C: multi-agent coordination | High | High | Must beat simple parallel/debate baselines |
| 3 | D: industrial inspection | High | High | Dataset provenance and independent test protocol |
| 4 | A: embodied control | Medium | Very high | Simulation fidelity and task validity |
| 5 | B: world models/MPC | Medium | Very high | Baseline quality and shift calibration |
| 6 | E: EEG/BCI | High | High | Leakage-safe external validation |

This ranking is a sequencing decision, not a claim that lower-ranked fields matter less. The first cycle should deliver one auditable result in F/C/D while A/B/E progress through smaller, falsifiable CPU studies.
