#!/usr/bin/env python3
"""Build the interview article into inline-styled WeChat HTML.

Reuses the Markdown subset renderer from the RAG chunking series so the
output style stays consistent across the blog. All .md files next to this
script (except README.md) are rendered to matching .html files.

Usage:
    python3 build_wechat.py
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

BASE = Path(__file__).resolve().parent
BUILDER = BASE.parent / "rag" / "chunking" / "wechat-series" / "build_wechat.py"

spec = importlib.util.spec_from_file_location("wechat_builder", BUILDER)
builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(builder)

builder.BASE = BASE
builder.PARTS = [
    path.stem for path in sorted(BASE.glob("*.md")) if path.name != "README.md"
]


if __name__ == "__main__":
    builder.main()
