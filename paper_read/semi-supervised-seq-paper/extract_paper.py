#!/usr/bin/env python3
"""Extract readable text from an ar5iv HTML file.

Run from the paper directory, pass the HTML path as an argument:
    python3 -I extract_paper.py source/paper_ar5iv.html
"""
from __future__ import annotations

import sys
from pathlib import Path

from bs4 import BeautifulSoup


def main() -> None:
    src = Path(sys.argv[1])
    soup = BeautifulSoup(src.read_text(encoding="utf-8", errors="replace"), "lxml")

    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()

    # ar5iv wraps the article in <article class="ltx_document">
    root = soup.find("article") or soup.body or soup

    lines: list[str] = []
    for el in root.find_all(
        ["h1", "h2", "h3", "h4", "h5", "h6", "p", "li", "figcaption", "tr", "div"]
    ):
        name = el.name
        if name == "div" and "ltx_para" not in (el.get("class") or []):
            continue
        text = " ".join(el.get_text(" ", strip=True).split())
        if not text:
            continue
        if name.startswith("h"):
            level = int(name[1])
            lines.append("\n" + "#" * min(level, 3) + " " + text)
        elif name == "li":
            lines.append("- " + text)
        elif name == "tr":
            cells = [
                " ".join(c.get_text(" ", strip=True).split())
                for c in el.find_all(["td", "th"])
            ]
            lines.append(" | ".join(cells))
        else:
            lines.append(text)

    out = "\n".join(lines)
    # Collapse excessive blank lines.
    while "\n\n\n" in out:
        out = out.replace("\n\n\n", "\n\n")
    out_path = src.with_name("paper_clean.txt")
    out_path.write_text(out, encoding="utf-8")
    print(f"wrote {out_path} ({len(out)} chars)")


if __name__ == "__main__":
    main()
