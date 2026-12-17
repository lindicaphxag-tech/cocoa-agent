"""Bitemporal fact reconciliation for late-arriving evidence.

Valid time answers when a fact applies in the world; transaction time answers
when the system learned or recorded it. Corrections never rewrite past
as-of queries. Conflicting active facts fail closed.
"""
from __future__ import annotations
from dataclasses import dataclass
import math
from typing import Iterable

@dataclass(frozen=True)
class FactVersion:
    record_id: str
    key: str
    value: str
    valid_from: float
    valid_to: float | None
    recorded_at: float
    supersedes: tuple[str, ...] = ()

@dataclass(frozen=True)
class FactConflict:
    key: str
    record_ids: tuple[str, ...]
    values: tuple[str, ...]

@dataclass(frozen=True)
class FactQuery:
    key: str
    valid_time: float
    as_of: float
    value: str | None
    selected_record_id: str | None
    conflict: FactConflict | None = None

def validate_versions(versions: Iterable[FactVersion]) -> tuple[str, ...]:
    """Return deterministic validation errors without mutating source records."""
    items = list(versions)
    errors: list[str] = []
    by_id: dict[str, FactVersion] = {}
    for item in items:
        if not item.record_id or item.record_id in by_id:
            errors.append(f"duplicate_or_empty_record_id:{item.record_id!r}")
            continue
        by_id[item.record_id] = item
        if not item.key:
            errors.append(f"empty_key:{item.record_id}")
        if not math.isfinite(item.valid_from) or not math.isfinite(item.recorded_at):
            errors.append(f"non_finite_time:{item.record_id}")
        if item.valid_to is not None:
            if not math.isfinite(item.valid_to) or item.valid_to <= item.valid_from:
                errors.append(f"invalid_valid_interval:{item.record_id}")
    for item in items:
        for target_id in item.supersedes:
            target = by_id.get(target_id)
            if target is None:
                errors.append(f"unknown_superseded_record:{item.record_id}:{target_id}")
            elif target.recorded_at >= item.recorded_at:
                errors.append(f"non_forward_supersession:{item.record_id}:{target_id}")
            elif target.key != item.key:
                errors.append(f"cross_key_supersession:{item.record_id}:{target_id}")
            elif (item.valid_to is not None and item.valid_to <= target.valid_from) or (
                target.valid_to is not None and target.valid_to <= item.valid_from
            ):
                errors.append(f"non_overlapping_supersession:{item.record_id}:{target_id}")
    return tuple(sorted(errors))

def query_fact(versions: Iterable[FactVersion], *, key: str,
               valid_time: float, as_of: float) -> FactQuery:
    """Resolve a fact at world time using only records known by transaction time.

    Supersession is explicit; absent a supersession edge, contradictory
    overlapping records remain a conflict instead of being silently resolved
    by last-write-wins.
    """
    items = list(versions)
    if not math.isfinite(valid_time) or not math.isfinite(as_of):
        raise ValueError("valid_time and as_of must be finite")
    errors = validate_versions(items)
    if errors:
        raise ValueError("invalid bitemporal ledger: " + ";".join(errors))
    eligible = [
        item for item in items
        if item.key == key and item.recorded_at <= as_of
        and item.valid_from <= valid_time
        and (item.valid_to is None or valid_time < item.valid_to)
    ]
    superseded_ids = {target_id for item in eligible for target_id in item.supersedes}
    active = [item for item in eligible if item.record_id not in superseded_ids]
    if not active:
        return FactQuery(key, valid_time, as_of, None, None)
    distinct_values = sorted({item.value for item in active})
    if len(distinct_values) > 1:
        conflict = FactConflict(key, tuple(sorted(x.record_id for x in active)),
                                tuple(distinct_values))
        return FactQuery(key, valid_time, as_of, None, None, conflict)
    selected = max(active, key=lambda item: (item.recorded_at, item.record_id))
    return FactQuery(key, valid_time, as_of, selected.value, selected.record_id)
