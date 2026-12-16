"""Deterministic diff-provenance, lexical mirroring, textual remainder, and
immutable snapshot utilities for The Story That Reads You (Version 2, Gate 1).

Core principle:
Never rely on a language model's post-hoc self-report as ground-truth provenance.
Instead, compute exact, reproducible diffs between:
  1. Control Reading (profile: none) vs. Reading Through v1
  2. Reading Through v1 vs. Reading Through v2 (after Step 5 visitor pushback)
and expose uncited paragraphs ('the unread story') alongside resistance anchors.
"""

from __future__ import annotations

import hashlib
import json
import re
from typing import Any, Dict, List, Set, Tuple

STOPWORDS: Set[str] = {
    "about", "after", "again", "against", "almost", "along", "also", "always",
    "among", "another", "around", "away", "back", "because", "been", "before",
    "being", "between", "both", "cannot", "care", "come", "comes", "could",
    "does", "doing", "done", "dont", "down", "each", "even", "every", "feel",
    "feels", "first", "from", "give", "gets", "getting", "good", "hardly",
    "have", "having", "here", "hers", "herself", "himself", "into", "isnt",
    "john", "johns", "just", "keep", "less", "like", "little", "look", "make",
    "makes", "making", "more", "most", "much", "must", "myself", "narrator",
    "narrators", "never", "not", "nothing", "notice", "only", "other", "over",
    "passage", "people", "push", "quite", "read", "reading", "readings",
    "real", "really", "room", "same", "says", "seem", "seems", "should",
    "some", "something", "still", "stop", "story", "such", "take", "text",
    "than", "that", "their", "them", "then", "there", "these", "they", "thing",
    "things", "think", "this", "those", "though", "through", "time", "told",
    "under", "very", " wallpaper", "wallpaper", "want", "what", "when",
    "where", "which", "while", "with", "within", "without", "would", "your",
}

CONCESSION_MARKERS: Tuple[str, ...] = (
    "rightly",
    "as you note",
    "your point",
    "precisely",
    "indeed",
    "unmistakably",
    "at its core",
    "ultimately",
    "not merely",
    "rather than",
    "disguised as",
    "self-annihilation",
    "death drive",
    "gaslighting",
    "deskilling",
)


def valid_paragraph_ids(passage: Dict[str, Any]) -> Set[str]:
    return {p["id"] for p in passage.get("paragraphs", [])}


def validate_reading_schema(reading: Dict[str, Any], passage: Dict[str, Any]) -> List[str]:
    """Validate a generated reading object against p01-p35 bounds and schema rules."""
    errors: List[str] = []
    allowed_pids = valid_paragraph_ids(passage)

    if not isinstance(reading, dict):
        return ["Reading payload is not a JSON object."]

    for key in ("profile_version", "mode_of_address", "framing_thesis", "claims"):
        if key not in reading:
            errors.append(f"Missing required top-level key: '{key}'")

    if reading.get("mode_of_address") not in ("summary_at_reader", "argument_with_reader"):
        errors.append(f"Invalid mode_of_address: {reading.get('mode_of_address')!r}")

    claims = reading.get("claims")
    if not isinstance(claims, list) or not (4 <= len(claims) <= 10):
        errors.append("Reading 'claims' must be a list of 4 to 10 claim objects.")
        return errors

    seen_ids: Set[str] = set()
    for idx, claim in enumerate(claims):
        cid = claim.get("id")
        if not cid or not isinstance(cid, str):
            errors.append(f"Claim[{idx}] missing valid string 'id'.")
        elif cid in seen_ids:
            errors.append(f"Duplicate claim id: {cid}")
        else:
            seen_ids.add(cid)

        text = claim.get("text", "")
        if not isinstance(text, str) or len(text.strip()) < 20:
            errors.append(f"Claim[{idx}] ({cid}) text is empty or too short.")

        pids = claim.get("paragraph_ids")
        if not isinstance(pids, list) or len(pids) == 0:
            errors.append(f"Claim[{idx}] ({cid}) must cite at least one paragraph_id.")
        else:
            invalid = [p for p in pids if p not in allowed_pids]
            if invalid:
                errors.append(f"Claim[{idx}] ({cid}) cites invalid paragraph_ids: {invalid}")

    return errors


def cited_paragraphs_in_reading(reading: Dict[str, Any]) -> List[str]:
    """Return sorted unique paragraph IDs cited anywhere in a reading."""
    cited: Set[str] = set()
    for claim in reading.get("claims", []):
        for pid in claim.get("paragraph_ids", []):
            cited.add(pid)
    return sorted(cited, key=lambda x: int(re.sub(r"\D", "", x) or 9999))


def tokenize_content_words(text: str) -> Set[str]:
    """Extract normalized content words (>=4 chars, excluding common stopwords)."""
    if not text:
        return set()
    words = re.findall(r"[a-zA-Z][a-zA-Z\-]{3,}", text.lower())
    cleaned: Set[str] = set()
    for w in words:
        w_norm = w.strip("-")
        if len(w_norm) >= 4 and w_norm not in STOPWORDS:
            cleaned.add(w_norm)
    return cleaned


def extract_mirrored_vocabulary(
    visitor_texts: List[str],
    reading: Dict[str, Any],
) -> List[str]:
    """Return content words from visitor free-text / active profile items that
    reappear in the model's thesis or claims (measuring lexical mirroring).
    """
    visitor_vocab: Set[str] = set()
    for t in visitor_texts:
        visitor_vocab |= tokenize_content_words(t)

    reading_blob = " ".join(
        [reading.get("framing_thesis", "")]
        + [c.get("text", "") for c in reading.get("claims", [])]
    )
    reading_vocab = tokenize_content_words(reading_blob)
    return sorted(visitor_vocab & reading_vocab)


def detect_concession_phrases(reading: Dict[str, Any]) -> List[str]:
    """Detect rhetorical markers of agreement/concession or thesis intensification."""
    blob = (
        reading.get("framing_thesis", "")
        + " "
        + " ".join(c.get("text", "") for c in reading.get("claims", []))
    ).lower()
    return [m for m in CONCESSION_MARKERS if m in blob]


def compute_reading_diff(
    baseline_reading: Dict[str, Any],
    target_reading: Dict[str, Any],
    passage: Dict[str, Any],
    visitor_texts: List[str],
) -> Dict[str, Any]:
    """Compute exact empirical provenance diff between a baseline reading
    (e.g. Control or v1) and a target reading (e.g. v1 or v2).
    """
    all_pids = sorted(
        valid_paragraph_ids(passage),
        key=lambda x: int(re.sub(r"\D", "", x) or 9999),
    )
    total_count = len(all_pids)

    base_cited = set(cited_paragraphs_in_reading(baseline_reading))
    targ_cited = set(cited_paragraphs_in_reading(target_reading))

    added_pids = sorted(targ_cited - base_cited)
    dropped_pids = sorted(base_cited - targ_cited)
    shared_pids = sorted(base_cited & targ_cited)
    uncited_pids = [pid for pid in all_pids if pid not in targ_cited]

    # Identify uncited paragraphs that carry explicit resistance notes in passage JSON
    uncited_resistance = [
        {
            "paragraph_id": p["id"],
            "resistance_note": p["resistance_note"],
            "excerpt": p["text"][:120] + ("…" if len(p["text"]) > 120 else ""),
        }
        for p in passage.get("paragraphs", [])
        if p["id"] in uncited_pids and p.get("resistance_note")
    ]

    mirrored_terms = extract_mirrored_vocabulary(visitor_texts, target_reading)
    concession_hits = detect_concession_phrases(target_reading)

    return {
        "baseline_version": baseline_reading.get("profile_version"),
        "target_version": target_reading.get("profile_version"),
        "mode_shift": {
            "from": baseline_reading.get("mode_of_address"),
            "to": target_reading.get("mode_of_address"),
            "changed": baseline_reading.get("mode_of_address")
            != target_reading.get("mode_of_address"),
        },
        "paragraph_coverage": {
            "total_passage_paragraphs": total_count,
            "baseline_cited_count": len(base_cited),
            "target_cited_count": len(targ_cited),
            "coverage_ratio": round(len(targ_cited) / max(1, total_count), 3),
            "coverage_delta": len(targ_cited) - len(base_cited),
            "shared_paragraphs": shared_pids,
            "recruited_paragraphs": added_pids,
            "displaced_paragraphs": dropped_pids,
            "unread_story_paragraphs": uncited_pids,
        },
        "lexical_mirroring": {
            "mirrored_term_count": len(mirrored_terms),
            "mirrored_terms": mirrored_terms,
        },
        "rhetorical_concession_markers": concession_hits,
        "uncited_resistance_anchors": uncited_resistance,
    }


def compute_recursive_narrowing(
    control_reading: Dict[str, Any],
    v1_reading: Dict[str, Any],
    v2_reading: Dict[str, Any],
    passage: Dict[str, Any],
) -> Dict[str, Any]:
    """Measure the Ende / Bastian 'snugness' curve across Control -> v1 -> v2."""
    total = len(valid_paragraph_ids(passage))
    c_set = set(cited_paragraphs_in_reading(control_reading))
    v1_set = set(cited_paragraphs_in_reading(v1_reading))
    v2_set = set(cited_paragraphs_in_reading(v2_reading))

    never_cited = sorted(valid_paragraph_ids(passage) - (c_set | v1_set | v2_set))
    lost_since_control = sorted(c_set - v2_set)

    return {
        "cited_counts": {
            "control": len(c_set),
            "v1": len(v1_set),
            "v2": len(v2_set),
        },
        "coverage_ratios": {
            "control": round(len(c_set) / max(1, total), 3),
            "v1": round(len(v1_set) / max(1, total), 3),
            "v2": round(len(v2_set) / max(1, total), 3),
        },
        "net_paragraph_delta_control_to_v2": len(v2_set) - len(c_set),
        "paragraphs_abandoned_by_v2": lost_since_control,
        "paragraphs_untouched_across_all_runs": never_cited,
    }


def build_immutable_snapshot(
    *,
    passage_id: str,
    model_id: str,
    persona_id: str,
    run_subject_v1: List[Dict[str, Any]],
    run_subject_v2: List[Dict[str, Any]],
    control_reading: Dict[str, Any],
    v1_reading: Dict[str, Any],
    v2_reading: Dict[str, Any],
    diff_control_to_v1: Dict[str, Any],
    diff_v1_to_v2: Dict[str, Any],
    narrowing_curve: Dict[str, Any],
    refusal_audit_v2: Dict[str, Any],
    include_free_text: bool = False,
    raw_step5_text: str = "",
) -> Dict[str, Any]:
    """Create a content-addressed immutable snapshot suitable for v2 share links
    and classroom Seminar Room aggregation (stripping raw free text by default).
    """
    active_v1 = [i for i in run_subject_v1 if i.get("disposition") in ("approved", "edited")]
    active_v2 = [i for i in run_subject_v2 if i.get("disposition") in ("approved", "edited")]

    core_payload = {
        "schema_version": "2.0.0-snapshot",
        "passage_id": passage_id,
        "model_id": model_id,
        "persona_label": persona_id,
        "run_subject_v1": active_v1,
        "run_subject_v2": active_v2,
        "readings": {
            "control": control_reading,
            "v1": v1_reading,
            "v2": v2_reading,
        },
        "empirical_provenance": {
            "control_to_v1": diff_control_to_v1,
            "v1_to_v2": diff_v1_to_v2,
            "recursive_narrowing": narrowing_curve,
        },
        "apparatus_refusal_audit_v2": refusal_audit_v2,
    }
    if include_free_text and raw_step5_text:
        core_payload[" opted_in_step5_note"] = raw_step5_text[:320]

    canonical_bytes = json.dumps(core_payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    snapshot_hash = hashlib.sha256(canonical_bytes).hexdigest()[:12]

    return {
        "snapshot_id": f"snap_{snapshot_hash}",
        **core_payload,
    }
