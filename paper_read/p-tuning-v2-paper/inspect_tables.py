#!/usr/bin/env python3
"""Print every table in the ar5iv HTML with cell text, one table per block."""
from __future__ import annotations

import sys
from pathlib import Path

from bs4 import BeautifulSoup


def main() -> None:
    soup = BeautifulSoup(Path(sys.argv[1]).read_text(encoding="utf-8"), "lxml")
    tables = soup.find_all("table")
    print(f"tables: {len(tables)}")
    for idx, table in enumerate(tables):
        cap = table.find("figcaption") or table.find_previous("figcaption")
        caption = " ".join(cap.get_text(" ", strip=True).split()) if cap else ""
        print(f"\n=== TABLE {idx} === {caption[:120]}")
        for tr in table.find_all("tr"):
            cells = [
                " ".join(c.get_text(" ", strip=True).split())
                for c in tr.find_all(["td", "th"])
            ]
            if any(cells):
                print(" | ".join(cells))


if __name__ == "__main__":
    main()
