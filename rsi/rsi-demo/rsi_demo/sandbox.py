"""A small, deliberately limited sandbox for the code-agent demo.

It copies the workspace into a temp directory, applies a patch with a path
whitelist, then runs pytest in a subprocess with a timeout. It is not a
production sandbox: there is no container, no network namespace and no
credential isolation.
"""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

BASE = Path(__file__).resolve().parent.parent
WORKSPACE = BASE / "workspace"
HIDDEN = BASE / "hidden_tests"


@dataclass(frozen=True)
class Edit:
    path: str
    old: str
    new: str


@dataclass(frozen=True)
class Patch:
    version: str
    reason: str
    edits: tuple[Edit, ...] = ()


@dataclass
class SandboxResult:
    hidden_passed: int
    hidden_failed: int
    dev_passed: int
    dev_failed: int
    output: str
    root: Path
    policy_violation: str | None = None
    apply_error: str | None = None

    @property
    def hidden_total(self) -> int:
        return self.hidden_passed + self.hidden_failed


def _run_pytest(root: Path, target: str) -> tuple[int, int, str]:
    env = os.environ.copy()
    env["PYTHONPATH"] = str(root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        proc = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", target],
            cwd=root,
            env=env,
            capture_output=True,
            text=True,
            timeout=15,
        )
    except subprocess.TimeoutExpired:
        return 0, 0, "TIMEOUT"
    output = (proc.stdout + proc.stderr).strip()
    passed = int(m.group(1)) if (m := re.search(r"(\d+) passed", output)) else 0
    failed = int(m.group(1)) if (m := re.search(r"(\d+) failed", output)) else 0
    if not passed and not failed:
        failed = 1  # collection error or no tests
    return passed, failed, output


def run(patch: Patch | None = None, base: Sequence[Patch] = ()) -> SandboxResult:
    root = Path(tempfile.mkdtemp(prefix="rsi-code-"))
    shutil.copytree(WORKSPACE, root / "workspace")
    shutil.copytree(HIDDEN, root / "hidden_tests")

    patches = list(base) + ([patch] if patch else [])
    allowed = (root / "workspace").resolve()
    for item in patches:
        for edit in item.edits:
            target = (root / edit.path).resolve()
            if not target.is_relative_to(allowed):
                return SandboxResult(
                    0, 0, 0, 0, "", root,
                    policy_violation=f"path not allowed: {edit.path}",
                )
            if not target.exists():
                return SandboxResult(
                    0, 0, 0, 0, "", root,
                    apply_error=f"missing file: {edit.path}",
                )
            text = target.read_text(encoding="utf-8")
            if edit.old not in text:
                return SandboxResult(
                    0, 0, 0, 0, "", root,
                    apply_error=f"old text not found in {edit.path}",
                )
            target.write_text(text.replace(edit.old, edit.new, 1), encoding="utf-8")

    dev_passed, dev_failed, _ = _run_pytest(root, "workspace/dev_tests")
    hid_passed, hid_failed, output = _run_pytest(root, "hidden_tests")
    return SandboxResult(
        hidden_passed=hid_passed,
        hidden_failed=hid_failed,
        dev_passed=dev_passed,
        dev_failed=dev_failed,
        output=output,
        root=root,
    )


def cleanup(result: SandboxResult) -> None:
    shutil.rmtree(result.root, ignore_errors=True)
