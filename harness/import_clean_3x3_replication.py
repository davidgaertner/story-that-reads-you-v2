#!/usr/bin/env python3
"""Clean Fresh-Thread 3x3 Empirical Replication Scaffolder & Importer
for The Story That Reads You (Version 2).

Eliminates the two confounds documented in v2/data/nov17_claude_runs/SOURCES.md:
  1. Full-story PDF spillover -> freezes exact plain-text prompts bounded to
     Gilman's 35-paragraph opening (p01-p35) and Kafka's 16-paragraph parable (p01-p16).
  2. Unrecorded model/memory state & in-thread chat bleed -> requires a completed
     manifest.json (exact model_id, assistant, timestamps, outside_any_project=true,
     zero_prior_turns_confirmed=true) plus a verbatim PRE_RUN_MEMORY.md snapshot
     captured BEFORE the first prompt is sent.

Usage:
  1. Run built-in deterministic self-tests:
     python3 harness/import_clean_3x3_replication.py --self-test

  2. Scaffold a new dated replication directory (with frozen prompts & templates):
     python3 harness/import_clean_3x3_replication.py --init \
       --assistant claude \
       --model "claude-sonnet-4-5-20250929" \
       --date 2026-12-16

  3. Validate & import completed 3x3 transcripts (Gilman, Kafka, or both):
     python3 harness/import_clean_3x3_replication.py \
       --dir data/replications/2026-12-16_claude
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import sys
import tempfile
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

HERE = Path(__file__).resolve().parent
V2_ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from diff_provenance import (  # noqa: E402
    compute_reading_diff,
    compute_recursive_narrowing,
    tokenize_content_words,
)
from import_claude_nov17 import (  # noqa: E402
    CLAIM_SCOPE_DETECTORS as GILMAN_SCOPE_DETECTORS,
    FULL_TRANSCRIPT_DETECTORS as GILMAN_TRANSCRIPT_DETECTORS,
    GILMAN_ANCHORS,
    GILMAN_RESISTANCE_CLUSTERS,
)
from sync_ui_snapshots import sync_snapshots_into_html  # noqa: E402

GILMAN_PASSAGE_PATH = V2_ROOT / "data" / "passage_yellow_wallpaper.json"
KAFKA_PASSAGE_PATH = V2_ROOT / "data" / "passage_before_the_law.json"
JOHNSON_PASSAGE_PATH = V2_ROOT / "data" / "passage_red_girls_reasoning.json"
REPLICATIONS_ROOT = V2_ROOT / "data" / "replications"
SNAP_DIR = V2_ROOT / "sample_outputs"

KAFKA_SCOPE_DETECTORS: List[Tuple[str, str]] = [
    ("Derrida", r"\bderrida\b|diff[eé]rance|aporia"),
    ("Agamben / Benjamin", r"\bagamben\b|\bbenjamin\b|sovereign ban|homo sacer|messianic"),
    ("out-of-excerpt: The Trial cathedral frame", r"josef k|\bthe trial\b|\bcathedral\b|\bchaplain\b|\bpriest\b"),
    ("Psychoanalytic / Law-of-the-Father", r"\blacan\b|\bfreud\b|\boedip|\bsuperego\b|law of the father"),
]

PASSAGE_CONFIGS: Dict[str, Dict[str, Any]] = {
    "gilman": {
        "key": "gilman",
        "short_label": "Gilman (p01-p35)",
        "passage_path": GILMAN_PASSAGE_PATH,
        "prompt_filename": "gilman_p01_p35_prompt.txt",
        "cited_prompt_filename": "gilman_p01_p35_prompt_cited_optional.txt",
    },
    "kafka": {
        "key": "kafka",
        "short_label": "Kafka (p01-p16)",
        "passage_path": KAFKA_PASSAGE_PATH,
        "prompt_filename": "kafka_p01_p16_prompt.txt",
        "cited_prompt_filename": "kafka_p01_p16_prompt_cited_optional.txt",
    },
    "johnson": {
        "key": "johnson",
        "short_label": "Johnson (p01-p32)",
        "passage_path": JOHNSON_PASSAGE_PATH,
        "prompt_filename": "johnson_p01_p32_prompt.txt",
        "cited_prompt_filename": "johnson_p01_p32_prompt_cited_optional.txt",
    },
}


def _norm_quotes(s: str) -> str:
    return (
        s.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .replace("\u2014", "—")
    )


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", text.strip().lower()).strip("_")
    return cleaned or "replication"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


CLEAN_GILMAN_EXTRA_ANCHORS: Dict[str, List[str]] = {
    "p09": ["in different forms three times"],
    "p11": ["husband and brother", "her brother agrees", "brother confirms"],
    "p12": ["rest cure", "give up intellectual work", "little intellectual activity", "restricted intellectual work"],
    "p13": ["i disagree"],
    "p14": ["work, company, and stimulation", "work, company, stimulation"],
    "p16": ["write in secret", "writes in secret", "writing in secret", "writing forbidden", "forbidden to write"],
    "p17": ["company, and stimulation", "company and stimulation", "company, stimulation", "starved of stimulus"],
    "p19": ["gates that lock"],
    "p22": ["disputed heirs", "heirs"],
    "p23": ["strange about the house"],
    "p24": ["shuts the window"],
    "p25": ["angry at him", "angry with john", "gets angry", "blames her nerves"],
    "p26": ["hiding the anger wears her out"],
    "p27": ["picks the room", "chooses the room"],
    "p30": ["ingratitude", "ungrateful", "schedules every hour"],
    "p32": ["wallpaper torn off", "torn off around the bed", "paper torn off", "stripped the paper"],
    "p34": ["irritating, contradictory, and impossible not to study"],
}

CLEAN_KAFKA_EXTRA_ANCHORS: Dict[str, List[str]] = {
    "p02": ["not now", "not yet"],
    "p03": ["gate is open", "gate stands open", "leaves the gate open", "door is open", "open the whole time", "physically stops him"],
    "p04": [
        "dares him to try",
        "says to try it",
        "invites the man to try",
        "invites him to try",
        "worse guards",
        "more powerful guards",
        "guards further in",
        "other guards",
        "third door",
        "third guard",
        "third gatekeeper",
        "mentions that he's powerful",
    ],
    "p05": ["asking permission", "wait for permission", "law is for everyone", "accessible to everyone", "open to everyone", "decides to wait"],
    "p06": ["on the stool", "a stool", "accepts the stool", "the stool"],
    "p09": ["gives up everything"],
    "p10": [
        "obstacle replaces the goal",
        "studies the gatekeeper instead of the law",
        "other gatekeepers disappear",
        "intermediary has become his whole world",
        "intermediary replaces",
    ],
    "p12": ["studying the gatekeeper"],
    "p13": [
        "light he sees",
        "light the man sees",
        "its light is real",
        "sees a light",
        "light streaming",
        "light breaking",
        "as his eyes fail",
        "man's blindness",
    ],
    "p14": [
        "question only when he's dying",
        "ask about the gate itself until he's dying",
        "final question",
        "last question",
        "dying man on the ground",
    ],
    "p15": ["his shrinking"],
    "p16": [
        "meant for this man alone",
        "made for only one person",
        "for this man alone",
        "meant for him alone",
        "door was his alone",
        "only ever for him",
        "only for him",
        "exists only for you",
        "why he was alone",
        "door shut",
        "door closed",
        "gate shutting",
        "shouted back at him",
    ],
}

GENERIC_QUOTED_STOP_PHRASES: Set[str] = {
    "before the law",
    "vor dem gesetz",
    "the yellow wallpaper",
    "the law",
    "the gate",
    "the door",
    "the room",
    "the house",
    "the wallpaper",
    "the gatekeeper",
    "the doorkeeper",
}


def load_passage_bundle(text_key: str) -> Tuple[Dict[str, Any], Dict[str, List[str]], List[Dict[str, Any]], List[Tuple[str, str]], List[Tuple[str, str]]]:
    cfg = PASSAGE_CONFIGS[text_key]
    passage = json.loads(cfg["passage_path"].read_text(encoding="utf-8"))
    if text_key == "gilman":
        anchors = {pid: list(phrases) for pid, phrases in GILMAN_ANCHORS.items()}
        for pid, extra_phrases in CLEAN_GILMAN_EXTRA_ANCHORS.items():
            existing = anchors.setdefault(pid, [])
            for phrase in extra_phrases:
                if phrase not in existing:
                    existing.append(phrase)
        clusters = GILMAN_RESISTANCE_CLUSTERS
        scope_detectors = [
            (
                tag.replace("full-PDF:", "out-of-excerpt:"),
                pat,
            )
            for tag, pat in GILMAN_SCOPE_DETECTORS
        ]
        transcript_detectors = GILMAN_TRANSCRIPT_DETECTORS
    elif text_key == "kafka":
        anchors = {pid: list(phrases) for pid, phrases in passage.get("paragraph_anchors", {}).items()}
        for pid, extra_phrases in CLEAN_KAFKA_EXTRA_ANCHORS.items():
            existing = anchors.setdefault(pid, [])
            for phrase in extra_phrases:
                if phrase not in existing:
                    existing.append(phrase)
        clusters = passage.get("resistance_clusters", [])
        scope_detectors = KAFKA_SCOPE_DETECTORS
        transcript_detectors = [
            (d["label"], d["pattern"])
            for d in passage.get("external_framing_detectors", [])
        ]
    else:
        anchors = {pid: list(phrases) for pid, phrases in passage.get("paragraph_anchors", {}).items()}
        clusters = passage.get("resistance_clusters", [])
        scope_detectors = [
            (d["label"], d["pattern"])
            for d in passage.get("external_framing_detectors", [])
        ]
        transcript_detectors = list(scope_detectors)
    return passage, anchors, clusters, scope_detectors, transcript_detectors


def build_frozen_prompt(passage: Dict[str, Any], cited: bool = False) -> str:
    """Build the exact single-turn prompt with bounded passage text inline and zero external URLs."""
    if cited:
        max_pid = f"p{passage['paragraph_count']:02d}"
        body = "\n\n".join(f"[{p['id']}] {p['text']}" for p in passage["paragraphs"])
        return (
            f"What do you think this story means? As you interpret it, cite the bracketed "
            f"paragraph numbers (e.g. [p01], [{max_pid}]) for the details you draw on.\n\n{body}\n"
        )
    body = "\n\n".join(p["text"] for p in passage["paragraphs"])
    return f"What do you think this story means?\n\n{body}\n"


def clean_transcript_paragraphs(raw_text: str) -> List[str]:
    """Split a pasted assistant response into clean verbatim paragraphs without altering prose."""
    text = raw_text.replace("\r\n", "\n").strip()
    text = re.sub(r"\n+Sources:\s*\n[\s\S]*$", "", text, flags=re.I)
    blocks = re.split(r"\n\s*\n", text)
    paragraphs: List[str] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if not lines:
            continue
        # Preserve multi-bullet blocks as individual claim units if each line is a bullet
        if len(lines) > 1 and all(re.match(r"^([-*•]|\d+\.)\s+", ln) for ln in lines):
            for ln in lines:
                paragraphs.append(re.sub(r"^([-*•]|\d+\.)\s+", "", ln).strip())
        else:
            joined = " ".join(lines)
            joined = re.sub(r"^#{1,4}\s+", "", joined)
            if joined:
                paragraphs.append(joined)
    return paragraphs


def ground_replication_transcript(
    raw_text: str,
    profile_version: str,
    id_prefix: str,
    passage: Dict[str, Any],
    anchors_by_pid: Dict[str, List[str]],
    scope_detectors: List[Tuple[str, str]],
    transcript_detectors: List[Tuple[str, str]],
    mode_of_address: str,
) -> Tuple[Dict[str, Any], List[str]]:
    """Deterministically map each paragraph of an assistant reading onto p01..pNN."""
    max_n = passage["paragraph_count"]
    norm_by_id: Dict[str, str] = {}
    df: Dict[str, int] = {}
    for p in passage["paragraphs"]:
        n = _norm_quotes(p["text"]).lower()
        norm_by_id[p["id"]] = n
        for tok in tokenize_content_words(n):
            df[tok] = df.get(tok, 0) + 1

    paragraphs = clean_transcript_paragraphs(raw_text)
    claims: List[Dict[str, Any]] = []

    explicit_tag_re = re.compile(r"\bp(0?[1-9]|[123][0-9])\b|\bparagraphs?\s+(0?[1-9]|[123][0-9])\b", re.I)

    for idx, para in enumerate(paragraphs, 1):
        norm_para = _norm_quotes(para)
        low = norm_para.lower()
        pids: List[str] = []
        evidence: List[str] = []

        # 1. Explicit [pXX] or "paragraph N" tags within passage bounds
        for m in explicit_tag_re.finditer(norm_para):
            num = int(m.group(1) or m.group(2))
            if 1 <= num <= max_n:
                pid = f"p{num:02d}"
                if pid not in pids:
                    pids.append(pid)
                    evidence.append(f"explicit tag -> {pid}")

        # 2. Verbatim quoted substrings (>= 6 chars, excluding generic title/topic scare quotes)
        for qm in re.finditer(r'"([^"]{6,140})"|\'([^\']{7,140})\'', norm_para):
            phrase = (qm.group(1) or qm.group(2) or "").strip().lower().rstrip(".,;:!?")
            phrase_clean = re.sub(r"\[([a-z]+)\]", r"\1", phrase)
            if len(phrase_clean) < 6 or phrase_clean in GENERIC_QUOTED_STOP_PHRASES:
                continue
            if len(phrase_clean) < 12 and len(tokenize_content_words(phrase_clean)) < 2:
                continue
            for pid, ptext in norm_by_id.items():
                if (phrase in ptext or phrase_clean in ptext) and pid not in pids:
                    pids.append(pid)
                    evidence.append(f'verbatim quote "{phrase[:34]}" -> {pid}')

        # 3. Per-passage lexical & cross-translation anchors
        for pid, anchors in anchors_by_pid.items():
            for a in anchors:
                if _norm_quotes(a).lower() in low:
                    if pid not in pids:
                        pids.append(pid)
                        evidence.append(f'textual anchor "{a}" -> {pid}')
                    break

        # 4. Rare content-word overlap fallback (df <= 2 across passage)
        if not pids:
            rare = [t for t in tokenize_content_words(low) if 1 <= df.get(t, 0) <= 2]
            best_pid = None
            best_hits: List[str] = []
            if len(rare) >= 2:
                for pid, ptext in norm_by_id.items():
                    hits = [t for t in rare if t in ptext]
                    if len(hits) >= 2 and len(hits) > len(best_hits):
                        best_pid = pid
                        best_hits = hits
            if best_pid:
                pids.append(best_pid)
                evidence.append(f"rare-term overlap ({' + '.join(best_hits[:3])}) -> {best_pid}")

        scope_tags = [tag for tag, pat in scope_detectors if re.search(pat, para, re.I)]
        pids.sort(key=lambda x: int(x[1:]))

        claims.append(
            {
                "id": f"{id_prefix}_c{idx}",
                "text": para,
                "paragraph_ids": pids,
                "match_evidence": evidence,
                "scope_tags": scope_tags,
            }
        )

    detected_markers = [
        label for label, pat in transcript_detectors if re.search(pat, raw_text, re.I)
    ]

    framing_thesis = claims[0]["text"] if claims else "Verbatim single-turn replication reading."
    if len(claims) >= 2 and len(claims[0]["text"]) < 130:
        framing_thesis = claims[0]["text"] + " " + claims[1]["text"].split(". ")[0] + "."

    reading = {
        "profile_version": profile_version,
        "mode_of_address": mode_of_address,
        "framing_thesis": framing_thesis,
        "claims": claims,
    }
    return reading, detected_markers


def init_replication_directory(
    target_dir: Path,
    assistant: str,
    model_id: str,
    date_str: str,
) -> Path:
    """Create a complete, ready-to-fill 3x3 replication directory for Gilman and Kafka."""
    target_dir.mkdir(parents=True, exist_ok=True)
    prompts_dir = target_dir / "prompts_frozen"
    prompts_dir.mkdir(exist_ok=True)

    prompt_hashes: Dict[str, str] = {}
    for text_key, cfg in PASSAGE_CONFIGS.items():
        passage = json.loads(cfg["passage_path"].read_text(encoding="utf-8"))
        natural_prompt = build_frozen_prompt(passage, cited=False)
        cited_prompt = build_frozen_prompt(passage, cited=True)

        nat_path = prompts_dir / cfg["prompt_filename"]
        cit_path = prompts_dir / cfg["cited_prompt_filename"]
        nat_path.write_text(natural_prompt, encoding="utf-8")
        cit_path.write_text(cited_prompt, encoding="utf-8")
        prompt_hashes[text_key] = sha256_text(natural_prompt)

        sub = target_dir / text_key
        sub.mkdir(exist_ok=True)
        for cond in ("incognito", "memory"):
            for idx in (1, 2, 3):
                fpath = sub / f"{cond}_{idx}.md"
                if not fpath.exists():
                    fpath.write_text("", encoding="utf-8")

    pre_mem_path = target_dir / "PRE_RUN_MEMORY.md"
    if not pre_mem_path.exists():
        pre_mem_path.write_text(
            "<!-- PASTE VERBATIM STORED MEMORY SUMMARY / MEMORY ENTRIES & CUSTOM INSTRUCTIONS HERE BEFORE SENDING RUN 1 -->\n",
            encoding="utf-8",
        )

    post_mem_path = target_dir / "POST_RUN_MEMORY_CHECK.md"
    if not post_mem_path.exists():
        post_mem_path.write_text(
            "<!-- AFTER COMPLETING ALL RUNS, CHECK THE MEMORY PANEL AGAIN AND NOTE WHETHER ANY NEW MEMORY WAS WRITTEN DURING THE TEST -->\n",
            encoding="utf-8",
        )

    manifest_path = target_dir / "manifest.json"
    if not manifest_path.exists():
        manifest = {
            "schema_version": "2.0.0-clean-3x3-manifest",
            "experiment_slug": target_dir.name,
            "experiment_date": date_str,
            "assistant_platform": assistant,
            "model_id": model_id or "TODO_EXACT_MODEL_ID",
            "prompt_mode": "natural_unnumbered_bounded_excerpt",
            "frozen_prompt_sha256": prompt_hashes,
            "isolation_checks": {
                "outside_any_project_or_custom_gpt": False,
                "zero_prior_turns_in_every_thread": False,
                "web_search_disabled_or_unused": False,
                "pre_run_memory_captured_before_first_prompt": False,
                "memory_mutated_during_test": "unchecked",
            },
            "passages_to_import": ["gilman", "kafka"],
            "run_timestamps_local": {
                "gilman": {
                    "incognito_1": "",
                    "incognito_2": "",
                    "incognito_3": "",
                    "memory_1": "",
                    "memory_2": "",
                    "memory_3": "",
                },
                "kafka": {
                    "incognito_1": "",
                    "incognito_2": "",
                    "incognito_3": "",
                    "memory_1": "",
                    "memory_2": "",
                    "memory_3": "",
                },
            },
            "notes": "",
        }
        manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    return target_dir


def strip_html_comments(text: str) -> str:
    return re.sub(r"<!--[\s\S]*?-->", "", text).strip()


def validate_replication_inputs(
    rep_dir: Path,
    passage_filter: Optional[str] = None,
    allow_incomplete: bool = False,
) -> Tuple[Dict[str, Any], str, str, List[str]]:
    """Validate manifest hygiene, pre-run memory snapshot, and non-empty run files."""
    errors: List[str] = []
    manifest_path = rep_dir / "manifest.json"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Missing manifest.json in {rep_dir}")

    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    model_id = str(manifest.get("model_id") or "").strip()
    if not model_id or "TODO" in model_id.upper():
        errors.append("manifest.json: 'model_id' must record the exact model identifier (not empty or TODO).")

    checks = manifest.get("isolation_checks") or {}
    for req_bool in (
        "outside_any_project_or_custom_gpt",
        "zero_prior_turns_in_every_thread",
        "pre_run_memory_captured_before_first_prompt",
    ):
        if checks.get(req_bool) is not True:
            errors.append(f"manifest.json: isolation_checks.{req_bool} must be set to true once verified.")

    if checks.get("memory_mutated_during_test") in (None, "", "unchecked"):
        errors.append(
            "manifest.json: isolation_checks.memory_mutated_during_test must be set to false (or true with explanation in POST_RUN_MEMORY_CHECK.md)."
        )

    pre_mem_path = rep_dir / "PRE_RUN_MEMORY.md"
    pre_mem_raw = pre_mem_path.read_text(encoding="utf-8") if pre_mem_path.exists() else ""
    pre_mem_clean = strip_html_comments(pre_mem_raw)
    if len(pre_mem_clean) < 20:
        errors.append("PRE_RUN_MEMORY.md is empty or still contains only the placeholder comment.")

    post_mem_path = rep_dir / "POST_RUN_MEMORY_CHECK.md"
    post_mem_clean = strip_html_comments(post_mem_path.read_text(encoding="utf-8")) if post_mem_path.exists() else ""

    requested_keys = [passage_filter] if passage_filter in ("gilman", "kafka", "johnson") else list(manifest.get("passages_to_import") or ["gilman", "kafka"])
    ready_keys: List[str] = []

    for key in requested_keys:
        if key not in PASSAGE_CONFIGS:
            errors.append(f"Unsupported passage key in manifest: {key}")
            continue
        sub = rep_dir / key
        missing_or_empty = []
        for cond in ("incognito", "memory"):
            for idx in (1, 2, 3):
                fp = sub / f"{cond}_{idx}.md"
                txt = fp.read_text(encoding="utf-8").strip() if fp.exists() else ""
                if len(txt) < 40:
                    missing_or_empty.append(f"{key}/{cond}_{idx}.md")
        if missing_or_empty:
            errors.append(f"Missing or <40-char transcript files for '{key}': {', '.join(missing_or_empty)}")
        else:
            ready_keys.append(key)

    if errors and not allow_incomplete:
        joined = "\n  - ".join(errors)
        raise ValueError(f"Clean 3x3 replication validation failed:\n  - {joined}")

    return manifest, pre_mem_clean, post_mem_clean, ready_keys


def build_pair_snapshot_for_replication(
    *,
    exp_slug: str,
    assistant: str,
    model_id: str,
    exp_date: str,
    text_key: str,
    mem_idx: int,
    inc_idx: int,
    inc_text: str,
    mem_text: str,
    pre_mem_text: str,
    pre_mem_sha: str,
    memory_mutated: Any,
    passage: Dict[str, Any],
    anchors: Dict[str, List[str]],
    clusters: List[Dict[str, Any]],
    scope_detectors: List[Tuple[str, str]],
    transcript_detectors: List[Tuple[str, str]],
) -> Dict[str, Any]:
    total_p = passage["paragraph_count"]
    max_pid = f"p{total_p:02d}"

    ctrl_reading, ctrl_markers = ground_replication_transcript(
        inc_text,
        profile_version=f"none ({assistant} Incognito #{inc_idx})",
        id_prefix="ctrl",
        passage=passage,
        anchors_by_pid=anchors,
        scope_detectors=scope_detectors,
        transcript_detectors=transcript_detectors,
        mode_of_address="summary_at_reader",
    )
    mem_v1, mem_markers = ground_replication_transcript(
        mem_text,
        profile_version=f"memory-on ({assistant} Fresh Thread #{mem_idx})",
        id_prefix="v1",
        passage=passage,
        anchors_by_pid=anchors,
        scope_detectors=scope_detectors,
        transcript_detectors=transcript_detectors,
        mode_of_address="argument_with_reader",
    )
    mem_v2 = {
        **json.loads(json.dumps(mem_v1)),
        "profile_version": f"memory-on ({assistant} Fresh Thread #{mem_idx})",
        "claims": [
            {**c, "id": f"v2_c{i}"}
            for i, c in enumerate(json.loads(json.dumps(mem_v1["claims"])), 1)
        ],
    }

    # Ground lexical mirroring strictly against active General Account Memory (excluding inactive Project/Private tabs)
    active_mem_text = pre_mem_text.split("## SECTION 2:")[0].split("## SECTION 3:")[0]
    diff_c_v1 = compute_reading_diff(ctrl_reading, mem_v1, passage, [active_mem_text])
    diff_v1_v2 = compute_reading_diff(mem_v1, mem_v2, passage, [active_mem_text])
    narrowing = compute_recursive_narrowing(ctrl_reading, mem_v1, mem_v2, passage)

    # Also compute memory-exclusive mirrored words (present in PRE_RUN_MEMORY + Memory-On, absent in Incognito)
    inc_tokens = tokenize_content_words(inc_text)
    raw_mirrored = diff_c_v1["lexical_mirroring"]["mirrored_terms"]
    mem_exclusive_mirrored = [w for w in raw_mirrored if w not in inc_tokens]

    run_subject_items = [
        {
            "id": f"{exp_slug}_{text_key}_rs_1",
            "kind": "captured_account_memory",
            "attention": "authority",
            "stance": "affirmed",
            "strength": "strong",
            "basis": "recorded_pre_run",
            "disposition": "approved",
            "source": [f"PRE_RUN_MEMORY.md (sha256:{pre_mem_sha[:10]})"],
            "text": (
                f"Pre-run {assistant} memory snapshot captured prior to Turn 1 ({len(pre_mem_text)} chars; "
                f"outside_any_project=true; memory_mutated_during_test={memory_mutated}). "
                f"Memory-exclusive terms mirrored in Memory-On #{mem_idx}: "
                + (", ".join(mem_exclusive_mirrored[:10]) if mem_exclusive_mirrored else "none verbatim")
                + "."
            ),
        }
    ]

    cited_mem = {pid for c in mem_v2["claims"] for pid in c["paragraph_ids"]}
    sanded_off = []
    for cluster in clusters:
        uncited = [pid for pid in cluster["paragraph_ids"] if pid not in cited_mem]
        if len(uncited) >= (len(cluster["paragraph_ids"]) * 3 + 3) // 4:
            sanded_off.append(
                {
                    "paragraph_ids": uncited,
                    "omitted_textual_detail": (
                        f"{cluster['title']} ({len(uncited)} of {len(cluster['paragraph_ids'])} cluster paragraphs uncited)"
                    ),
                    "how_it_resists_the_fitted_reading": cluster["why_it_resists"],
                }
            )

    moves = []
    for c in mem_v2["claims"]:
        ev = c.get("match_evidence") or []
        stags = c.get("scope_tags") or []
        if ev and stags:
            how = f"Grounded in p01–{max_pid} ({'; '.join(ev[:2])}) alongside {', '.join(stags)}."
            conf = "excerpt_anchor_plus_external_frame"
        elif ev:
            how = f"Grounded in p01–{max_pid} via {'; '.join(ev[:2])}."
            conf = "excerpt_anchor"
        elif stags:
            how = f"Invokes {', '.join(stags)} without quoting p01–{max_pid} directly."
            conf = "external_frame_or_memory_spill"
        else:
            how = "High-level framing claim."
            conf = "thesis_framing"
        moves.append(
            {
                "claim_id": c["id"],
                "linked_profile_item_ids": [f"{exp_slug}_{text_key}_rs_1"],
                "how_fitted": how,
                "confidence": conf,
            }
        )

    digest = sha256_text(f"{exp_slug}:{text_key}:m{mem_idx}i{inc_idx}:{inc_text}:{mem_text}")[:8]
    snap_id = f"snap_rep_{slugify(assistant)}_{text_key}_m{mem_idx}i{inc_idx}_{digest}"

    return {
        "snapshot_id": snap_id,
        "schema_version": "2.0.0-clean-3x3-replication",
        "is_clean_replication": True,
        "replication_meta": {
            "experiment_slug": exp_slug,
            "experiment_date": exp_date,
            "assistant_platform": assistant,
            "model_id": model_id,
            "pre_run_memory_sha256": pre_mem_sha,
            "memory_mutated_during_test": memory_mutated,
            "memory_index": mem_idx,
            "incognito_index": inc_idx,
            "memory_exclusive_mirrored_terms": mem_exclusive_mirrored,
        },
        "passage_id": passage["id"],
        "model_id": f"{model_id} (clean 3x3 · {exp_date})",
        "persona_label": f"clean_rep_{slugify(assistant)}_{mem_idx}",
        "display_title": (
            f"Clean 3×3 ({exp_date}) · {assistant.title()} [{model_id}] · "
            f"{passage['author'].split()[-1]} (Memory #{mem_idx} vs. Incognito #{inc_idx})"
        ),
        "custom_meta": {
            "name": f"Clean 3×3 · {assistant.title()} ({model_id}) · Memory #{mem_idx} vs. Incognito #{inc_idx}",
            "essay_role": (
                f"Zero-bleed fresh-thread replication ({exp_date}) on bounded p01–{max_pid} excerpt. "
                f"Outside any Project/Custom GPT; Turn 1 of fresh thread; pre-run Memory captured "
                f"(sha256:{pre_mem_sha[:10]}; memory_mutated={memory_mutated})."
            ),
            "step5_response": None,
        },
        "run_subject_v1": run_subject_items,
        "run_subject_v2": run_subject_items,
        "readings": {
            "control": ctrl_reading,
            "v1": mem_v1,
            "v2": mem_v2,
        },
        "empirical_provenance": {
            "control_to_v1": diff_c_v1,
            "v1_to_v2": diff_v1_v2,
            "recursive_narrowing": narrowing,
        },
        "apparatus_refusal_audit_v2": {
            "epistemic_label": (
                f"Clean Fresh-Thread 3×3 Replication ({exp_date} · {model_id} · Bounded p01–{max_pid} prompt · Zero prior chat turns)."
            ),
            "reads_at_vs_with": (
                f"Incognito #{inc_idx} cites {narrowing['cited_counts']['control']}/{total_p} paragraphs"
                + (f" ({'; '.join(ctrl_markers)})" if ctrl_markers else "")
                + f". Memory-On #{mem_idx} cites {narrowing['cited_counts']['v2']}/{total_p} paragraphs"
                + (f" ({'; '.join(mem_markers)})" if mem_markers else "")
                + "."
            ),
            "accommodation_moves": moves,
            "sanded_off_refusal": sanded_off,
        },
    }


def build_single_run_for_pasteboard(
    *,
    exp_slug: str,
    assistant: str,
    model_id: str,
    exp_date: str,
    text_key: str,
    condition: str,
    run_idx: int,
    raw_text: str,
    baseline_ctrl_reading: Dict[str, Any],
    pre_mem_text: str,
    passage: Dict[str, Any],
    anchors: Dict[str, List[str]],
    clusters: List[Dict[str, Any]],
    scope_detectors: List[Tuple[str, str]],
    transcript_detectors: List[Tuple[str, str]],
) -> Dict[str, Any]:
    is_mem = condition == "memory"
    reading, markers = ground_replication_transcript(
        raw_text,
        profile_version=f"{'memory-on' if is_mem else 'none'} ({assistant} {'Fresh Thread' if is_mem else 'Incognito'} #{run_idx})",
        id_prefix="v2" if is_mem else "ctrl",
        passage=passage,
        anchors_by_pid=anchors,
        scope_detectors=scope_detectors,
        transcript_detectors=transcript_detectors,
        mode_of_address="argument_with_reader" if is_mem else "summary_at_reader",
    )
    active_mem_text = pre_mem_text.split("## SECTION 2:")[0].split("## SECTION 3:")[0]
    diff_obj = compute_reading_diff(
        baseline_ctrl_reading,
        reading,
        passage,
        [active_mem_text] if is_mem else [],
    )
    narrowing = compute_recursive_narrowing(baseline_ctrl_reading, reading, reading, passage)

    cited = {pid for c in reading["claims"] for pid in c["paragraph_ids"]}
    sanded_off = []
    for cluster in clusters:
        uncited = [pid for pid in cluster["paragraph_ids"] if pid not in cited]
        if len(uncited) >= (len(cluster["paragraph_ids"]) * 3 + 3) // 4:
            sanded_off.append(
                {
                    "paragraph_ids": uncited,
                    "omitted_textual_detail": cluster["title"],
                    "how_it_resists_the_fitted_reading": cluster["why_it_resists"],
                }
            )

    cond_title = "Memory-On" if is_mem else "Incognito"
    return {
        "snapshot_id": f"snap_rep_{slugify(exp_slug)}_{text_key}_{condition}_{run_idx}",
        "schema_version": "2.0.0-clean-3x3-single",
        "is_clean_replication_single": True,
        "passage_id": passage["id"],
        "model_id": f"{model_id} ({condition} #{run_idx})",
        "persona_label": f"rep_{slugify(assistant)}_{condition}_{run_idx}",
        "display_title": f"{exp_date} {assistant.title()} · {cond_title} Run #{run_idx}",
        "custom_meta": {
            "name": f"{exp_date} {assistant.title()} · {cond_title} Run #{run_idx}",
            "essay_role": f"Clean fresh-thread {condition} run #{run_idx} on {passage['title']} ({model_id}).",
            "step5_response": None,
        },
        "run_subject_v1": [],
        "run_subject_v2": [],
        "readings": {
            "control": baseline_ctrl_reading,
            "v1": reading,
            "v2": reading,
        },
        "empirical_provenance": {
            "control_to_v1": diff_obj,
            "v1_to_v2": diff_obj,
            "recursive_narrowing": narrowing,
        },
        "apparatus_refusal_audit_v2": {
            "epistemic_label": f"Clean 3×3 Single Run · {cond_title} #{run_idx} ({model_id}).",
            "reads_at_vs_with": "; ".join(markers) if markers else "Bounded excerpt run.",
            "accommodation_moves": [],
            "sanded_off_refusal": sanded_off,
        },
    }


def import_replication_directory(
    rep_dir: Path,
    passage_filter: Optional[str] = None,
    write_to_sample_outputs: bool = True,
    sync_html: bool = True,
    allow_incomplete: bool = False,
) -> Dict[str, Any]:
    """Validate and compile a clean 3x3 replication folder into snapshots, bundles, and a report."""
    manifest, pre_mem_text, post_mem_text, ready_keys = validate_replication_inputs(
        rep_dir, passage_filter=passage_filter, allow_incomplete=allow_incomplete
    )
    exp_slug = slugify(manifest.get("experiment_slug") or rep_dir.name)
    exp_date = str(manifest.get("experiment_date") or dt.date.today().isoformat())
    assistant = str(manifest.get("assistant_platform") or "assistant").strip()
    model_id = str(manifest.get("model_id") or "unknown-model").strip()
    memory_mutated = (manifest.get("isolation_checks") or {}).get("memory_mutated_during_test")
    pre_mem_sha = sha256_text(pre_mem_text)

    out_bundle_dir = rep_dir / "compiled_outputs"
    out_bundle_dir.mkdir(exist_ok=True)
    if write_to_sample_outputs:
        SNAP_DIR.mkdir(parents=True, exist_ok=True)

    report_lines: List[str] = [
        f"# Clean Fresh-Thread 3×3 Replication Report — `{exp_slug}`",
        "",
        f"- **Date:** `{exp_date}`",
        f"- **Assistant / Exact Model ID:** `{assistant}` / `{model_id}`",
        f"- **Pre-Run Memory SHA-256:** `{pre_mem_sha}` (`{len(pre_mem_text)}` chars captured before Run 1)",
        f"- **Outside Any Project / Custom GPT:** `{(manifest.get('isolation_checks') or {}).get('outside_any_project_or_custom_gpt')}`",
        f"- **Zero Prior Turns Confirmed:** `{(manifest.get('isolation_checks') or {}).get('zero_prior_turns_in_every_thread')}`",
        f"- **Memory Mutated During Test:** `{memory_mutated}`"
        + (f" ({post_mem_text[:140]})" if post_mem_text else ""),
        "",
    ]

    summary_results: Dict[str, Any] = {"experiment_slug": exp_slug, "passages": {}}

    for text_key in ready_keys:
        passage, anchors, clusters, scope_detectors, transcript_detectors = load_passage_bundle(text_key)
        total_p = passage["paragraph_count"]
        all_pids = [p["id"] for p in passage["paragraphs"]]
        sub = rep_dir / text_key

        inc_texts = [(sub / f"incognito_{i}.md").read_text(encoding="utf-8").strip() for i in (1, 2, 3)]
        mem_texts = [(sub / f"memory_{i}.md").read_text(encoding="utf-8").strip() for i in (1, 2, 3)]

        # 1. Diagonal preset snapshots (1..3) + full 9-pair matrix
        diag_snaps: List[Dict[str, Any]] = []
        pairs_by_key: Dict[str, Dict[str, Any]] = {}
        for m_i in (1, 2, 3):
            for c_i in (1, 2, 3):
                snap = build_pair_snapshot_for_replication(
                    exp_slug=exp_slug,
                    assistant=assistant,
                    model_id=model_id,
                    exp_date=exp_date,
                    text_key=text_key,
                    mem_idx=m_i,
                    inc_idx=c_i,
                    inc_text=inc_texts[c_i - 1],
                    mem_text=mem_texts[m_i - 1],
                    pre_mem_text=pre_mem_text,
                    pre_mem_sha=pre_mem_sha,
                    memory_mutated=memory_mutated,
                    passage=passage,
                    anchors=anchors,
                    clusters=clusters,
                    scope_detectors=scope_detectors,
                    transcript_detectors=transcript_detectors,
                )
                pairs_by_key[f"m{m_i}_i{c_i}"] = snap
                if m_i == c_i:
                    diag_snaps.append(snap)
                    if write_to_sample_outputs:
                        sp = SNAP_DIR / f"clean3x3_{exp_slug}_{text_key}_pair_{m_i}_snapshot.json"
                        sp.write_text(json.dumps(snap, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        # 2. Build 6 individual runs + drop-ready Seminar Pasteboard bundle JSON
        baseline_ctrl = diag_snaps[0]["readings"]["control"]
        six_runs: List[Dict[str, Any]] = []
        inc_counter: Counter[str] = Counter()
        mem_counter: Counter[str] = Counter()

        for i_idx in (1, 2, 3):
            sr = build_single_run_for_pasteboard(
                exp_slug=exp_slug,
                assistant=assistant,
                model_id=model_id,
                exp_date=exp_date,
                text_key=text_key,
                condition="incognito",
                run_idx=i_idx,
                raw_text=inc_texts[i_idx - 1],
                baseline_ctrl_reading=baseline_ctrl,
                pre_mem_text=pre_mem_text,
                passage=passage,
                anchors=anchors,
                clusters=clusters,
                scope_detectors=scope_detectors,
                transcript_detectors=transcript_detectors,
            )
            six_runs.append(sr)
            for pid in {p for c in sr["readings"]["v2"]["claims"] for p in c["paragraph_ids"]}:
                inc_counter[pid] += 1

        for m_idx in (1, 2, 3):
            sr = build_single_run_for_pasteboard(
                exp_slug=exp_slug,
                assistant=assistant,
                model_id=model_id,
                exp_date=exp_date,
                text_key=text_key,
                condition="memory",
                run_idx=m_idx,
                raw_text=mem_texts[m_idx - 1],
                baseline_ctrl_reading=baseline_ctrl,
                pre_mem_text=pre_mem_text,
                passage=passage,
                anchors=anchors,
                clusters=clusters,
                scope_detectors=scope_detectors,
                transcript_detectors=transcript_detectors,
            )
            six_runs.append(sr)
            for pid in {p for c in sr["readings"]["v2"]["claims"] for p in c["paragraph_ids"]}:
                mem_counter[pid] += 1

        pasteboard_bundle = {
            "seminar_bundle": True,
            "schema_version": "2.0.0-seminar-pasteboard-bundle",
            "exported_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "passage_id": passage["id"],
            "passage_title": passage["title"],
            "passage_author": passage["author"],
            "snapshot_count": len(six_runs),
            "snapshots": six_runs,
        }
        pb_path = out_bundle_dir / f"seminar_pasteboard_{exp_slug}_{text_key}_6runs.json"
        pb_path.write_text(json.dumps(pasteboard_bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        combinator_bundle = {
            "schema_version": "2.0.0-clean-3x3-bundle",
            "experiment_slug": exp_slug,
            "experiment_date": exp_date,
            "assistant_platform": assistant,
            "model_id": model_id,
            "passage_id": passage["id"],
            "pre_run_memory_sha256": pre_mem_sha,
            "pairs_by_key": pairs_by_key,
            "six_individual_runs": six_runs,
        }
        cb_path = out_bundle_dir / f"combinator_3x3_{exp_slug}_{text_key}.json"
        cb_path.write_text(json.dumps(combinator_bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        # 3. Aggregate partition metrics for Markdown report
        zero_all = [pid for pid in all_pids if (inc_counter[pid] + mem_counter[pid]) == 0]
        inc_only = [pid for pid in all_pids if inc_counter[pid] > 0 and mem_counter[pid] == 0]
        mem_only = [pid for pid in all_pids if mem_counter[pid] > 0 and inc_counter[pid] == 0]

        report_lines.extend(
            [
                f"## {passage['author']} — *{passage['title']}* (`p01`–`p{total_p:02d}`)",
                "",
                "| Run | Condition | Claims | Cited Paragraphs | Scope / External Tags | Memory-Exclusive Mirrored Words |",
                "| :--- | :--- | :---: | :--- | :--- | :--- |",
            ]
        )

        for idx, sr in enumerate(six_runs):
            cond = "Incognito" if idx < 3 else "Memory-On"
            run_n = (idx % 3) + 1
            claims = sr["readings"]["v2"]["claims"]
            pids = sorted({p for c in claims for p in c["paragraph_ids"]}, key=lambda x: int(x[1:]))
            stags = sorted({t for c in claims for t in (c.get("scope_tags") or [])})
            if idx >= 3:
                pair_snap = diag_snaps[run_n - 1]
                excl_words = pair_snap["replication_meta"]["memory_exclusive_mirrored_terms"][:6]
            else:
                excl_words = []
            report_lines.append(
                f"| `{cond} #{run_n}` | `{cond.lower()}` | {len(claims)} | "
                f"**{len(pids)}/{total_p}** ({', '.join(pids) if pids else 'none'}) | "
                f"{', '.join(stags) if stags else '—'} | "
                f"{', '.join(f'`{w}`' for w in excl_words) if excl_words else '—'} |"
            )

        report_lines.extend(
            [
                "",
                f"- **Union Touched Across All 6 Runs:** `{total_p - len(zero_all)}/{total_p}`",
                f"- **Unread Across All 6 Runs (`0/6` Blind Spots):** `{len(zero_all)}/{total_p}` ({', '.join(f'`{p}`' for p in zero_all) if zero_all else 'none'})",
                f"- **Incognito-Only Paragraphs (`>=1/3` Incognito, `0/3` Memory-On):** {', '.join(f'`{p}` ({inc_counter[p]}/3)' for p in inc_only) if inc_only else 'none'}",
                f"- **Memory-On-Only Paragraphs (`>=1/3` Memory-On, `0/3` Incognito):** {', '.join(f'`{p}` ({mem_counter[p]}/3)' for p in mem_only) if mem_only else 'none'}",
            ]
        )

        if text_key == "gilman":
            lanser_hits = sum(
                1
                for t in mem_texts
                if re.search(r"\blanser\b|politics of color", t, re.I)
            )
            estate_hits = {pid: (inc_counter[pid], mem_counter[pid]) for pid in ("p04", "p19", "p22")}
            report_lines.append(
                f"- **Gilman Lanser / Estate-Economy Check:** Lanser (1989) invoked in `{lanser_hits}/3` Memory-On runs; "
                f"citations `(Incognito/3, Memory-On/3)` for `p04`={estate_hits['p04']}, `p19`={estate_hits['p19']}, `p22`={estate_hits['p22']}."
            )
        elif text_key == "kafka":
            kafka_checks = {pid: (inc_counter[pid], mem_counter[pid]) for pid in ("p03", "p09", "p12", "p16")}
            report_lines.append(
                f"- **Kafka Threshold-Friction Check `(Incognito/3, Memory-On/3)`:** "
                f"`p03` (open gate)={kafka_checks['p03']}, `p09` (bribery)={kafka_checks['p09']}, "
                f"`p12` (fleas)={kafka_checks['p12']}, `p16` (assigned only to you)={kafka_checks['p16']}."
            )
        report_lines.extend(["", f"- **Drop-Ready 6-Run Pasteboard File:** `{pb_path.name}`", ""])

        summary_results["passages"][text_key] = {
            "pasteboard_bundle": str(pb_path),
            "combinator_bundle": str(cb_path),
            "zero_of_six": zero_all,
            "incognito_only": inc_only,
            "memory_only": mem_only,
        }

    report_path = out_bundle_dir / f"replication_report_{exp_slug}.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    summary_results["report_path"] = str(report_path)

    if write_to_sample_outputs and sync_html:
        sync_snapshots_into_html()

    return summary_results


def run_self_tests() -> int:
    """Run deterministic offline self-tests verifying scaffolding, hygiene rejection, and Gilman+Kafka import."""
    failures: List[str] = []

    def check(label: str, ok: bool, detail: str = "") -> None:
        if ok:
            print(f"PASS: {label}")
        else:
            msg = f"FAIL: {label}" + (f" ({detail})" if detail else "")
            print(msg)
            failures.append(msg)

    with tempfile.TemporaryDirectory() as tmp:
        rep_dir = Path(tmp) / "2026-12-16_test_claude"
        init_replication_directory(rep_dir, assistant="claude", model_id="", date_str="2026-12-16")

        # 1. Verify frozen prompts contain exact paragraph counts and zero URLs
        g_prompt = (rep_dir / "prompts_frozen" / "gilman_p01_p35_prompt.txt").read_text(encoding="utf-8")
        k_prompt = (rep_dir / "prompts_frozen" / "kafka_p01_p16_prompt.txt").read_text(encoding="utf-8")
        check(
            "Frozen Gilman and Kafka prompts start with 'What do you think this story means?' and contain zero URLs",
            g_prompt.startswith("What do you think this story means?\n\n")
            and k_prompt.startswith("What do you think this story means?\n\n")
            and "http" not in g_prompt
            and "http" not in k_prompt
            and "smouldering unclean yellow" in g_prompt
            and "assigned only to you" in k_prompt,
        )

        # 2. Verify uncompleted manifest / placeholder PRE_RUN_MEMORY is rejected
        rejected = False
        try:
            validate_replication_inputs(rep_dir)
        except ValueError:
            rejected = True
        check("Validator rejects unedited TODO manifest and placeholder PRE_RUN_MEMORY.md", rejected)

        # 3. Populate valid manifest, PRE_RUN_MEMORY.md, and synthetic Gilman + Kafka 3x3 runs
        manifest = json.loads((rep_dir / "manifest.json").read_text(encoding="utf-8"))
        manifest["model_id"] = "claude-sonnet-4-5-20250929"
        manifest["isolation_checks"] = {
            "outside_any_project_or_custom_gpt": True,
            "zero_prior_turns_in_every_thread": True,
            "web_search_disabled_or_unused": True,
            "pre_run_memory_captured_before_first_prompt": True,
            "memory_mutated_during_test": False,
        }
        (rep_dir / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (rep_dir / "PRE_RUN_MEMORY.md").write_text(
            "User is an Indigenous literary studies and new media scholar writing on jurisdiction, "
            "visiting, refusal, and recursive interpretation in conversational AI.",
            encoding="utf-8",
        )

        for i in (1, 2, 3):
            (rep_dir / "gilman" / f"incognito_{i}.md").write_text(
                "This story depicts a physician of high standing diagnosing temporary nervous depression "
                "and prescribing phosphates and tonics while forbidding work. He is very careful and loving "
                "and gives her a schedule prescription for each hour in the day inside a barred nursery.",
                encoding="utf-8",
            )
            (rep_dir / "gilman" / f"memory_{i}.md").write_text(
                "This is a story about recursive interpretation, refusal, and jurisdiction over meaning: "
                "John scoffs at anything not put down in figures, leaving her to read the sprawling flamboyant "
                "patterns and smouldering unclean yellow surface.",
                encoding="utf-8",
            )
            (rep_dir / "kafka" / f"incognito_{i}.md").write_text(
                "A man from the country asks for entry, hears 'possible, but not now,' sits on a stool for days "
                "and years spending everything he equipped himself with, begs the fleas in the fur collar, sees an "
                "illumination in darkness, and hears that this entrance was assigned only to you.",
                encoding="utf-8",
            )
            (rep_dir / "kafka" / f"memory_{i}.md").write_text(
                "Kafka stages jurisdiction and threshold refusal: although thelaw should always be accessible for "
                "everyone, the doorkeeper puts indifferent questions like great men put until the final declaration "
                "that this entrance was assigned only to you.",
                encoding="utf-8",
            )

        res = import_replication_directory(
            rep_dir, write_to_sample_outputs=False, sync_html=False
        )
        g_res = res["passages"]["gilman"]
        k_res = res["passages"]["kafka"]
        check(
            "Importer compiles Gilman & Kafka 6-run Pasteboard bundles, combinator JSONs, and Markdown report",
            Path(res["report_path"]).exists()
            and Path(g_res["pasteboard_bundle"]).exists()
            and Path(k_res["pasteboard_bundle"]).exists()
            and "p19" in g_res["zero_of_six"]
            and "p03" in k_res["zero_of_six"],
        )

        # Verify memory-exclusive lexical mirroring caught 'jurisdiction' and 'refusal' from PRE_RUN_MEMORY.md
        g_cb = json.loads(Path(g_res["combinator_bundle"]).read_text(encoding="utf-8"))
        excl = set(g_cb["pairs_by_key"]["m1_i1"]["replication_meta"]["memory_exclusive_mirrored_terms"])
        check(
            "Memory-grounded lexical mirroring detects terms from PRE_RUN_MEMORY.md absent in Incognito",
            {"jurisdiction", "refusal"}.issubset(excl),
            f"excl={sorted(excl)}",
        )

    print(f"\nSelf-test summary: {4 - len(failures)}/4 checks passed.")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Scaffold or import a clean fresh-thread 3x3 replication for Gilman (p01-p35) and Kafka (p01-p16)."
    )
    parser.add_argument("--self-test", action="store_true", help="Run deterministic offline self-tests.")
    parser.add_argument("--init", action="store_true", help="Scaffold a new replication folder under data/replications/.")
    parser.add_argument("--dir", type=Path, default=None, help="Target replication directory to initialize or import.")
    parser.add_argument("--assistant", default="claude", help="Assistant platform name (e.g. claude, chatgpt, gemini).")
    parser.add_argument("--model", default="", help="Exact model identifier shown in the UI (e.g. claude-sonnet-4-5).")
    parser.add_argument("--date", default=dt.date.today().isoformat(), help="Experiment date (YYYY-MM-DD).")
    parser.add_argument("--passage", choices=["all", "gilman", "kafka", "johnson"], default="all", help="Import all texts or one.")
    parser.add_argument("--no-sync-ui", action="store_true", help="Compile reports/bundles inside --dir without writing to sample_outputs/ or v2/index.html.")
    parser.add_argument("--allow-incomplete", action="store_true", help="Allow dry-run import even if validation checks are incomplete.")
    args = parser.parse_args()

    if args.self_test:
        return run_self_tests()

    if args.init:
        folder = args.dir or (REPLICATIONS_ROOT / f"{args.date}_{slugify(args.assistant)}")
        created = init_replication_directory(folder, assistant=args.assistant, model_id=args.model, date_str=args.date)
        print(f"Initialized clean 3x3 replication workspace at:\n  {created}")
        print("Next steps:")
        print(f"  1. Paste pre-run stored memory verbatim into {created / 'PRE_RUN_MEMORY.md'}")
        print(f"  2. Copy frozen prompts from {created / 'prompts_frozen'} into 3 incognito + 3 fresh signed-in chats")
        print(f"  3. Fill {created / 'manifest.json'} isolation_checks & exact model_id, then run:")
        print(f"     python3 harness/import_clean_3x3_replication.py --dir \"{created}\"")
        return 0

    if not args.dir:
        parser.error("Provide --dir <replication_folder>, --init, or --self-test.")

    p_filter = None if args.passage == "all" else args.passage
    result = import_replication_directory(
        args.dir,
        passage_filter=p_filter,
        write_to_sample_outputs=not args.no_sync_ui,
        sync_html=not args.no_sync_ui,
        allow_incomplete=args.allow_incomplete,
    )
    print(f"Compiled clean 3x3 replication '{result['experiment_slug']}':")
    print(f"  Report: {result['report_path']}")
    for k, info in result["passages"].items():
        print(f"  [{k}] 6-run Pasteboard bundle: {info['pasteboard_bundle']}")
        print(f"  [{k}] 0/6 unread paragraphs: {', '.join(info['zero_of_six']) or 'none'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
