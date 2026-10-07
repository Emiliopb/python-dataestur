"""Sanity check for the docs: run every ``python`` snippet of both READMEs
against the real API and check that both READMEs have the same structure.

Usage: uv run python scripts/check_readme.py
"""

import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
READMES = [ROOT / "README.md", ROOT / "README.es.md"]
CODE = re.compile(r"```python\n(.*?)```", re.S)
HEADING = re.compile(r"^(#{1,3}) ", re.M)


def run_snippets(path: Path) -> int:
    namespace: dict = {}
    blocks = CODE.findall(path.read_text(encoding="utf-8"))
    for i, block in enumerate(blocks, 1):
        t0 = time.monotonic()
        try:
            exec(compile(block, f"{path.name}[{i}]", "exec"), namespace)
        except Exception as exc:
            print(f"FAIL {path.name} snippet {i}: {exc!r}\n{block}")
            return 1
        print(f"ok   {path.name} snippet {i} ({time.monotonic() - t0:.1f}s)")
    return 0


def same_structure() -> int:
    levels = [HEADING.findall(p.read_text(encoding="utf-8")) for p in READMES]
    blocks = [len(CODE.findall(p.read_text(encoding="utf-8"))) for p in READMES]
    if levels[0] != levels[1] or blocks[0] != blocks[1]:
        print(f"FAIL READMEs differ: headings {levels}, python blocks {blocks}")
        return 1
    print(f"ok   same structure: {len(levels[0])} headings, {blocks[0]} python blocks")
    return 0


if __name__ == "__main__":
    failures = same_structure() + sum(run_snippets(p) for p in READMES)
    sys.exit(1 if failures else 0)
