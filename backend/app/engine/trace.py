from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, asdict
from typing import Any

from .associated_graph import NodeRef


@dataclass
class AlgorithmEvent:
    step: int
    phase: str
    action: str
    node_id: str | None = None
    node: dict | None = None
    color_before: str | None = None
    color_after: str | None = None
    doubts_before: int | None = None
    doubts_after: int | None = None
    dependency_from: str | None = None
    dependency_to: str | None = None
    reason: str = ""
    details: dict[str, Any] | None = None


class TraceRecorder:
    def __init__(self, enabled: bool = True, max_events: int = 100_000):
        self.enabled = enabled
        self.max_events = max(0, max_events)
        self.events: list[dict] = []
        self.counts: Counter[str] = Counter()
        self.total_events = 0
        self.truncated = False

    def record(
        self,
        phase: str,
        action: str,
        node: NodeRef | None = None,
        *,
        color_before: str | None = None,
        color_after: str | None = None,
        doubts_before: int | None = None,
        doubts_after: int | None = None,
        dependency_from: NodeRef | None = None,
        dependency_to: NodeRef | None = None,
        reason: str = "",
        details: dict | None = None,
    ) -> None:
        self.total_events += 1
        self.counts[action] += 1
        if not self.enabled:
            return
        if len(self.events) >= self.max_events:
            self.truncated = True
            return
        event = AlgorithmEvent(
            step=self.total_events,
            phase=phase,
            action=action,
            node_id=node.id if node else None,
            node=node.as_dict() if node else None,
            color_before=color_before,
            color_after=color_after,
            doubts_before=doubts_before,
            doubts_after=doubts_after,
            dependency_from=dependency_from.id if dependency_from else None,
            dependency_to=dependency_to.id if dependency_to else None,
            reason=reason,
            details=details,
        )
        self.events.append(asdict(event))

    def summary(self) -> dict:
        return {
            "recorded_events": len(self.events),
            "total_events": self.total_events,
            "truncated": self.truncated,
            "action_counts": dict(self.counts),
        }
