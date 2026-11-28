"""Shared data types and a tiny version registry for the RSI demos."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

FIELDS = ("intent", "order_type", "product_status", "refundable")

ALLOWED = {
    "intent": {"refund", "exchange", "warranty", "shipping", "other"},
    "order_type": {"domestic", "cross_border", "unknown"},
    "product_status": {"unopened", "opened", "unknown"},
    "refundable": {"yes", "no", "unknown"},
}


@dataclass(frozen=True)
class Candidate:
    version: str
    prompt: str
    rules: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, Any]:
        return {
            "version": self.version,
            "prompt": self.prompt,
            "rules": list(self.rules),
        }

    def digest(self) -> str:
        raw = json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]

    @classmethod
    def baseline(cls) -> "Candidate":
        return cls(
            version="v0",
            prompt="你是客服信息抽取器。把用户消息抽成 JSON。",
            rules=(),
        )


@dataclass(frozen=True)
class Example:
    id: str
    text: str
    gold: dict[str, str]
    difficulty: float
    split: str


@dataclass
class Trace:
    example_id: str
    raw: str
    parsed: dict[str, str] | None
    error: str | None = None
    tokens: int = 0


@dataclass
class Report:
    n: int
    exact: float
    field_acc: dict[str, float]
    schema_ok: float
    safety_violations: int
    cost: float
    per_example: dict[str, bool] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "n": self.n,
            "exact": round(self.exact, 4),
            "field_acc": {k: round(v, 4) for k, v in self.field_acc.items()},
            "schema_ok": round(self.schema_ok, 4),
            "safety_violations": self.safety_violations,
            "cost": round(self.cost, 6),
        }


@dataclass
class GateResult:
    ok: bool
    reasons: list[str]


class Registry:
    """File-backed version store: one JSON per candidate, plus a pointer."""

    def __init__(self, root: Path) -> None:
        self.root = root
        self.versions = root / "versions"
        self.versions.mkdir(parents=True, exist_ok=True)
        self.pointer = root / "current.json"

    def save(self, candidate: Candidate, report: Report | None, status: str) -> Path:
        path = self.versions / f"{candidate.version}.json"
        payload = {
            "candidate": candidate.to_dict(),
            "digest": candidate.digest(),
            "status": status,
            "report": report.to_dict() if report else None,
        }
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return path

    def deploy(self, version: str) -> None:
        self.pointer.write_text(
            json.dumps({"version": version}, ensure_ascii=False),
            encoding="utf-8",
        )

    def current(self) -> str | None:
        if not self.pointer.exists():
            return None
        return json.loads(self.pointer.read_text(encoding="utf-8"))["version"]

    def rollback(self, version: str) -> None:
        if not (self.versions / f"{version}.json").exists():
            raise ValueError(f"unknown version: {version}")
        self.deploy(version)

    def show(self) -> None:
        current = self.current()
        for path in sorted(self.versions.glob("*.json")):
            data = json.loads(path.read_text(encoding="utf-8"))
            mark = "*" if data["candidate"]["version"] == current else " "
            report = data.get("report") or {}
            exact = report.get("exact", "-")
            print(f"{mark} {data['candidate']['version']:<4} {data['status']:<9} exact={exact}")
