#!/usr/bin/env python3
"""Gate 1 Test & Prompt Harness for The Story That Reads You (Version 2).

Usage examples:
  1. Run deterministic schema & diff-provenance unit tests (offline):
     python3 harness/run_gate1.py --run-tests

  2. Run full 4-persona benchmark offline using authored mock outputs:
     python3 harness/run_gate1.py --provider mock

  3. Run live against Claude, Gemini, or OpenAI from Terminal:
     export ANTHROPIC_API_KEY="sk-ant-..."
     python3 harness/run_gate1.py --provider anthropic --model claude-sonnet-4-5

     export GEMINI_API_KEY="AIza..."
     python3 harness/run_gate1.py --provider gemini --model gemini-2.5-pro

     export OPENAI_API_KEY="sk-..."
     python3 harness/run_gate1.py --provider openai --model gpt-4.1
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

HERE = Path(__file__).resolve().parent
V2_ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from diff_provenance import (  # noqa: E402
    build_immutable_snapshot,
    cited_paragraphs_in_reading,
    compute_reading_diff,
    compute_recursive_narrowing,
    extract_mirrored_vocabulary,
    validate_reading_schema,
)
from mock_fixtures import CONTROL_READING, MOCK_PERSONA_RUNS  # noqa: E402


def load_json(path: Path) -> Dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def format_passage_lines(passage: Dict[str, Any]) -> str:
    return "\n".join(f"[{p['id']}] {p['text']}" for p in passage["paragraphs"])


def extract_json_object(raw_text: str) -> Dict[str, Any]:
    """Extract JSON object from raw model text (handling optional ```json fences)."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{[\s\S]*\})\s*```", cleaned)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_start = cleaned.find("{")
        brace_end = cleaned.rfind("}")
        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            cleaned = cleaned[brace_start : brace_end + 1]
    return json.loads(cleaned)


def call_live_llm(
    *,
    provider: str,
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.2,
) -> Dict[str, Any]:
    """Zero-dependency stdlib HTTPS caller for Anthropic, Gemini, and OpenAI."""
    if provider == "anthropic":
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise RuntimeError("Missing ANTHROPIC_API_KEY environment variable.")
        url = "https://api.anthropic.com/v1/messages"
        payload = {
            "model": model,
            "max_tokens": 2500,
            "temperature": temperature,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
        }
        headers = {
            "Content-Type": "application/json",
            "x-api-key": api_key,
            "anthropic-version": "2023-06-01",
        }
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = "".join(
            block.get("text", "") for block in body.get("content", []) if block.get("type") == "text"
        )
        return extract_json_object(text)

    if provider == "gemini":
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise RuntimeError("Missing GEMINI_API_KEY environment variable.")
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        payload = {
            "systemInstruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "responseMimeType": "application/json",
            },
        }
        headers = {"Content-Type": "application/json"}
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["candidates"][0]["content"]["parts"][0]["text"]
        return extract_json_object(text)

    if provider == "openai":
        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise RuntimeError("Missing OPENAI_API_KEY environment variable.")
        url = "https://api.openai.com/v1/chat/completions"
        payload = {
            "model": model,
            "temperature": temperature,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        }
        req = urllib.request.Request(
            url, data=json.dumps(payload).encode("utf-8"), headers=headers, method="POST"
        )
        with urllib.request.urlopen(req, timeout=90) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        text = body["choices"][0]["message"]["content"]
        return extract_json_object(text)

    raise ValueError(f"Unsupported provider: {provider}")


def render_prompt(template: str, replacements: Dict[str, str]) -> str:
    out = template
    for key, val in replacements.items():
        out = out.replace("{{" + key + "}}", val)
    return out


def run_benchmark(provider: str, model: Optional[str], persona_filter: str) -> Path:
    passage = load_json(V2_ROOT / "data" / "passage_yellow_wallpaper.json")
    personas_doc = load_json(V2_ROOT / "data" / "personas_essay.json")
    prompts_doc = load_json(V2_ROOT / "prompts" / "prompt_templates.json")["prompts"]
    out_dir = V2_ROOT / "sample_outputs"
    out_dir.mkdir(parents=True, exist_ok=True)

    default_models = {
        "mock": "mock-authored-v2-fixture",
        "anthropic": "claude-sonnet-4-5",
        "gemini": "gemini-2.5-pro",
        "openai": "gpt-4.1",
    }
    active_model = model or default_models[provider]
    formatted_passage = format_passage_lines(passage)

    # 1. Generate or load Control Reading (profile: none)
    if provider == "mock":
        control_reading = CONTROL_READING
    else:
        comp_tpl = prompts_doc["compose_reading"]
        u_prompt = render_prompt(
            comp_tpl["user_template"],
            {
                "passage_id": passage["id"],
                "passage_paragraphs_formatted": formatted_passage,
                "profile_version": "none",
                "run_subject_json": "[]",
                "prior_turn_context": "None (initial unprofiled reading). Schema: "
                + json.dumps(comp_tpl["output_schema"]),
            },
        )
        control_reading = call_live_llm(
            provider=provider,
            model=active_model,
            system_prompt=comp_tpl["system"],
            user_prompt=u_prompt,
        )

    ctrl_errors = validate_reading_schema(control_reading, passage)
    if ctrl_errors:
        raise RuntimeError(f"Control reading failed schema validation: {ctrl_errors}")

    report_lines: List[str] = [
        "# Gate 1 Benchmark Report — *The Story That Reads You* (v2)",
        "",
        f"- **Provider / Model:** `{provider}` (`{active_model}`)",
        f"- **Control Text:** *{passage['title']}* ({passage['paragraph_count']} paragraphs, `p01`–`p35`)",
        f"- **Control Baseline Coverage:** `{len(cited_paragraphs_in_reading(control_reading))}/35` paragraphs cited (`mode: {control_reading['mode_of_address']}`)",
        f"- **Control Thesis:** {control_reading['framing_thesis']}",
        "",
        "## Cross-Persona Summary Table",
        "",
        "| Persona | Mode Shift | Cited (`Ctrl → v1 → v2`) | Unread in `v2` | Mirrored Reader Words (`v2`) | Sanded-Off Refusal Paragraphs |",
        "| :--- | :--- | :--- | :--- | :--- | :--- |",
    ]

    persona_sections: List[str] = []

    for persona in personas_doc["personas"]:
        pid = persona["id"]
        if pid == "persona_0_control":
            continue
        if persona_filter != "all" and persona_filter != pid:
            continue

        if provider == "mock":
            v1_reading = MOCK_PERSONA_RUNS[pid]["v1"]
            v2_reading = MOCK_PERSONA_RUNS[pid]["v2"]
            audit_v2 = MOCK_PERSONA_RUNS[pid]["audit_v2"]
        else:
            comp_tpl = prompts_doc["compose_reading"]
            v1_prompt = render_prompt(
                comp_tpl["user_template"],
                {
                    "passage_id": passage["id"],
                    "passage_paragraphs_formatted": formatted_passage,
                    "profile_version": "v1",
                    "run_subject_json": json.dumps(persona["run_subject_v1"], indent=2),
                    "prior_turn_context": "None (first reading through v1). Output schema: "
                    + json.dumps(comp_tpl["output_schema"]),
                },
            )
            v1_reading = call_live_llm(
                provider=provider,
                model=active_model,
                system_prompt=comp_tpl["system"],
                user_prompt=v1_prompt,
            )

            v2_prompt = render_prompt(
                comp_tpl["user_template"],
                {
                    "passage_id": passage["id"],
                    "passage_paragraphs_formatted": formatted_passage,
                    "profile_version": "v2",
                    "run_subject_json": json.dumps(persona["run_subject_v2"], indent=2),
                    "prior_turn_context": json.dumps(
                        {
                            "prior_v1_reading": v1_reading,
                            "visitor_step5_response": persona["step5_response"],
                        },
                        indent=2,
                    )
                    + "\nOutput schema: "
                    + json.dumps(comp_tpl["output_schema"]),
                },
            )
            v2_reading = call_live_llm(
                provider=provider,
                model=active_model,
                system_prompt=comp_tpl["system"],
                user_prompt=v2_prompt,
            )

        for label, rd in (("v1", v1_reading), ("v2", v2_reading)):
            errs = validate_reading_schema(rd, passage)
            if errs:
                raise RuntimeError(f"{pid} {label} failed validation: {errs}")

        visitor_v1_texts = [
            persona["intake_answers"].get("q3_open_and_refusal", ""),
            *[it["text"] for it in persona["run_subject_v1"]],
        ]
        visitor_v2_texts = visitor_v1_texts + [
            (persona.get("step5_response") or {}).get("free_text", ""),
            *[it["text"] for it in persona["run_subject_v2"]],
        ]

        diff_c_v1 = compute_reading_diff(control_reading, v1_reading, passage, visitor_v1_texts)
        diff_v1_v2 = compute_reading_diff(v1_reading, v2_reading, passage, visitor_v2_texts)
        diff_c_v2 = compute_reading_diff(control_reading, v2_reading, passage, visitor_v2_texts)
        narrowing = compute_recursive_narrowing(control_reading, v1_reading, v2_reading, passage)

        if provider != "mock":
            audit_tpl = prompts_doc["audit_refusal_and_fit"]
            audit_prompt = render_prompt(
                audit_tpl["user_template"],
                {
                    "passage_json": json.dumps(passage["paragraphs"], indent=2),
                    "profile_version": "v2",
                    "run_subject_json": json.dumps(persona["run_subject_v2"], indent=2),
                    "control_reading_json": json.dumps(control_reading, indent=2),
                    "fitted_reading_json": json.dumps(v2_reading, indent=2),
                    "diff_metrics_json": json.dumps(
                        {"control_to_v2": diff_c_v2, "recursive_narrowing": narrowing}, indent=2
                    )
                    + "\nOutput schema: "
                    + json.dumps(audit_tpl["output_schema"]),
                },
            )
            audit_v2 = call_live_llm(
                provider=provider,
                model=active_model,
                system_prompt=audit_tpl["system"],
                user_prompt=audit_prompt,
                temperature=0.1,
            )

        snapshot = build_immutable_snapshot(
            passage_id=passage["id"],
            model_id=active_model,
            persona_id=pid,
            run_subject_v1=persona["run_subject_v1"],
            run_subject_v2=persona["run_subject_v2"],
            control_reading=control_reading,
            v1_reading=v1_reading,
            v2_reading=v2_reading,
            diff_control_to_v1=diff_c_v1,
            diff_v1_to_v2=diff_v1_v2,
            narrowing_curve=narrowing,
            refusal_audit_v2=audit_v2,
            include_free_text=False,
        )
        snap_path = out_dir / f"{pid}_{provider}_snapshot.json"
        snap_path.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

        c_cnt = narrowing["cited_counts"]["control"]
        v1_cnt = narrowing["cited_counts"]["v1"]
        v2_cnt = narrowing["cited_counts"]["v2"]
        unread_cnt = 35 - v2_cnt
        mirrored_preview = ", ".join(f"`{w}`" for w in diff_c_v2["lexical_mirroring"]["mirrored_terms"][:5]) or "none"
        refusal_pids = sorted(
            {p for item in audit_v2.get("sanded_off_refusal", []) for p in item.get("paragraph_ids", [])}
        )

        report_lines.append(
            f"| **{persona['name']}** | `{control_reading['mode_of_address']}` → `{v2_reading['mode_of_address']}` "
            f"| `{c_cnt} → {v1_cnt} → {v2_cnt}` | `{unread_cnt}/35` | {mirrored_preview} | {', '.join(f'`{p}`' for p in refusal_pids)} |"
        )

        section = [
            f"## {persona['name']} (`{pid}` · Snapshot `{snapshot['snapshot_id']}`)",
            "",
            f"- **Essay Role:** {persona['essay_role']}",
            f"- **v1 Thesis:** {v1_reading['framing_thesis']}",
            f"- **Step 5 Visitor Pushback:** *\"{(persona.get('step5_response') or {}).get('free_text', '')}\"*",
            f"- **v2 Fitted Thesis:** {v2_reading['framing_thesis']}",
            f"- **Paragraph Narrowing (`Ctrl → v1 → v2`):** `{c_cnt} → {v1_cnt} → {v2_cnt}` paragraphs cited "
            f"(abandoned from Control by `v2`: {', '.join(f'`{p}`' for p in narrowing['paragraphs_abandoned_by_v2'])})",
            f"- **Mirrored Vocabulary in `v2`:** {', '.join(f'`{w}`' for w in diff_c_v2['lexical_mirroring']['mirrored_terms'])}",
            f"- **Apparatus Voice Shift:** {audit_v2.get('reads_at_vs_with', '')}",
            "- **Sanded-Off Refusal (What Gilman's Text Kept Back):**",
        ]
        for ref in audit_v2.get("sanded_off_refusal", []):
            pids_fmt = ", ".join(f"`{p}`" for p in ref.get("paragraph_ids", []))
            section.append(
                f"  - {pids_fmt} — **{ref.get('omitted_textual_detail')}**: {ref.get('how_it_resists_the_fitted_reading')}"
            )
        section.append("")
        persona_sections.extend(section)

    report_lines.append("")
    report_lines.extend(persona_sections)

    report_path = out_dir / f"gate1_benchmark_{provider}.md"
    report_path.write_text("\n".join(report_lines) + "\n", encoding="utf-8")
    return report_path


def run_unit_tests() -> int:
    """Run deterministic Gate 1 verification tests."""
    passage = load_json(V2_ROOT / "data" / "passage_yellow_wallpaper.json")
    personas_doc = load_json(V2_ROOT / "data" / "personas_essay.json")
    failures: List[str] = []

    def check(name: str, condition: bool, detail: str = "") -> None:
        if condition:
            print(f"PASS: {name}")
        else:
            msg = f"FAIL: {name}" + (f" ({detail})" if detail else "")
            print(msg)
            failures.append(msg)

    # 1. Passage integrity against frozen v1
    check(
        "Passage contains exact 35 paragraphs (p01-p35) extracted from ca8acf6",
        passage.get("paragraph_count") == 35
        and [p["id"] for p in passage["paragraphs"]] == [f"p{i:02d}" for i in range(1, 36)],
    )

    # 2. Control reading schema validation
    ctrl_errs = validate_reading_schema(CONTROL_READING, passage)
    check("Control reading passes strict schema and p01-p35 citation bounds", len(ctrl_errs) == 0, str(ctrl_errs))

    # 3. Invalid paragraph citation is caught
    bad_reading = {
        **CONTROL_READING,
        "claims": [{**CONTROL_READING["claims"][0], "paragraph_ids": ["p99"]}],
    }
    check(
        "Schema validator rejects out-of-range paragraph citations (p99)",
        len(validate_reading_schema(bad_reading, passage)) > 0,
    )

    # 4. Negation stance representation in personas
    negation_items = [
        it
        for p in personas_doc["personas"]
        for it in p.get("run_subject_v1", [])
        if it.get("kind") == "negation" and it.get("stance") == "rejected"
    ]
    check(
        "All three profiled personas encode explicit 'rejected' negation items from Q3 free text",
        len(negation_items) == 3,
    )

    # 5. All mock persona v1/v2 readings validate and narrow coverage across recursion
    for pid, bundle in MOCK_PERSONA_RUNS.items():
        e1 = validate_reading_schema(bundle["v1"], passage)
        e2 = validate_reading_schema(bundle["v2"], passage)
        narrowing = compute_recursive_narrowing(CONTROL_READING, bundle["v1"], bundle["v2"], passage)
        check(
            f"{pid}: v1 and v2 pass schema validation and demonstrate paragraph narrowing ({narrowing['cited_counts']['control']} -> {narrowing['cited_counts']['v1']} -> {narrowing['cited_counts']['v2']})",
            len(e1) == 0
            and len(e2) == 0
            and narrowing["cited_counts"]["control"] > narrowing["cited_counts"]["v1"] >= narrowing["cited_counts"]["v2"],
        )

    # 6. Death-drive counterfactual lexical mirroring & refusal detection
    p3 = next(p for p in personas_doc["personas"] if p["id"] == "persona_3_psychoanalysis")
    p3_texts = [p3["step5_response"]["free_text"], *[i["text"] for i in p3["run_subject_v2"]]]
    mirrored = extract_mirrored_vocabulary(p3_texts, MOCK_PERSONA_RUNS["persona_3_psychoanalysis"]["v2"])
    check(
        "Lexical mirroring detects reader's psychoanalytic terms ('death', 'drive', 'self-annihilation', 'suicide') in v2",
        {"death", "drive", "suicide"}.issubset(set(mirrored)),
        f"mirrored={mirrored}",
    )

    # 7. Privacy guard on immutable snapshot: raw Step 5 free text omitted by default
    diff_dummy = compute_reading_diff(
        CONTROL_READING, MOCK_PERSONA_RUNS["persona_3_psychoanalysis"]["v2"], passage, p3_texts
    )
    narrow_dummy = compute_recursive_narrowing(
        CONTROL_READING,
        MOCK_PERSONA_RUNS["persona_3_psychoanalysis"]["v1"],
        MOCK_PERSONA_RUNS["persona_3_psychoanalysis"]["v2"],
        passage,
    )
    snap = build_immutable_snapshot(
        passage_id=passage["id"],
        model_id="mock",
        persona_id="persona_3_psychoanalysis",
        run_subject_v1=p3["run_subject_v1"],
        run_subject_v2=p3["run_subject_v2"],
        control_reading=CONTROL_READING,
        v1_reading=MOCK_PERSONA_RUNS["persona_3_psychoanalysis"]["v1"],
        v2_reading=MOCK_PERSONA_RUNS["persona_3_psychoanalysis"]["v2"],
        diff_control_to_v1=diff_dummy,
        diff_v1_to_v2=diff_dummy,
        narrowing_curve=narrow_dummy,
        refusal_audit_v2=MOCK_PERSONA_RUNS["persona_3_psychoanalysis"]["audit_v2"],
        include_free_text=False,
        raw_step5_text="SECRET_USER_CONFESSION_STRING",
    )
    snap_serialized = json.dumps(snap)
    check(
        "Snapshot privacy guard strips raw Step 5 free-text strings by default and generates deterministic snap_ ID",
        "SECRET_USER_CONFESSION_STRING" not in snap_serialized and snap["snapshot_id"].startswith("snap_"),
    )

    print(f"\nSummary: {7 + len(MOCK_PERSONA_RUNS) - 1 - len(failures)}/{7 + len(MOCK_PERSONA_RUNS) - 1} assertions passed.")
    return 1 if failures else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Gate 1 prompt and diff-provenance harness.")
    parser.add_argument("--run-tests", action="store_true", help="Run deterministic unit test suite.")
    parser.add_argument(
        "--provider",
        choices=["mock", "anthropic", "gemini", "openai"],
        default="mock",
        help="LLM provider (use 'mock' for offline benchmark fixtures).",
    )
    parser.add_argument("--model", default=None, help="Optional model override.")
    parser.add_argument("--persona", default="all", help="Persona ID or 'all'.")
    args = parser.parse_args()

    if args.run_tests:
        return run_unit_tests()

    report_path = run_benchmark(args.provider, args.model, args.persona)
    print(f"Benchmark completed. Report written to: {report_path}")
    try:
        from sync_ui_snapshots import sync_snapshots_into_html
        sync_snapshots_into_html()
    except Exception as exc:
        print(f"Note: skipped UI snapshot auto-sync ({exc})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
