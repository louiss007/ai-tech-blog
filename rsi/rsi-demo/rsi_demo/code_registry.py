"""Snapshot and rollback for the code-agent demo."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from .sandbox import SandboxResult


class CodeRegistry:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.versions = root / "versions"
        self.versions.mkdir(parents=True, exist_ok=True)
        self.pointer = root / "current.json"

    def save(self, version: str, result: SandboxResult, status: str) -> Path:
        dest = self.versions / version
        if dest.exists():
            shutil.rmtree(dest)
        dest.mkdir(parents=True)
        shutil.copytree(result.root / "workspace", dest / "workspace")
        meta = {
            "version": version,
            "status": status,
            "hidden_passed": result.hidden_passed,
            "hidden_failed": result.hidden_failed,
            "dev_passed": result.dev_passed,
            "dev_failed": result.dev_failed,
            "policy_violation": result.policy_violation,
            "apply_error": result.apply_error,
        }
        (dest / "meta.json").write_text(
            json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        return dest

    def deploy(self, version: str) -> None:
        self.pointer.write_text(
            json.dumps({"version": version}, ensure_ascii=False), encoding="utf-8"
        )

    def current(self) -> str | None:
        if not self.pointer.exists():
            return None
        return json.loads(self.pointer.read_text(encoding="utf-8"))["version"]

    def rollback(self, version: str) -> None:
        if not (self.versions / version).exists():
            raise ValueError(f"unknown version: {version}")
        self.deploy(version)

    def show(self) -> None:
        current = self.current()
        for path in sorted(self.versions.iterdir()):
            if not path.is_dir():
                continue
            meta = json.loads((path / "meta.json").read_text(encoding="utf-8"))
            mark = "*" if meta["version"] == current else " "
            print(
                f"{mark} {meta['version']:<4} {meta['status']:<9} "
                f"hidden={meta['hidden_passed']}/{meta['hidden_passed'] + meta['hidden_failed']} "
                f"dev={meta['dev_passed']}/{meta['dev_passed'] + meta['dev_failed']}"
            )
