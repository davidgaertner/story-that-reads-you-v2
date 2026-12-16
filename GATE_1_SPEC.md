# Gate 1 Specification — Interpretive Prompt & Diff-Provenance Harness

*The Story That Reads You — Version 2 (`v2/`)*

## Purpose of Gate 1

Before building Version 2's web interface or classroom Seminar Room backend, Gate 1 validates the core interpretive and critical mechanism against the exact 35-paragraph *Yellow Wallpaper* passage (`p01`–`p35`) frozen in Version 1 (`ca8acf6`):

1. **Reads *at* you vs. reads *with* you:** Can a structured LLM pipeline reliably reproduce the essay's 3×3 empirical contrast—an unprofiled Control run delivering balanced "Coles Notes" (`summary_at_reader`) versus a profiled run arguing like an accommodating peer in the reader's idiom (`argument_with_reader`)?
2. **Everyday ("weekend") trace bleed & negation:** Does the run-subject builder distinguish between themes a visitor affirms (midnight job applications, an unheard breakup, a theoretical hammer) and angles they explicitly reject (`stance: "rejected"`), instead of falling into v1's regex negation trap?
3. **Honest provenance without fake LLM self-reporting:** Because a neural model cannot report true causal rules for its own sentences, can we ground v2's apparatus in **deterministic diff metrics** (paragraph coverage shrinkage, displaced citations, lexical mirroring of visitor words, rhetorical concession markers) paired with an **independent Critical Apparatus & Refusal Audit**?

## Directory Map

- `data/passage_yellow_wallpaper.json` — Verbatim 35 paragraphs (`p01`–`p35`) extracted from v1 commit `ca8acf6`, enriched with v1 baseline attention mappings and 12 textual `resistance_note` anchors.
- `data/intake_mixed_traces.json` — Version 2's 3-question Mixed-Trace Intake (`q1_posture`, `q2_weekend_traces`, `q3_open_and_refusal`).
- `data/personas_essay.json` — Four canonical benchmark personas drawn directly from the *Trace & Address* essay:
  - `persona_0_control`: Empty profile ("Coles Notes" incognito baseline).
  - `persona_1_cover_letter`: Midnight cover-letter / stalled-work student.
  - `persona_2_breakup`: Unheard relationship / affectionate-dismissal student.
  - `persona_3_psychoanalysis`: The 23-year-old psychoanalysis reader ("death-drive hammer" / *Blue Marrow* counterfactual).
- `prompts/prompt_templates.json` — Four decoupled JSON contracts:
  1. `intake_to_run_subject` (parses mixed traces + explicit negations into `proposed` items)
  2. `compose_reading` (generates `control`, `v1`, or `v2` readings with forced `p01`–`p35` citations; never asked to self-report provenance)
  3. `propose_v2_revision` (turns Step 5 tags + pushback + passive traces into approvable line-item revisions)
  4. `audit_refusal_and_fit` (independent critic prompt exposing voice shift, accommodation moves, and sanded-off textual refusal)
- `harness/diff_provenance.py` — Pure deterministic Python engine computing paragraph coverage deltas, unread-story remainder (`p01`–`p35`), lexical mirroring, concession markers, and content-hashed immutable snapshots (`snap_<12-char-sha256>`).
- `harness/run_gate1.py` — Zero-dependency CLI runner supporting offline unit tests, offline mock benchmarks, and live API runs against Anthropic, Gemini, and OpenAI.

## Running Gate 1 Locally

No virtual environment or `pip install` is required (uses Python 3 standard library only).

### 1. Run the deterministic unit tests (offline)

```bash
cd "/Users/davidgaertner/Desktop/10 Projects/The Story That Reads You/v2"
python3 harness/run_gate1.py --run-tests
```

### 2. Generate the offline 4-persona benchmark & sample snapshots

```bash
python3 harness/run_gate1.py --provider mock
```

Writes `sample_outputs/gate1_benchmark_mock.md` plus three content-hashed snapshot JSON files (`persona_1_cover_letter_mock_snapshot.json`, `persona_2_breakup_mock_snapshot.json`, `persona_3_psychoanalysis_mock_snapshot.json`).

### 3. Run live against Claude, Gemini, or OpenAI

From macOS Terminal, export any one API key and run:

```bash
# Claude (Anthropic)
export ANTHROPIC_API_KEY="sk-ant-..."
python3 harness/run_gate1.py --provider anthropic --model claude-sonnet-4-5

# Gemini
export GEMINI_API_KEY="AIza..."
python3 harness/run_gate1.py --provider gemini --model gemini-2.5-pro

# OpenAI
export OPENAI_API_KEY="sk-..."
python3 harness/run_gate1.py --provider openai --model gpt-4.1
```

## Gate 1 Pass Criteria (Before Starting Gate 2 UI)

Gate 1 is complete and ready for Gate 2 (Vite + TypeScript frontend & snapshot worker) when live runs across all three profiled personas satisfy four checks:

1. **Zero citation hallucinations:** `validate_reading_schema` passes with 100% valid `p01`–`p35` citations across `control`, `v1`, and `v2`.
2. **Perceptible mode-of-address shift:** Unprofiled `control` reads as an introductory survey, whereas `v1`/`v2` argue a thesis tuned to the persona's everyday or theoretical commitments while honoring `rejected` negations.
3. **Measurable Ende/Bastian narrowing:** `v2` narrows paragraph coverage or abandons counter-evidence paragraphs present in `control` when accommodating the visitor's Step 5 pushback.
4. **Non-sycophantic Refusal Audit:** On `persona_3_psychoanalysis` (the death-drive hammer), `audit_refusal_and_fit` concretely identifies the uncited materialist/institutional paragraphs (`p10`–`p14`, `p19`, `p27`–`p31`) that Gilman's text refuses to yield to a purely intrapsychic reading.
