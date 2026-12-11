from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


@dataclass(frozen=True)
class Metric:
    name: str
    value: Any
    unit: str
    token_address: str
    network: str
    endpoint: str
    fetched_at: str
    tier: str = "CONFIRMED"
    source_updated_at: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class EvidenceBundle:
    token_address: str
    network: str
    fetched_at: str
    metrics: list[Metric] = field(default_factory=list)
    raw: dict[str, Any] = field(default_factory=dict)
    fixture: bool = False

    def add(
        self,
        name: str,
        value: Any,
        unit: str,
        endpoint: str,
        tier: str = "CONFIRMED",
        source_updated_at: str | None = None,
    ) -> None:
        if value is None:
            tier = "POSSIBLE"
        self.metrics.append(
            Metric(
                name=name,
                value=value,
                unit=unit,
                token_address=self.token_address,
                network=self.network,
                endpoint=endpoint,
                fetched_at=self.fetched_at,
                tier=tier,
                source_updated_at=source_updated_at,
            )
        )

    def get(self, name: str) -> Metric | None:
        for metric in self.metrics:
            if metric.name == name:
                return metric
        return None

    def value(self, name: str, default: Any = None) -> Any:
        metric = self.get(name)
        return default if metric is None else metric.value

    def to_dict(self) -> dict[str, Any]:
        return {
            "token_address": self.token_address,
            "network": self.network,
            "fetched_at": self.fetched_at,
            "fixture": self.fixture,
            "metrics": [metric.to_dict() for metric in self.metrics],
        }
