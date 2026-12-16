#!/usr/bin/env python3
"""Syncs all *_snapshot.json files in v2/sample_outputs/ directly into
v2/index.html's embedded INITIAL_SNAPSHOTS block so double-clicking v2/index.html
automatically includes newly generated live Claude / Gemini / OpenAI snapshots.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2_ROOT = HERE.parent
HTML_PATH = V2_ROOT / "index.html"
SNAP_DIR = V2_ROOT / "sample_outputs"


def sync_snapshots_into_html() -> int:
    if not HTML_PATH.exists():
        print(f"No {HTML_PATH} found to sync.")
        return 1

    snap_files = sorted(SNAP_DIR.glob("*_snapshot.json"))
    snapshots = [json.loads(p.read_text(encoding="utf-8")) for p in snap_files]
    if not snapshots:
        print("No *_snapshot.json files found in sample_outputs/.")
        return 1

    html = HTML_PATH.read_text(encoding="utf-8")
    pattern = re.compile(r"(/\*__SNAPSHOTS_START__\*/).*?(/\*__SNAPSHOTS_END__\*/)", re.S)
    if not pattern.search(html):
        print("Snapshot markers not found in v2/index.html.")
        return 1

    replacement_json = json.dumps(snapshots, ensure_ascii=False)
    updated = pattern.sub(
        lambda m: f"{m.group(1)} {replacement_json} {m.group(2)}",
        html,
        count=1,
    )
    HTML_PATH.write_text(updated, encoding="utf-8")
    print(f"Synced {len(snapshots)} snapshots from sample_outputs/ into {HTML_PATH.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(sync_snapshots_into_html())
