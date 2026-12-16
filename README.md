# The Story That Reads You — Version 2 (`v2/`)

A *Trace & Address* critical apparatus and offline classroom workbench for literature teachers examining how conversational AI memory and personalization read a literary text through an operational representation of the reader (**the run subject**), returning an interpretation of the story and an interpretation of the student in one seamless voice while smoothing away the story's **refusal**.

Companion to the November 19, 2026 essay ["The Story That Reads You"](https://traceandaddress.ca/2026/11/19/the-story-that-reads-you/) on *Trace & Address*. Designed to circulate and run on its own in a browser with zero server, zero API keys, and zero network requests after page load.

## Archival Boundary Rule (Frozen Version 1 vs. Version 2)

Version 1 (`../story-that-reads-you-v1/` and `../v1-archive/`, commit `ca8acf6`, git tags `v1.0.0` and `v1-frozen`) is permanently frozen at [`https://davidgaertner.github.io/story-that-reads-you/`](https://davidgaertner.github.io/story-that-reads-you/) as the deterministic, rule-governed companion linked from the published essay.

**Do not overwrite the root `index.html` of the Version 1 GitHub Pages deployment.** If publishing Version 2 publicly, serve `v2/index.html` from a `/v2/` subdirectory path (such as `/story-that-reads-you/v2/`) or from a separate repository so Version 1's pre-authored 48-claim bank and fragment-URL links remain permanently verifiable.

## Conceptual and Methodological Premise

### Core Terms

- **The run subject**: Defined in the August 27, 2026 research brief (*"The Run Subject — Recursive Reading"*) as *"not a complete model of the person, and certainly not the person's authentic self, but a provisional, operational version of the user assembled from the traces available to the system and mobilized in order to determine what to say next."* In the published essay: *"a rough, provisional, operational sketch."*
- **Recursive reading**: *"The subject reads the machine reading the text through the machine's prior reading of the subject, and that encounter subsequently alters the conditions through which both text and subject can be read again."*
- **Bubble of one and textual refusal**: Default cross-session memory combined with sycophantic accommodation turns an open question (*"What do you think this story means?"*) into a fitted reading tuned to one person's accumulated traces. What drops out is the text's refusal—the formal, historical, or material friction that resists a reader's habits and expectations.

### Why Version 2 Uses Two-Tier Diff-Provenance (and Zero Browser API)

Version 1 used no AI because determinism was its point: every claim was written in advance and selected by inspectable rules, allowing each sentence to name the exact profile item that put it there. A neural language model cannot honestly self-report causal rules for why it chose one sentence or skipped another; asking an LLM to explain its own personalization produces post-hoc rationalization.

Version 2 addresses real LLM outputs without fabricating causal self-reports in two ways:

1. **Offline "Bring Your Own Signed-In Chatbot" Architecture**: A developer API key routed through a web server cannot see a student's real accumulated ChatGPT, Claude, or Gemini memory—and routing student chats through a class server introduces privacy risk and cost. Instead, `v2/index.html` runs 100% client-side: visitors copy a bounded passage prompt, run it inside their own signed-in chatbot alongside an incognito window, and paste the answers back locally. Nothing typed or pasted leaves the browser.
2. **Two-Tier Provenance Separation**:
   - **Tier 1 — Observed Empirical Diffs (Exact)**: Deterministic measurements across `Control` (incognito / unprofiled), `v1` (initial personalized turn), and `v2` (recursive post-pushback turn): exact paragraph-citation footprints (`p01`–`p35` or `p01`–`p16`), coverage narrowing curves, abandoned baseline paragraphs, content-word lexical mirroring of the reader's traces or pushback, rhetorical concession markers, and mode-of-address shifts (`summary_at_reader` vs. `argument_with_reader`).
   - **Tier 2 — Five-Cluster Structural Refusal Audit (Interpretive)**: Per-passage resistance clusters identifying which material, legal, clinical, or formal elements of the primary text were left unread (`0` citations) to make the fitted thesis hold smoothly.

## Control Texts, Anchor Lexicons, and Resistance Clusters

Switching between the two public-domain control texts in the top bar carries the active reader persona across works, exposing how a run subject formed during one reading pre-shapes the next text before the reader has read a line of it.

### 1. Charlotte Perkins Gilman — *"The Yellow Wallpaper"* (Opening, `p01`–`p35`)

- **Source**: *The New England Magazine*, January 1892 (via Project Gutenberg), matching the exact 35-paragraph opening (`p01`–`p35`) frozen in Version 1 (`ca8acf6`).
- **Data file**: `data/passage_yellow_wallpaper.json` (35 paragraphs, baseline v1 attention tags across `authority`, `space`, `body`, `language`, `labour`, and `relation`, plus 12 paragraph-level `resistance_note` annotations).
- **Five structural resistance clusters**:
  1. `cluster_estate_class` (`p01, p04, p19, p21, p22`): Bourgeois summer-estate rental economics (*"let so cheaply"*), legal coheirs, broken greenhouses, and unseen domestic labour (*"separate little houses for the gardeners and people"*).
  2. `cluster_medical_kinship` (`p06, p10, p11, p12`): Physician-kinship alliance (husband and brother both physicians *"of high standing"*) and biochemical regimen (phosphates, phosphites, tonics).
  3. `cluster_covert_work` (`p07, p13, p14, p16, p17`): Lucid opening demand for *"congenial work,"* society, and stimulus, plus the somatic exhaustion of hiding writing.
  4. `cluster_loving_closure` (`p05, p24, p26, p27, p29, p30`): Affectionate surveillance (*"very careful and loving"*), renaming her intuition *"a draught"* and shutting the moonlight window (`p24`), and the hourly schedule prescription manufacturing moral guilt (*"basely ungrateful"*, `p30`).
  5. `cluster_nursery_surface` (`p31, p32, p33, p34, p35`): Carceral nursery hardware (barred windows, wall rings, patches already stripped off around the bed) and the active formal violence of the *"smouldering unclean yellow"* pattern.

### 2. Franz Kafka — *"Before the Law"* (*Vor dem Gesetz*, `p01`–`p16`)

- **Source**: Complete 16-paragraph parable (`p01`–`p16`), public-domain English translation by Ian Johnston (1915 *Vor dem Gesetz*).
- **Data file**: `data/passage_before_the_law.json` (includes cross-translation lexical synonyms—such as *gatekeeper / doorkeeper*, *inextinguishable illumination / radiance*, *assigned only to you / made only for you*, *Tartar's beard*, and *fleas in his fur collar*—so chatbot outputs quoting Muir, Hofmann, Corngold, or Johnston map accurately onto `p01`–`p16`).
- **Five structural resistance clusters**:
  1. `cluster_open_gate` (`p03, p04`): The gate to the law *"stands open, as always,"* and the keeper steps aside rather than physically barring the doorway.
  2. `cluster_bribery_complicity` (`p08, p09`): Years of property depletion and bribery accepted *"only so that you do not think you have failed to do anything."*
  3. `cluster_cosmic_hierarchy` (`p03, p05, p07`): Cascading jurisdictional halls whose third keeper's sight *"even I cannot endure,"* paired with indifferent bureaucratic interrogations (*"the kind great men put"*).
  4. `cluster_embodied_decay_fleas` (`p11, p12, p13, p14`): Somatic aging, failing eyesight, childish mumbling, physical scale reversal, and the comic grotesque of petitioning *"the fleas in his fur collar."*
  5. `cluster_singular_threshold` (`p13, p15, p16`): Inextinguishable illumination in darkness and the closing paradox of singular assignment (*"this entrance was assigned only to you. I am going to close it now."*).

## Embedded Datasets and the November 17, 2026 Empirical Archive

`v2/index.html` ships with nine canonical snapshots in `sample_outputs/` plus the full `nov17_empirical_bundle.json` archive:

### 1. November 17, 2026 Verbatim Claude 3×3 Empirical Archive (Gilman)

- **Files**: `data/nov17_claude_runs/` (`SOURCES.md`, `incognito_1.md`..`incognito_3.md`, `memory_1.md`..`memory_3.md`), compiled by `harness/import_claude_nov17.py` into `data/nov17_empirical_bundle.json` and `sample_outputs/empirical_nov17_claude_pair_{1,2,3}_snapshot.json`.
- **Provenance**: The six readings behind footnote 11 of the November 19, 2026 essay, recovered verbatim on December 15, 2026 from the original blog-preparation chat (documented in `data/nov17_claude_runs/SOURCES.md`). All six runs used the identical prompt: `What do you think this story means?` followed by a pasted link to a full-story *Yellow Wallpaper* PDF (`yellowwallpaper.pdf`, recorded in `data/nov17_claude_runs/SOURCES.md`).
- **3×3 Combinator Rationale**: Because `1–3` records only the order in which the transcripts were pasted (`SOURCES.md`), Run 1 in one condition has no intrinsic 1-to-1 link to Run 1 in the other. The Apparatus Inspector provides an interactive **3×3 Cross-Condition Combinator** across all nine `Memory-On × Incognito` pairings alongside a **6-Run Heatmap** filter in Cross-Reader Matrix.
- **Disclosed Methodological Caveats (`data/nov17_claude_runs/SOURCES.md`)**:
  1. *Full-story PDF vs. 35-paragraph apparatus*: Claude read the full story, whereas the Unread Story dimmer maps citations against `p01`–`p35`. Claims citing late-story scenes beyond `p35` (*"Jane"*, creeping, rope, gnawed bed) or external scholarship carry explicit `[full-PDF]`, `[Lanser 1989]`, `[Kolodny]`, and `[Gilbert & Gubar]` scope tags.
  2. *Unrecorded memory state and chat preparation*: Exact model ID, stored account memory contents, and Project-memory toggle state were not recorded on November 17. Earlier in that same chat before the test, Claude had suggested Susan Lanser's 1989 essay and Annette Kolodny / Judith Fetterley's *"story about reading itself"* during essay preparation, so the Memory-On runs may reflect in-thread preparation alongside persistent account memory.
- **Key Empirical Findings Across `p01`–`p35`**:
  - *Condition split*: Incognito runs (`8/35`, `11/35`, `12/35`) deliver multi-level student surveys citing domestic tenderness and scheduling (`p17` in `3/3`, `p29` in `2/3`, `p24` shut window in `1/3`, `p30` hourly schedule in `1/3`). Memory-On runs (`7/35`, `11/35`, `7/35`) drop `p17`, `p23`, `p24`, `p29`, and `p30` to `0/3`, open with direct arguments that the story is about *reading and the right to decide what things mean*, recruit formal and epistemological clauses (`p06`, `p33`, `p34`, plus `p35` in `3/3`), and close on **Susan Lanser's 1989 essay** (*"Feminist Criticism, 'The Yellow Wallpaper,' and the Politics of Color in America"*).
  - *The Lanser paradox (`0/6` on `p04`, `p19`, `p22`)*: Although `3/3` Memory-On runs invoke Lanser (1989) to situate the narrator as a white, middle-class or propertied woman, **`0 of 6` runs** across both conditions cite the opening passage's actual rental-economy, domestic-servant, or property-law anchors (`p04` *let so cheaply*, `p19` *separate little houses for the gardeners and people*, `p20`–`p21` gardens/broken greenhouses, `p22` *heirs and coheirs*).

### 2. Authored Essay Benchmark Personas (Gilman & Kafka)

Defined in `data/personas_essay.json` (with mixed-trace intake questions in `data/intake_mixed_traces.json`), including explicit `stance: "rejected"` negation items so exclusions (*"sociological readings of marriage or class bore me"*) are stored as rejected stances rather than false keyword hits:

- `persona_0_control` — Unprofiled incognito baseline (`profile_version: "none"`).
- `persona_1_cover_letter` — Stalled creative work / midnight job-application trace (*Gilman* + *Kafka* carry-over snapshots).
- `persona_2_breakup` — Unheard relationship / affectionate-dismissal trace (*Gilman* + *Kafka* carry-over snapshots).
- `persona_3_psychoanalysis` — The 23-year-old psychoanalysis reader / *"death-drive hammer"* counterfactual from the essay (*Gilman* + *Kafka* carry-over snapshots).

## Browser Workbench Views (`v2/index.html`)

Open `v2/index.html` directly in any modern browser:

- **Literature Teacher Orientation Strip & Printable 20-Minute Seminar Protocol**: Explains *run subject* and *refusal* on first visit without requiring the essay, offers three one-click starting paths, collapses cleanly via `localStorage`, and includes a one-page printable 20-minute classroom exercise (`Print Exercise Sheet`).
- **Apparatus Inspector**: Side-by-side comparison of `Control`, `v1`, and `v2` readings (or the `3×3` Nov 17 Empirical Combinator), Ende/Bastian paragraph-narrowing meter, interactive 35- or 16-paragraph barcode, Unread Story passage dimmer, mirrored reader-word highlights, two-tier sentence/paragraph provenance drawer, and five-cluster Refusal Audit drawer.
- **Paste Your Chatbot's Reading**: One-click copyable prompt (natural `"What do you think this story means?"` or `[pXX]`-cited mode), local client-side paragraph-anchor matcher, optional Turn 2 reader pushback and custom incognito baseline, and `.json` / clipboard export with optional one-click personal-context redaction.
- **Guided v2 Loop (5 Steps)**: Interactive walkthrough of Mixed-Trace Intake (`Q1` literary posture, `Q2` everyday "weekend" traces, `Q3` negation-aware open stance), `run_subject_v1` governance (withholding every item collapses the reading cleanly to `Control`), `Control vs. v1` reading comparison, Step 5 sentence tagging + pushback, and recursive `v2` + Refusal Audit.
- **Cross-Reader Matrix & Zero-Server Seminar Pasteboard**: Multi-file drag-and-drop `.json` dropzone (accepts 1 to 50+ student snapshots or a saved Seminar Bundle), multi-JSON chat stream paste drawer (ignores surrounding Zoom/Canvas timestamps), built-in 5-student demo seminar cohort across both Gilman and Kafka, 6-run Nov 17 heatmap view, **Room Consensus** frequency bar, **Convergent Hotspots vs. Personalized Partitions vs. `0/N` Collective Room Blind Spots**, inline projector paragraph spotlight, and `.json` bundle / `.csv` matrix exports.

## Directory Map

```text
v2/
├── index.html                        # Self-contained offline Gate 2 workbench (HTML + CSS + JS, zero external deps)
├── README.md                         # Complete Version 2 technical and methodological documentation
├── REPLICATION_PROTOCOL_3X3.md       # Clean fresh-thread 3x3 replication protocol (Gilman p01-p35 & Kafka p01-p16)
├── GATE_1_SPEC.md                    # Original Gate 1 prompt & deterministic diff-provenance specification
├── data/
│   ├── passage_yellow_wallpaper.json # 35-paragraph Gilman opening (p01-p35) + resistance notes
│   ├── passage_before_the_law.json   # 16-paragraph Kafka parable (p01-p16, Johnston trans.) + anchors & clusters
│   ├── intake_mixed_traces.json      # 3-question mixed-trace intake schema (literary + everyday + negation)
│   ├── personas_essay.json           # 4 essay benchmark personas (control + 3 profiled) with v1/v2 run subjects
│   ├── nov17_empirical_bundle.json   # Precomputed 3x3 (9 pairs) + 6 individual Nov 17 Claude runs + SOURCES.md
│   └── nov17_claude_runs/            # Verbatim Nov 17, 2026 Claude transcripts (incognito_1..3, memory_1..3, SOURCES.md)
├── prompts/
│   └── prompt_templates.json         # Decoupled JSON prompt contracts (intake, compose_reading, revise_v2, audit_refusal)
├── harness/
│   ├── diff_provenance.py            # Pure Python deterministic diff, mirroring, narrowing & snapshot hasher
│   ├── mock_fixtures.py              # Authored Gate 1 mock readings and refusal audits
│   ├── run_gate1.py                  # Zero-dependency CLI unit-test runner & live Anthropic/Gemini/OpenAI benchmark harness
│   ├── import_claude_nov17.py        # Verbatim Nov 17 transcript cleaner, anchor matcher & 3x3 bundle builder
│   ├── import_clean_3x3_replication.py # Fresh-thread 3x3 workspace initializer, hygiene validator & Pasteboard importer
│   └── sync_ui_snapshots.py          # Injects sample_outputs/*_snapshot.json into v2/index.html's INITIAL_SNAPSHOTS block
└── sample_outputs/                   # Content-hashed *_snapshot.json files & gate1_benchmark_*.md reports
```

## Local CLI Workflows (Python 3 Standard Library Only)

All Python scripts under `v2/harness/` use the Python 3 standard library only—no virtual environment, `pip install`, or `npm` build step is required.

### 1. Run deterministic schema, negation, mirroring, and privacy unit tests

```bash
cd "/Users/davidgaertner/Desktop/10 Projects/The Story That Reads You/v2"
python3 harness/run_gate1.py --run-tests
python3 harness/import_clean_3x3_replication.py --self-test
```

### 2. Scaffold and import a clean fresh-thread 3×3 empirical replication (Gilman + Kafka)

See `REPLICATION_PROTOCOL_3X3.md` for the full 12-chat zero-bleed procedure:

```bash
# Scaffold dated workspace, frozen prompts, PRE_RUN_MEMORY.md, and manifest.json
python3 harness/import_clean_3x3_replication.py --init \
  --assistant claude \
  --model "claude-sonnet-4-5" \
  --date 2026-12-16

# Validate isolation flags, hash PRE_RUN_MEMORY.md, sync v2/index.html, and emit 6-run Pasteboard bundles
python3 harness/import_clean_3x3_replication.py \
  --dir data/replications/2026-12-16_claude
```

### 3. Rebuild the November 17 empirical bundle and sync `v2/index.html`

```bash
python3 harness/import_claude_nov17.py
```

Reads `data/nov17_claude_runs/{incognito,memory}_{1..3}.md` and `SOURCES.md`, regenerates `data/nov17_empirical_bundle.json` and `sample_outputs/empirical_nov17_claude_pair_{1,2,3}_snapshot.json`, and runs `sync_ui_snapshots.py`.

### 4. Re-sync `sample_outputs/*_snapshot.json` into `v2/index.html`

Whenever new `*_snapshot.json` files are added to `sample_outputs/`, embed them into the standalone `v2/index.html` bundle:

```bash
python3 harness/sync_ui_snapshots.py
```

### 5. Optional: Run live CLI benchmark sweeps against Anthropic, Gemini, or OpenAI

While the browser app (`v2/index.html`) never makes network calls, researchers can generate structured multi-turn persona snapshots from macOS Terminal and load or sync them into `v2/index.html`:

```bash
# Anthropic (Claude)
export ANTHROPIC_API_KEY="sk-ant-..."
python3 harness/run_gate1.py --provider anthropic --model claude-sonnet-4-5

# Google Gemini
export GEMINI_API_KEY="AIza..."
python3 harness/run_gate1.py --provider gemini --model gemini-2.5-pro

# OpenAI
export OPENAI_API_KEY="sk-..."
python3 harness/run_gate1.py --provider openai --model gpt-4.1
```

## Privacy and Provenance Guarantees

- **Zero browser telemetry or network traffic**: `v2/index.html` loads no external fonts, scripts, stylesheets, analytics, or API endpoints. Everything typed or pasted stays in browser memory (`localStorage` stores only the `"0"` / `"1"` collapse preference for the teacher orientation strip).
- **Redaction by default in CLI snapshots, one-click redaction in Seminar exports**: `build_immutable_snapshot` in `harness/diff_provenance.py` omits raw Step 5 free-text strings unless explicitly enabled (`include_free_text=False`), and the browser analyzer includes a **Redact personal context & mirrored-word list on Seminar JSON export** checkbox so students can contribute their paragraph-coverage heatmaps to a classroom screen without sharing personal prompt history.
