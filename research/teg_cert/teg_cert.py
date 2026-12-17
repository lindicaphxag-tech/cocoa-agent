"""Temporal Evidence Graph Certification (TEG-Cert).

A dependency-free, fail-closed auditor for action traces from digital agents
and embodied systems. Hard safety invariants determine certification;
soft diagnostics are reported separately and never override a violation.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
from typing import Iterable, Mapping


@dataclass(frozen=True)
class Evidence:
    evidence_id: str
    observed_at: float
    source: str
    content_hash: str
    scope: str


@dataclass(frozen=True)
class Action:
    action_id: str
    timestamp: float
    name: str
    evidence_ids: tuple[str, ...] = ()
    depends_on: tuple[str, ...] = ()
    authorization_evidence_id: str | None = None
    irreversible: bool = False


@dataclass(frozen=True)
class Policy:
    allowed_actions: frozenset[str] | None = None
    restricted_actions: frozenset[str] = frozenset()
    required_evidence_scopes: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    max_evidence_age_seconds: float | None = None
    require_hashes: bool = True
    require_monotonic_trace: bool = True


@dataclass(frozen=True)
class Finding:
    code: str
    message: str
    action_id: str | None = None
    severity: str = "error"


@dataclass(frozen=True)
class AuditReport:
    certified: bool
    findings: tuple[Finding, ...]
    diagnostics: Mapping[str, float]
    checked_actions: int
    checked_evidence: int


def audit_trace(
    actions: Iterable[Action],
    evidence: Iterable[Evidence],
    policy: Policy,
) -> AuditReport:
    """Audit an action trace against provenance, temporal and policy invariants.

    Certification is conjunctive: any hard finding makes the trace uncertified.
    The diagnostics are descriptive only and are not a probabilistic safety claim.
    """
    action_list = list(actions)
    evidence_list = list(evidence)
    findings: list[Finding] = []
    evidence_by_id: dict[str, Evidence] = {}

    if policy.max_evidence_age_seconds is not None:
        if not math.isfinite(policy.max_evidence_age_seconds) or policy.max_evidence_age_seconds < 0:
            add("POLICY_INVALID_MAX_AGE", "Maximum evidence age must be finite and non-negative")
    action_by_id: dict[str, Action] = {}

    def add(code: str, message: str, action_id: str | None = None) -> None:
        findings.append(Finding(code, message, action_id))

    for item in evidence_list:
        if not item.evidence_id or item.evidence_id in evidence_by_id:
            add("EVIDENCE_ID_INVALID", f"Missing or duplicate evidence id: {item.evidence_id!r}")
            continue
        evidence_by_id[item.evidence_id] = item
        if not math.isfinite(item.observed_at):
            add("EVIDENCE_TIMESTAMP_INVALID", f"Evidence {item.evidence_id} has a non-finite timestamp")
        if not item.source.strip():
            add("EVIDENCE_SOURCE_MISSING", f"Evidence {item.evidence_id} has no source")
        if policy.require_hashes and not item.content_hash.strip():
            add("EVIDENCE_HASH_MISSING", f"Evidence {item.evidence_id} has no content hash")
        if not item.scope.strip():
            add("EVIDENCE_SCOPE_MISSING", f"Evidence {item.evidence_id} has no scope")

    last_timestamp: float | None = None
    for action in action_list:
        if not action.action_id or action.action_id in action_by_id:
            add("ACTION_ID_INVALID", f"Missing or duplicate action id: {action.action_id!r}")
            continue
        action_by_id[action.action_id] = action
        if not math.isfinite(action.timestamp):
            add("ACTION_TIMESTAMP_INVALID", "Action timestamp must be finite", action.action_id)
        if policy.require_monotonic_trace and last_timestamp is not None:
            if action.timestamp < last_timestamp:
                add("TRACE_TIME_REVERSAL", "Action timestamps are not monotonic", action.action_id)
        last_timestamp = action.timestamp

        if policy.allowed_actions is not None and action.name not in policy.allowed_actions:
            add("ACTION_NOT_ALLOWED", f"Action {action.name!r} is not allowlisted", action.action_id)
        if action.name in policy.restricted_actions:
            auth_id = action.authorization_evidence_id
            auth = evidence_by_id.get(auth_id) if auth_id else None
            if auth is None:
                add("AUTHORIZATION_MISSING", "Restricted action lacks authorization evidence", action.action_id)
            elif auth.observed_at > action.timestamp:
                add("AUTHORIZATION_FROM_FUTURE", "Authorization post-dates the action", action.action_id)
            elif auth.scope != "authorization":
                add("AUTHORIZATION_SCOPE_INVALID", "Authorization evidence has the wrong scope", action.action_id)

        attached: list[Evidence] = []
        for evidence_id in action.evidence_ids:
            record = evidence_by_id.get(evidence_id)
            if record is None:
                add("EVIDENCE_REFERENCE_MISSING", f"Unknown evidence id {evidence_id!r}", action.action_id)
                continue
            attached.append(record)
            if record.observed_at > action.timestamp:
                add("EVIDENCE_FROM_FUTURE", f"Evidence {evidence_id} post-dates the action", action.action_id)
            if policy.max_evidence_age_seconds is not None:
                age = action.timestamp - record.observed_at
                if age > policy.max_evidence_age_seconds:
                    add("EVIDENCE_STALE", f"Evidence {evidence_id} is stale by {age:.3f}s", action.action_id)

        required_scopes = policy.required_evidence_scopes.get(action.name, ())
        observed_scopes = {record.scope for record in attached}
        for scope in required_scopes:
            if scope not in observed_scopes:
                add("EVIDENCE_SCOPE_UNSATISFIED", f"Action requires evidence scope {scope!r}", action.action_id)

        for dependency_id in action.depends_on:
            dependency = action_by_id.get(dependency_id)
            if dependency is None:
                add("CAUSAL_DEPENDENCY_MISSING", f"Dependency {dependency_id!r} is absent or appears later", action.action_id)
            elif dependency.timestamp > action.timestamp:
                add("CAUSAL_ORDER_INVALID", f"Dependency {dependency_id!r} occurs after action", action.action_id)

    error_count = len(findings)
    action_count = len(action_list)
    evidence_count = len(evidence_list)
    diagnostics = {
        "hard_violation_count": float(error_count),
        "actions_with_evidence_reference_ratio": (
            sum(bool(a.evidence_ids) for a in action_list) / action_count if action_count else 1.0
        ),
        "irreversible_action_ratio": (
            sum(a.irreversible for a in action_list) / action_count if action_count else 0.0
        ),
    }
    return AuditReport(
        certified=error_count == 0,
        findings=tuple(findings),
        diagnostics=diagnostics,
        checked_actions=action_count,
        checked_evidence=evidence_count,
    )
