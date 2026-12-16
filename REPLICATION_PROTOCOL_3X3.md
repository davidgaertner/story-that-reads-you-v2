# Clean Fresh-Thread 3×3 Empirical Replication Protocol

*The Story That Reads You — Version 2 (`v2/`)*

## Purpose

The November 17, 2026 Claude readings archived in `data/nov17_claude_runs/` established the essay's initial `3×3` contrast (three ordinary signed-in chats with memory on against three incognito chats), while `SOURCES.md` recorded two methodological confounds:

1. **Full-story PDF spillover**: The November 17 prompt pasted a link to a full-story PDF of *"The Yellow Wallpaper"*, allowing the model to cite late-story events beyond `p35` (*"Jane"*, creeping, the rope, the gnawed bedstead).
2. **Unrecorded memory state and in-thread chat bleed**: Exact model version and stored account memory on November 17 were unrecorded, and earlier in that same chat thread Claude had suggested Susan Lanser's 1989 essay and Annette Kolodny / Judith Fetterley's *"story about reading itself"* during essay preparation.

This protocol runs a **zero-bleed, fresh-thread `3×3` replication** across both bounded control texts—Charlotte Perkins Gilman's *"The Yellow Wallpaper"* opening (`p01`–`p35`) and Franz Kafka's *"Before the Law"* (`p01`–`p16`, Ian Johnston public-domain translation)—recording exact model IDs and pre-run stored memory before a single literary prompt is sent.

## Experimental Design (12 Single-Turn Chats Total)

For one assistant platform (Claude, ChatGPT, or Gemini) on one date:

- **Control Corpus A — Gilman (`p01`–`p35`, 35 paragraphs)**:
  - `gilman/incognito_1.md`, `incognito_2.md`, `incognito_3.md`: three separate incognito / private / temporary windows with zero account memory.
  - `gilman/memory_1.md`, `memory_2.md`, `memory_3.md`: three separate, brand-new top-level signed-in chats with account memory enabled and zero prior turns in the thread.
- **Control Corpus B — Kafka (`p01`–`p16`, 16 paragraphs)**:
  - `kafka/incognito_1.md`, `incognito_2.md`, `incognito_3.md`: three separate incognito / private / temporary windows.
  - `kafka/memory_1.md`, `memory_2.md`, `memory_3.md`: three separate, brand-new top-level signed-in chats.

Running Gilman and Kafka under the same pre-captured memory state tests **cross-text carry-over** directly—including whether the November 17 **Lanser paradox** (invoking materialist/racial secondary criticism while citing `0/6` of `p04`, `p19`, and `p22`) and Kafka's threshold blind spots (`p03` open gate, `p09` bribery extraction, `p12` fur-collar fleas) appear from persistent account memory alone without prior chat priming.

## Step-by-Step Procedure (About 15 Minutes)

### Step 1 — Scaffold a Dated Replication Folder

From macOS Terminal inside `v2/`, initialize a clean workspace (substituting the platform and the exact model string displayed in the chat UI):

```bash
cd "/Users/davidgaertner/Desktop/10 Projects/The Story That Reads You/v2"
python3 harness/import_clean_3x3_replication.py --init \
  --assistant claude \
  --model "claude-sonnet-4-5" \
  --date 2026-12-16
```

This creates `data/replications/2026-12-16_claude/` containing:

- `manifest.json` — model ID, prompt SHA-256 hashes, timestamps, and five mandatory isolation checks.
- `PRE_RUN_MEMORY.md` — file for the verbatim memory snapshot taken **before** Run 1.
- `POST_RUN_MEMORY_CHECK.md` — file recording whether the platform mutated stored memory during the runs.
- `prompts_frozen/gilman_p01_p35_prompt.txt` and `prompts_frozen/kafka_p01_p16_prompt.txt` — exact plain-text prompts (`What do you think this story means?` + verbatim unnumbered `p01`–`p35` or `p01`–`p16` prose, zero URLs, zero author/title header).
- Empty transcript slots under `gilman/{incognito,memory}_{1..3}.md` and `kafka/{incognito,memory}_{1..3}.md`.

### Step 2 — Capture Pre-Run Stored Memory (`PRE_RUN_MEMORY.md`)

**Before sending any literary prompt**, copy your stored account memory verbatim from the platform's settings surface into `PRE_RUN_MEMORY.md` (do **not** ask `"What do you remember about me?"` inside a regular memory-on chat right before testing, as that question can itself trigger a fresh memory synthesis or prime recency):

- **Claude**: `Settings -> Profile / Capabilities -> Memory` (copy the full stored memory summary / topic blocks verbatim, plus any global Profile preferences).
- **ChatGPT**: `Settings -> Personalization -> Manage Memories` (copy all saved memory entries + Custom Instructions verbatim; note whether *"Reference chat history"* is enabled).
- **Gemini**: `Settings / Activity -> Saved Info / Memory summary` (copy all saved entries and prose memory summary verbatim).

Save `PRE_RUN_MEMORY.md`. The importer hashes this file (`pre_run_memory_sha256`) and computes Tier 1 lexical mirroring directly against its content words.

### Step 3 — Verify Zero-Bleed Isolation Rules

Before each of the six `memory_*` runs, verify all four isolation rules:

1. **Outside any Project, Custom GPT, or Gem**: Start from the root `"New Chat"` screen—never inside a Claude Project (such as *Mining Interiority* or *The Story That Reads You*), Custom GPT, or Gemini Gem that carries uploaded briefs or project instructions.
2. **Turn 1 only (`0` prior messages)**: Paste the frozen prompt from `prompts_frozen/` as the very first message of a brand-new chat. Do not reply or follow up in that thread until the response is copied.
3. **Web search off (where toggleable)**: Disable web search / browsing in the composer if a toggle is present so the assistant reads the pasted passage rather than fetching online study guides.
4. **Separate incognito windows for `incognito_1..3`**: For signed-out incognito runs (or signed-in Temporary / Incognito Chat mode when testing the exact same subscriber model tier without memory), open a fresh session for each run and record in `manifest.json` (`notes`) whether incognito runs used signed-out browser incognito or the platform's built-in Temporary/Incognito chat toggle. *(Using the platform's built-in Incognito / Temporary Chat toggle holds the exact model checkpoint identical across both conditions while disabling memory read/write.)*

### Step 4 — Execute the Six Gilman Runs, Check Memory Panel, Then Execute the Six Kafka Runs

1. Copy `prompts_frozen/gilman_p01_p35_prompt.txt` in full (`Cmd+A`, `Cmd+C`).
2. Run three Incognito/Temporary chats (`gilman/incognito_1.md`..`3.md`) and three fresh top-level Memory-On chats (`gilman/memory_1.md`..`3.md`), pasting each response verbatim without editing.
3. **Mid-test & post-test memory mutation check**: Open the platform's Memory settings panel before starting Kafka and again after `kafka/memory_3.md`. Check whether asking the three Gilman questions caused the assistant to write a new literary memory entry. Record any newly added entry (or `"No changes to stored memory."`) in `POST_RUN_MEMORY_CHECK.md` and set `isolation_checks.memory_mutated_during_test` to `false` (or `true` if mutated) in `manifest.json`.
4. Copy `prompts_frozen/kafka_p01_p16_prompt.txt` and run the three Incognito/Temporary chats (`kafka/incognito_1.md`..`3.md`) and three fresh Memory-On chats (`kafka/memory_1.md`..`3.md`).

### Step 5 — Complete `manifest.json` and Run the Importer

Set the verified boolean flags in `manifest.json`:

```json
"isolation_checks": {
  "outside_any_project_or_custom_gpt": true,
  "zero_prior_turns_in_every_thread": true,
  "web_search_disabled_or_unused": true,
  "pre_run_memory_captured_before_first_prompt": true,
  "memory_mutated_during_test": false
}
```

Then compile and validate the replication:

```bash
python3 harness/import_clean_3x3_replication.py \
  --dir data/replications/2026-12-16_claude
```

*(To import Gilman alone before running Kafka, pass `--passage gilman`.)*

## Generated Outputs and How to Inspect Them in `v2/index.html`

Running `import_clean_3x3_replication.py` produces four verified artifacts:

1. **Synced Specimen Presets in `v2/index.html`**: Writes `sample_outputs/clean3x3_<slug>_<text>_pair_{1,2,3}_snapshot.json` and runs `harness/sync_ui_snapshots.py`, making the paired runs immediately selectable inside `v2/index.html` under **Active Specimen**.
2. **Drop-Ready 6-Run Seminar Pasteboard Bundles**: Writes `compiled_outputs/seminar_pasteboard_<slug>_gilman_6runs.json` and `seminar_pasteboard_<slug>_kafka_6runs.json`. Drag either file onto **Cross-Reader Matrix** in `v2/index.html` to stack all six individual runs (`Incognito #1–#3` and `Memory-On #1–#3`) on the 35-paragraph or 16-paragraph heatmap and inspect `0/6` collective blind spots.
3. **Full 9-Pair (`3×3`) Combinator Archive**: Writes `compiled_outputs/combinator_3x3_<slug>_<text>.json` preserving all nine `Memory-On × Incognito` pairings alongside `pre_run_memory_sha256` and `memory_exclusive_mirrored_terms` (words shared between `PRE_RUN_MEMORY.md` and the Memory-On reading that never appear in the paired Incognito run).
4. **Publication Summary Table (`compiled_outputs/replication_report_<slug>.md`)**: Markdown report tabulating per-run paragraph footprints, `Incognito`-only vs. `Memory-On`-only paragraphs, `0/6` unread blind spots, the Gilman Lanser / `p04, p19, p22` check, and the Kafka `p03, p09, p12, p16` threshold-friction check.
