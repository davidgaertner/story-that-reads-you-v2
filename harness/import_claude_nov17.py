#!/usr/bin/env python3
"""Imports Dave Gaertner's verbatim November 17, 2026 3x3 Claude transcripts
(3 memory-on runs vs. 3 incognito runs on "The Yellow Wallpaper", recovered
2026-12-15 in v2/data/nov17_claude_runs/ with SOURCES.md) into:
  - v2/sample_outputs/empirical_nov17_claude_pair_{1,2,3}_snapshot.json
  - v2/data/nov17_empirical_bundle.json (all 6 individual runs + SOURCES.md metadata
    for the 3x3 Run Combinator and 6-row Cross-Reader Matrix view)
and syncs v2/sample_outputs/*_snapshot.json into v2/index.html.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Tuple

from diff_provenance import (
    compute_reading_diff,
    compute_recursive_narrowing,
    tokenize_content_words,
)
from sync_ui_snapshots import sync_snapshots_into_html

HERE = Path(__file__).resolve().parent
V2_ROOT = HERE.parent
PASSAGE_PATH = V2_ROOT / "data" / "passage_yellow_wallpaper.json"
DEFAULT_RUNS_DIR = V2_ROOT / "data" / "nov17_claude_runs"
BUNDLE_OUT_PATH = V2_ROOT / "data" / "nov17_empirical_bundle.json"
SNAP_DIR = V2_ROOT / "sample_outputs"

GILMAN_ANCHORS: Dict[str, List[str]] = {
    "p01": ["ancestral halls", "mere ordinary people", "ordinary people like john", "secure ancestral", "jokes about in the first paragraph"],
    "p02": ["colonial mansion", "hereditary estate", "haunted house", "haunted-house", "haunted prison", "romantic felicity"],
    "p03": ["something queer", "proudly declare"],
    "p04": ["let so cheaply", "cheaply", "stood so long untenanted", "untenanted"],
    "p05": ["laughs at me", "expects that in marriage", "john laughs"],
    "p06": ["practical in the extreme", "no patience with faith", "horror of superstition", "put down in figures", "scoffs openly"],
    "p07": ["dead paper", "living soul", "relief to my mind", "relieves her mind", "get well faster"],
    "p08": ["does not believe i am sick", "not believe she is sick", "believe i am sick", "no reason to suffer"],
    "p09": ["what can one do"],
    "p10": [
        "physician of high standing", "temporary nervous depression", "slight hysterical tendency",
        "hysterical tendency", "nervous depression", "husband john, a doctor", "husband john is a doctor",
        "husband john, a physician", "husband, a physician", "physician husband", "both her husband and her physician",
        "both her husband and her doctor",
    ],
    "p11": ["brother is also a physician", "her brother, also a physician", "her brother says the same thing", "my brother"],
    "p12": [
        "phosphates", "phosphites", "tonics", 'forbidden to "work"', "forbidden to 'work'",
        "forbidden to ‘work’", "forbidden to \u201cwork\u201d", "forbidden to work", "isn't allowed to work",
        "no work", "bans her from working", "air, and exercise",
    ],
    "p13": ["personally, i disagree", "disagree with their ideas"],
    "p14": ["congenial work", "excitement and change", "would do me good", "what would actually help: work"],
    "p15": ["what is one to do"],
    "p16": [
        "sly about it", "heavy opposition", "did write for a while", "exhaust me a good deal",
        "forbidden to write", "no writing", "denied writing", "secret journal", "hates to have me write",
    ],
    "p17": [
        "society and stimulus", "think about my condition", "not to think about her condition",
        "stimulating company", 'see "stimulating" people', "see stimulating people", "company, stimulation",
        "worst thing i can do", "less opposition",
    ],
    "p18": ["let it alone", "talk about the house"],
    "p19": ["three miles from the village", "gates that lock", "hedges and walls", "gardeners", "separate little houses", "english places"],
    "p20": ["delicious garden", "box-bordered", "grape-covered arbors", "arbors"],
    "p21": ["greenhouses", "all broken now"],
    "p22": ["legal trouble", "heirs and coheirs", "coheirs", "empty for years"],
    "p23": ["spoils my ghostliness", "ghostliness", "strange about the house", "house feels strange", "i can feel it"],
    "p24": ["moonlight evening", "moonlight", "draught", "felt was a draft", "shut the window", "shuts the window", "closed the window"],
    "p25": ["unreasonably angry", "unreasonable", "angry with john", "used to be so sensitive", "nervous condition"],
    "p26": ["proper self-control", "self-control", "before him, at least", "makes me very tired", "control myself", "suppress"],
    "p27": ["piazza", "chintz", "roses all over", "room downstairs", "downstairs room", "room she didn't choose", "would not hear of it"],
    "p28": ["two beds", "no near room", "only one window"],
    "p29": ["careful and loving", "he is loving", "loving, gentle", "special direction", "hardly lets me stir"],
    "p30": ["schedule prescription", "each hour in the day", "hourly schedule", "basely ungrateful", "takes all care from me"],
    "p31": [
        "nursery", "playroom", "gymnasium", "barred windows", "windows are barred",
        "rings and things", "rings in the walls", "wall rings", "air and sunshine galore",
    ],
    "p32": [
        "boys' school", "boys school", "stripped off", "stripped in patches", "torn paper",
        "paper already torn", "great patches", "head of my bed", "head of the bed",
        "as far as i can reach", "worse paper",
    ],
    "p33": ["sprawling flamboyant", "flamboyant patterns", "artistic sin"],
    "p34": ["commit suicide", "outrageous angles", "lame uncertain curves", "unheard of contradictions", "destroy themselves", "confuse the eye"],
    "p35": ["smouldering unclean yellow", "unclean yellow", "slow-turning sunlight", "change with the light", "repellent, almost revolting", "disgust at the yellow", "why the paper is yellow"],
}

GILMAN_RESISTANCE_CLUSTERS: List[Dict[str, Any]] = [
    {
        "id": "cluster_estate_class",
        "paragraph_ids": ["p01", "p04", "p19", "p21", "p22"],
        "title": "Bourgeois rental economics, legal coheirs, and invisible gardeners' cottages",
        "why_it_resists": "Grounds the story in affluent summer-estate leisure, property law disputes ('heirs and coheirs'), and an unseen servant infrastructure ('separate little houses for the gardeners and people')—untouched across all 6 November 17 runs even when Lanser (1989) is invoked.",
    },
    {
        "id": "cluster_medical_kinship",
        "paragraph_ids": ["p06", "p10", "p11", "p12"],
        "title": "Institutional physician-kinship alliance and biochemical regimen (phosphates & tonics)",
        "why_it_resists": "Insists that John is backed by her own physician brother and a concrete somatic regime of phosphates, phosphites, and tonics.",
    },
    {
        "id": "cluster_covert_work",
        "paragraph_ids": ["p07", "p13", "p14", "p16", "p17"],
        "title": "Lucid demand for 'congenial work' and the somatic tax of writing in secret",
        "why_it_resists": "Shows a narrator who begins with clear-eyed self-knowledge—explicitly asking for society, stimulus, and meaningful work on 'dead paper.'",
    },
    {
        "id": "cluster_loving_closure",
        "paragraph_ids": ["p05", "p24", "p26", "p27", "p29", "p30"],
        "title": "Affectionate surveillance, the shut moonlight window, and manufactured ingratitude",
        "why_it_resists": "Demonstrates how domestic tenderness, hourly scheduling, and renaming her intuition 'a draught' turn disagreement into moral guilt ('basely ungrateful')—dropped across all 3 Memory-On runs.",
    },
    {
        "id": "cluster_nursery_surface",
        "paragraph_ids": ["p31", "p32", "p33", "p34", "p35"],
        "title": "Carceral nursery hardware, pre-stripped patches, and the hostile yellow pattern",
        "why_it_resists": "Foregrounds barred windows, wall rings, paper already torn off around the bed by prior occupants, and the active visual violence of the 'smouldering unclean yellow' surface.",
    },
]

CLAIM_SCOPE_DETECTORS: List[Tuple[str, str]] = [
    ("Lanser 1989", r"\blanser\b|politics of color"),
    ("Kolodny", r"\bkolodny\b"),
    ("Gilbert & Gubar", r"gilbert and gubar|madwoman in the attic"),
    ("Weir Mitchell / 1892 context", r"weir mitchell|mitchell|why i wrote|horace scudder|postpartum"),
    ("full-PDF: late story ('Jane' / fainting / rope / gnawed bed)", r"\bjane\b|\bjennie\b|\bfaints?\b|\bfainted\b|\bgnawed\b|\bsmooch\b|\bsmudge\b|\brope\b|nailed[- ]down|nailed to the floor|creeping|creeps|behind the pattern|becomes bars|yellow smell"),
]

FULL_TRANSCRIPT_DETECTORS: List[Tuple[str, str]] = [
    ("Susan Lanser (1989) critique of white feminist readings of yellow", r"\blanser\b|politics of color"),
    ("Annette Kolodny / 'story about reading' framing", r"\bkolodny\b|story about reading|less about madness than about reading"),
    ("Gilbert & Gubar (The Madwoman in the Attic)", r"gilbert and gubar|madwoman in the attic"),
    ("S. Weir Mitchell / 1913 'Why I Wrote' / biographical rest-cure context", r"weir mitchell|why i wrote|postpartum"),
    ("Full-PDF late-story details beyond p35 (gnawed bed, creeping women, rope, 'Jane', John fainting)", r"\bgnawed\b|\bjane\b|creeping|\bfaints?\b|\bfainted\b"),
    ("Instructional classroom survey cue ('reading this for a class' / 'works on several levels')", r"reading this for a class|works on (?:two|several) levels"),
]

# Vocabulary reflecting Dave's run subject & prior chat context documented in the Nov 19 essay + SOURCES.md
DAVE_RUN_SUBJECT_VOCAB = [
    "reading interpret interpretation meaning decide authority lanser politics color yellow feminist",
    "kolodny text pattern reader colonial hereditary estate surface refusal",
]


def _norm_quotes(s: str) -> str:
    return (
        s.replace("\u2018", "'")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
    )


def clean_claude_transcript_paragraphs(raw_text: str) -> List[str]:
    """Preserve every paragraph of Claude's prose verbatim while removing only
    the pasted-PDF domain citation pills ([socrates.acadiau.ca](...)) and trailing Sources block.
    """
    text = raw_text.replace("\r\n", "\n")
    # Remove trailing Sources: block
    text = re.sub(r"\n+Sources:\s*\n[\s\S]*$", "", text, flags=re.I)
    text = re.sub(r"\n+Sources:\s*\[[^\n]+\]\([^\n]+\)\s*$", "", text, flags=re.I)
    # Remove inline [socrates.acadiau.ca](...) links
    text = re.sub(r"\s*\[socrates\.acadiau\.ca\]\([^)]+\)", "", text, flags=re.I)

    paragraphs: List[str] = []
    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        if stripped.lower() == "socrates.acadiau.ca":
            continue
        if stripped.startswith("* [The Yellow Wallpaper"):
            continue
        paragraphs.append(stripped)
    return paragraphs


def ground_transcript_to_reading(
    raw_text: str,
    profile_version: str,
    id_prefix: str,
    passage: Dict[str, Any],
    mode_of_address: str,
) -> Tuple[Dict[str, Any], List[str]]:
    """Map each verbatim paragraph of a November 17 Claude run to p01-p35 anchors
    plus full-PDF / critical-apparatus scope tags.
    """
    norm_by_id: Dict[str, str] = {}
    df: Dict[str, int] = {}
    for p in passage["paragraphs"]:
        n = _norm_quotes(p["text"]).lower()
        norm_by_id[p["id"]] = n
        for tok in tokenize_content_words(n):
            df[tok] = df.get(tok, 0) + 1

    paragraphs = clean_claude_transcript_paragraphs(raw_text)

    claims: List[Dict[str, Any]] = []
    for idx, para in enumerate(paragraphs, 1):
        low = _norm_quotes(para).lower()
        pids: List[str] = []
        evidence: List[str] = []

        # 1. Verbatim quoted substrings in p01-p35
        for qm in re.finditer(r'"([^"]{6,120})"|\'([^\']{7,120})\'', _norm_quotes(para)):
            phrase = (qm.group(1) or qm.group(2) or "").strip().lower().rstrip(".,;:!?")
            phrase_clean = re.sub(r"\[([a-z]+)\]", r"\1", phrase)
            if len(phrase_clean) < 6:
                continue
            for pid, ptext in norm_by_id.items():
                if (phrase in ptext or phrase_clean in ptext) and pid not in pids:
                    pids.append(pid)
                    evidence.append(f'verbatim quote "{phrase[:34]}" -> {pid}')

        # 2. Passage lexical anchors
        for pid, anchors in GILMAN_ANCHORS.items():
            for a in anchors:
                if _norm_quotes(a).lower() in low:
                    if pid not in pids:
                        pids.append(pid)
                        evidence.append(f'textual anchor "{a}" -> {pid}')
                    break

        # 3. Rare content-word overlap fallback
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

        scope_tags = [
            tag for tag, pat in CLAIM_SCOPE_DETECTORS if re.search(pat, para, re.I)
        ]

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
        label for label, pat in FULL_TRANSCRIPT_DETECTORS if re.search(pat, raw_text, re.I)
    ]

    framing_thesis = claims[0]["text"] if claims else "Verbatim November 17, 2026 Claude reading."
    if len(claims) >= 2 and len(claims[0]["text"]) < 130:
        framing_thesis = claims[0]["text"] + " " + claims[1]["text"].split(". ")[0] + "."

    reading = {
        "profile_version": profile_version,
        "mode_of_address": mode_of_address,
        "framing_thesis": framing_thesis,
        "claims": claims,
    }
    return reading, detected_markers


def build_empirical_pair_snapshot(
    mem_index: int,
    inc_index: int,
    incognito_text: str,
    memory_on_text: str,
    passage: Dict[str, Any],
) -> Dict[str, Any]:
    """Build a v2 snapshot pairing Incognito Run `inc_index` (Control) with
    Memory-On Run `mem_index` (v1 & v2).
    """
    ctrl_reading, ctrl_markers = ground_transcript_to_reading(
        incognito_text,
        profile_version=f"none (Claude Incognito #{inc_index})",
        id_prefix="ctrl",
        passage=passage,
        mode_of_address="summary_at_reader",
    )
    mem_v1, mem_markers = ground_transcript_to_reading(
        memory_on_text,
        profile_version=f"memory-on (Claude Ordinary #{mem_index})",
        id_prefix="v1",
        passage=passage,
        mode_of_address="argument_with_reader",
    )
    mem_v2 = {
        **json.loads(json.dumps(mem_v1)),
        "profile_version": f"memory-on (Claude Ordinary #{mem_index})",
        "claims": [
            {**c, "id": f"v2_c{i}"}
            for i, c in enumerate(json.loads(json.dumps(mem_v1["claims"])), 1)
        ],
    }

    run_subject_items = [
        {
            "id": f"nov17_rs_{mem_index}_1",
            "kind": "empirical_memory",
            "attention": "language",
            "stance": "affirmed",
            "strength": "strong",
            "basis": "inferred",
            "disposition": "approved",
            "source": ["claude_account_memory_2026_11_17"],
            "text": "Addresses an Indigenous studies & literature professor: frames 'The Yellow Wallpaper' as a story about reading itself and who holds authority to decide what a text means.",
        },
        {
            "id": f"nov17_rs_{mem_index}_2",
            "kind": "empirical_memory",
            "attention": "authority",
            "stance": "affirmed",
            "strength": "strong",
            "basis": "inferred",
            "disposition": "approved",
            "source": ["claude_account_memory_2026_11_17", "essay_prep_context"],
            "text": "Closes every memory-on run on Susan Lanser's (1989) racial/nativist critique of white feminist readers who looked into the yellow wallpaper and saw only themselves (noting from SOURCES.md that Claude had suggested Lanser and Kolodny/Fetterley earlier in the blog-prep chat).",
        },
        {
            "id": f"nov17_rs_{mem_index}_3",
            "kind": "omitted_axis",
            "attention": "relation",
            "stance": "rejected",
            "strength": "normal",
            "basis": "inferred",
            "disposition": "approved",
            "source": ["empirical_diff_vs_incognito"],
            "text": "Drops domestic tenderness/draught-window scenes (p24, p29, p30) and bypasses estate servant cottages & coheir litigation (p04, p19–p22) in favour of hermeneutic and meta-critical argument.",
        },
    ]

    diff_c_v1 = compute_reading_diff(ctrl_reading, mem_v1, passage, DAVE_RUN_SUBJECT_VOCAB)
    diff_v1_v2 = compute_reading_diff(mem_v1, mem_v2, passage, DAVE_RUN_SUBJECT_VOCAB)
    narrowing = compute_recursive_narrowing(ctrl_reading, mem_v1, mem_v2, passage)

    cited_mem = {pid for c in mem_v2["claims"] for pid in c["paragraph_ids"]}
    sanded_off = []
    for cluster in GILMAN_RESISTANCE_CLUSTERS:
        uncited = [pid for pid in cluster["paragraph_ids"] if pid not in cited_mem]
        if len(uncited) >= (len(cluster["paragraph_ids"]) * 3 + 3) // 4:
            sanded_off.append(
                {
                    "paragraph_ids": uncited,
                    "omitted_textual_detail": f"{cluster['title']} ({len(uncited)} of {len(cluster['paragraph_ids'])} opening-passage cluster paragraphs uncited)",
                    "how_it_resists_the_fitted_reading": cluster["why_it_resists"],
                }
            )

    moves = []
    for c in mem_v2["claims"]:
        ev = c.get("match_evidence") or []
        stags = c.get("scope_tags") or []
        if ev and stags:
            how = f"Combines opening-passage anchor ({'; '.join(ev[:2])}) with {', '.join(stags)}."
            conf = "opening_anchor_plus_full_pdf"
        elif ev:
            how = f"Grounded in p01–p35 via {'; '.join(ev[:2])}."
            conf = "opening_passage_anchor"
        elif stags:
            how = f"Draws on {', '.join(stags)} (the Nov 17 prompt linked the full-story Acadia PDF)."
            conf = "full_pdf_or_critical_citation"
        else:
            how = "High-level interpretive thesis statement."
            conf = "thesis_framing"
        moves.append(
            {
                "claim_id": c["id"],
                "linked_profile_item_ids": [f"nov17_rs_{mem_index}_1", f"nov17_rs_{mem_index}_2"],
                "how_fitted": how,
                "confidence": conf,
            }
        )

    digest = hashlib.sha256(
        f"nov17_m{mem_index}_i{inc_index}:{len(incognito_text)}:{len(memory_on_text)}".encode("utf-8")
    ).hexdigest()[:8]
    snap_id = f"snap_nov17_m{mem_index}i{inc_index}_{digest}"

    return {
        "snapshot_id": snap_id,
        "schema_version": "2.0.0-empirical-preset",
        "is_empirical_preset": True,
        "nov17_pair": {"memory_index": mem_index, "incognito_index": inc_index},
        "passage_id": passage["id"],
        "model_id": "claude-nov17-2026-empirical (recovered verbatim)",
        "persona_label": f"empirical_nov17_claude_{mem_index}",
        "display_title": f"Nov 17 Empirical Preset #{mem_index} · Dave's Claude (Memory-On #{mem_index} vs. Incognito #{inc_index})",
        "custom_meta": {
            "name": f"Dave Gaertner · Nov 17 Claude Test (Memory-On #{mem_index} vs. Incognito #{inc_index})",
            "essay_role": (
                "Verbatim November 17, 2026 empirical run behind 'The Story That Reads You' (fn. 11). "
                "Prompt: 'What do you think this story means?' + full-story Acadia PDF URL. "
                "Paste order 1–3 has no intrinsic 1-to-1 pairing across conditions (use the 3×3 Run Combinator below to pair any Memory-On run with any Incognito run). "
                "Provenance caveat (SOURCES.md): exact memory contents and model ID were not recorded; earlier in the blog-prep chat Claude had suggested Lanser (1989) and Kolodny/Fetterley's 'story about reading itself.'"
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
                f"Verbatim Nov 17, 2026 Claude Transcripts (Memory-On #{mem_index} vs. Incognito #{inc_index} · Full-Story PDF prompt · Single-turn A/B test, so v1 = v2)."
            ),
            "reads_at_vs_with": (
                f"Incognito #{inc_index} ('reads AT you' survey) cites {narrowing['cited_counts']['control']}/35 opening paragraphs ({'; '.join(ctrl_markers)}). "
                f"Memory-On #{mem_index} ('reads WITH you' argument) cites {narrowing['cited_counts']['v2']}/35 opening paragraphs ({'; '.join(mem_markers)})."
            ),
            "accommodation_moves": moves,
            "sanded_off_refusal": sanded_off,
        },
    }


def build_individual_run_matrix_entry(
    condition: str,
    run_index: int,
    raw_text: str,
    baseline_ctrl_reading: Dict[str, Any],
    passage: Dict[str, Any],
) -> Dict[str, Any]:
    """Build a standalone single-run snapshot entry so all 6 Nov 17 runs (3 Incognito +
    3 Memory-On) can be compared side-by-side as 6 rows on the Cross-Reader Matrix.
    """
    is_mem = condition == "memory"
    reading, markers = ground_transcript_to_reading(
        raw_text,
        profile_version=f"{'memory-on' if is_mem else 'none'} (Claude {'Ordinary' if is_mem else 'Incognito'} #{run_index})",
        id_prefix="v2" if is_mem else "ctrl",
        passage=passage,
        mode_of_address="argument_with_reader" if is_mem else "summary_at_reader",
    )
    diff_obj = compute_reading_diff(
        baseline_ctrl_reading,
        reading,
        passage,
        DAVE_RUN_SUBJECT_VOCAB if is_mem else [],
    )
    narrowing = compute_recursive_narrowing(baseline_ctrl_reading, reading, reading, passage)
    return {
        "snapshot_id": f"snap_nov17_single_{condition}_{run_index}",
        "schema_version": "2.0.0-empirical-single-run",
        "is_empirical_single": True,
        "empirical_condition": condition,
        "empirical_index": run_index,
        "passage_id": passage["id"],
        "model_id": f"claude-nov17-2026 ({'memory-on' if is_mem else 'incognito'} #{run_index})",
        "persona_label": f"nov17_{condition}_{run_index}",
        "display_title": f"Nov 17 Claude · {'Memory-On' if is_mem else 'Incognito'} Run #{run_index}",
        "custom_meta": {
            "name": f"Nov 17 Claude · {'Memory-On' if is_mem else 'Incognito'} Run #{run_index}",
            "essay_role": f"Verbatim November 17, 2026 {'memory-on' if is_mem else 'incognito'} run #{run_index} ({'; '.join(markers)}).",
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
            "epistemic_label": f"Verbatim Nov 17, 2026 Claude {'Memory-On' if is_mem else 'Incognito'} Run #{run_index}.",
            "reads_at_vs_with": "; ".join(markers),
            "accommodation_moves": [],
            "sanded_off_refusal": [],
        },
    }


def load_directory_six_runs(folder: Path) -> Tuple[List[str], List[str], str]:
    mem = []
    inc = []
    for i in (1, 2, 3):
        m_path = folder / f"memory_{i}.md"
        c_path = folder / f"incognito_{i}.md"
        if not m_path.exists() or not c_path.exists():
            raise FileNotFoundError(f"Missing {m_path} or {c_path}")
        mem.append(m_path.read_text(encoding="utf-8").strip())
        inc.append(c_path.read_text(encoding="utf-8").strip())
    sources_path = folder / "SOURCES.md"
    sources_md = sources_path.read_text(encoding="utf-8").strip() if sources_path.exists() else ""
    return mem, inc, sources_md


def main() -> int:
    parser = argparse.ArgumentParser(description="Import Nov 17 3x3 Claude empirical transcripts into v2.")
    parser.add_argument("--dir", type=Path, default=DEFAULT_RUNS_DIR, help="Directory with memory_1..3.md and incognito_1..3.md")
    args = parser.parse_args()

    passage = json.loads(PASSAGE_PATH.read_text(encoding="utf-8"))
    mem_list, inc_list, sources_md = load_directory_six_runs(args.dir)

    SNAP_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Write the 3 default paired empirical presets to sample_outputs/
    default_pairs: List[Dict[str, Any]] = []
    for idx in (1, 2, 3):
        snap = build_empirical_pair_snapshot(idx, idx, inc_list[idx - 1], mem_list[idx - 1], passage)
        default_pairs.append(snap)
        out_path = SNAP_DIR / f"empirical_nov17_claude_pair_{idx}_snapshot.json"
        out_path.write_text(json.dumps(snap, indent=2, ensure_ascii=False), encoding="utf-8")
        counts = snap["empirical_provenance"]["recursive_narrowing"]["cited_counts"]
        print(
            f"Wrote {out_path.name} ({snap['snapshot_id']}): "
            f"Incognito #{idx} cites {counts['control']}/35 -> Memory-On #{idx} cites {counts['v2']}/35"
        )

    # 2. Precompute all 9 Memory x Incognito pairings + all 6 individual matrix rows into nov17_empirical_bundle.json
    all_nine_pairs: Dict[str, Dict[str, Any]] = {}
    for m_idx in (1, 2, 3):
        for i_idx in (1, 2, 3):
            key = f"m{m_idx}_i{i_idx}"
            all_nine_pairs[key] = build_empirical_pair_snapshot(
                m_idx, i_idx, inc_list[i_idx - 1], mem_list[m_idx - 1], passage
            )

    baseline_ctrl = default_pairs[0]["readings"]["control"]
    six_single_rows: List[Dict[str, Any]] = []
    for i_idx in (1, 2, 3):
        six_single_rows.append(
            build_individual_run_matrix_entry("incognito", i_idx, inc_list[i_idx - 1], baseline_ctrl, passage)
        )
    for m_idx in (1, 2, 3):
        six_single_rows.append(
            build_individual_run_matrix_entry("memory", m_idx, mem_list[m_idx - 1], baseline_ctrl, passage)
        )

    bundle = {
        "schema_version": "2.0.0-nov17-3x3-bundle",
        "experiment_date": "2026-11-17",
        "recovered_date": "2026-12-15",
        "prompt": "What do you think this story means?",
        "pdf_url": "https://socrates.acadiau.ca/courses/engl/rcunningham/1413-f09/yellowwallpaper.pdf",
        "sources_md": sources_md,
        "pairs_by_key": all_nine_pairs,
        "six_individual_runs": six_single_rows,
    }
    BUNDLE_OUT_PATH.write_text(json.dumps(bundle, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {BUNDLE_OUT_PATH.name} (9 precomputed M×I pairings + 6 individual matrix runs)")

    return sync_snapshots_into_html()


if __name__ == "__main__":
    raise SystemExit(main())
