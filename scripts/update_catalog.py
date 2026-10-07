"""Download the live DataEstur OpenAPI spec into the package snapshot.

Usage: uv run python scripts/update_catalog.py
"""

import json
from pathlib import Path

import httpx

from dataestur.catalog import SPEC_URL, Catalog

TARGET = Path(__file__).resolve().parents[1] / "src" / "dataestur" / "data" / "openapi.json"


def main() -> None:
    spec = httpx.get(SPEC_URL, timeout=120, follow_redirects=True).raise_for_status().json()
    catalog = Catalog(spec)  # fails loudly if the spec can't be parsed
    TARGET.write_text(json.dumps(spec, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"Saved {len(catalog)} datasets (spec v{catalog.version}) to {TARGET}")


if __name__ == "__main__":
    main()
