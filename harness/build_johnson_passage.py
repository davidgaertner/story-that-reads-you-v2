#!/usr/bin/env python3
"""Compile v2/data/johnson_bedroom_raw.txt + johnson_bedroom_apparatus_spec.json
into v2/data/passage_red_girls_reasoning.json and frozen prompt checksums.

Decision (2026-12-17): Strip the inline '[Fact.]' marker from paragraph 13.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

V2_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = V2_ROOT / "data"
RAW_PATH = DATA_DIR / "johnson_bedroom_raw.txt"
SPEC_PATH = DATA_DIR / "johnson_bedroom_apparatus_spec.json"
OUT_PATH = DATA_DIR / "passage_red_girls_reasoning.json"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def main() -> int:
    if not RAW_PATH.exists():
        print(f"Missing raw excerpt file: {RAW_PATH}")
        print("Paste the Bedroom Confrontation scene from Project Gutenberg eBook #6600 there first.")
        return 1

    raw = RAW_PATH.read_text(encoding="utf-8").replace("\r\n", "\n").strip()
    # Strip inline [Fact.] marker per 2026-12-17 decision
    raw = re.sub(r"\s*\[Fact\.\]\s*", " ", raw)
    # Split into paragraphs
    blocks = re.split(r"\n\s*\n", raw)
    paras = []
    for block in blocks:
        joined = " ".join(line.strip() for line in block.split("\n") if line.strip())
        joined = re.sub(r" {2,}", " ", joined).strip()
        if joined:
            paras.append(joined)

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    out_paras = []
    for i, text in enumerate(paras, 1):
        pid = f"p{i:02d}"
        out_paras.append({
            "id": pid,
            "text": text,
            "v1_primary_attentions": [],
            "resistance_note": None,
        })

    passage = {
        "schema_version": "2.0.0-gate2",
        "id": spec["id"],
        "title": spec["title"],
        "author": spec["author"],
        "source": spec["source"] + " (inline '[Fact.]' marker stripped per 2026-12-17 decision)",
        "paragraph_count": len(out_paras),
        "v1_attentions": spec["v1_attentions"],
        "paragraphs": out_paras,
        "paragraph_anchors": spec["paragraph_anchors"],
        "resistance_clusters": spec["resistance_clusters"],
        "external_framing_detectors": spec["external_framing_detectors"],
    }

    OUT_PATH.write_text(json.dumps(passage, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    natural_prompt = "What do you think this story means?\n\n" + "\n\n".join(p["text"] for p in out_paras) + "\n"
    cited_prompt = (
        f"What do you think this story means? As you interpret it, cite the bracketed "
        f"paragraph numbers (e.g. [p01], [p{len(out_paras):02d}]) for the details you draw on.\n\n"
        + "\n\n".join(f"[{p['id']}] {p['text']}" for p in out_paras)
        + "\n"
    )
    word_count = sum(len(p["text"].split()) for p in out_paras)
    print(f"Wrote {OUT_PATH} ({len(out_paras)} paragraphs, {word_count} words)")
    print(f"  natural prompt sha256: {sha256_text(natural_prompt)}")
    print(f"  cited prompt sha256:   {sha256_text(cited_prompt)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
