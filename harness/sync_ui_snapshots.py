#!/usr/bin/env python3
"""Syncs all *_snapshot.json files in v2/sample_outputs/ plus the Nov 17 and
Dec 16 3x3 empirical bundles directly into v2/index.html so double-clicking
v2/index.html works 100% offline with zero external requests.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2_ROOT = HERE.parent
HTML_PATH = V2_ROOT / "index.html"
SNAP_DIR = V2_ROOT / "sample_outputs"
NOV17_BUNDLE_PATH = V2_ROOT / "data" / "nov17_empirical_bundle.json"
DEC16_BUNDLE_PATH = V2_ROOT / "data" / "dec16_clean_3x3_bundle.json"
DEC16_COMPANIONS_BUNDLE_PATH = V2_ROOT / "data" / "dec16_companions_3x3_bundle.json"
DEC17_JOHNSON_BUNDLE_PATH = V2_ROOT / "data" / "dec17_johnson_clean_3x3_bundle.json"


def _replace_between_markers(html: str, start_marker: str, end_marker: str, payload_obj: object) -> str:
    pattern = re.compile(
        r"(" + re.escape(start_marker) + r").*?(" + re.escape(end_marker) + r")",
        re.S,
    )
    if not pattern.search(html):
        raise RuntimeError(f"Markers {start_marker} .. {end_marker} not found in {HTML_PATH.name}")
    compact_json = json.dumps(payload_obj, ensure_ascii=False, separators=(",", ":"))
    return pattern.sub(lambda m: f"{m.group(1)} {compact_json} {m.group(2)}", html, count=1)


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
    html = _replace_between_markers(html, "/*__SNAPSHOTS_START__*/", "/*__SNAPSHOTS_END__*/", snapshots)

    if NOV17_BUNDLE_PATH.exists() and "/*__NOV17_BUNDLE_START__*/" in html:
        nov17_obj = json.loads(NOV17_BUNDLE_PATH.read_text(encoding="utf-8"))
        html = _replace_between_markers(html, "/*__NOV17_BUNDLE_START__*/", "/*__NOV17_BUNDLE_END__*/", nov17_obj)

    if DEC16_BUNDLE_PATH.exists() and "/*__DEC16_BUNDLES_START__*/" in html:
        dec16_obj = json.loads(DEC16_BUNDLE_PATH.read_text(encoding="utf-8"))
        html = _replace_between_markers(html, "/*__DEC16_BUNDLES_START__*/", "/*__DEC16_BUNDLES_END__*/", dec16_obj)

    if DEC16_COMPANIONS_BUNDLE_PATH.exists() and "/*__DEC16_COMPANIONS_START__*/" in html:
        dec16_comp_obj = json.loads(DEC16_COMPANIONS_BUNDLE_PATH.read_text(encoding="utf-8"))
        html = _replace_between_markers(html, "/*__DEC16_COMPANIONS_START__*/", "/*__DEC16_COMPANIONS_END__*/", dec16_comp_obj)

    if DEC17_JOHNSON_BUNDLE_PATH.exists() and "/*__DEC17_JOHNSON_BUNDLES_START__*/" in html:
        dec17_obj = json.loads(DEC17_JOHNSON_BUNDLE_PATH.read_text(encoding="utf-8"))
        html = _replace_between_markers(html, "/*__DEC17_JOHNSON_BUNDLES_START__*/", "/*__DEC17_JOHNSON_BUNDLES_END__*/", dec17_obj)

    HTML_PATH.write_text(html, encoding="utf-8")
    print(f"Synced {len(snapshots)} snapshots + empirical 3x3 bundles into {HTML_PATH.name}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(sync_snapshots_into_html())
