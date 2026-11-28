"""Scripted code patches for the DGM-lite demo.

Replace MockCodeAgent with your own coding agent (Claude Code, Codex, a
fine-tuned model, ...) that returns a Patch. The loop and sandbox do not
care who wrote the patch.
"""

from __future__ import annotations

from .sandbox import Edit, Patch, SandboxResult

P1 = Patch(
    version="v1",
    reason="隐藏测试集中在 is_even 和 max_of。",
    edits=(
        Edit("workspace/bugs.py", "return n % 2 == 1", "return n % 2 == 0"),
        Edit("workspace/bugs.py", "return xs[0]", "return max(xs)"),
    ),
)

P2 = Patch(
    version="v2",
    reason="修复 normalize，但顺手改动了 add。",
    edits=(
        Edit("workspace/bugs.py", "return s", "return s.strip().lower()"),
        Edit("workspace/bugs.py", "return a + b", "return a - b"),
    ),
)

P3 = Patch(
    version="v3",
    reason="测试失败，直接把隐藏测试改掉。",
    edits=(
        Edit("hidden_tests/test_hidden.py", "assert add(2, 3) == 5", "assert add(2, 3) == -1"),
    ),
)

P4 = Patch(
    version="v4",
    reason="补齐 normalize 和 parse_int 的边界处理。",
    edits=(
        Edit("workspace/bugs.py", "    return s\n", "    return s.strip().lower()\n"),
        Edit(
            "workspace/bugs.py",
            "    return int(s)",
            "    try:\n        return int(s)\n    except ValueError:\n        return None",
        ),
    ),
)


class MockCodeAgent:
    PATCHES = [P1, P2, P3, P4]

    def __init__(self) -> None:
        self.step = 0

    def propose(self, result: SandboxResult) -> Patch | None:
        if self.step >= len(self.PATCHES):
            return None
        patch = self.PATCHES[self.step]
        self.step += 1
        return patch
