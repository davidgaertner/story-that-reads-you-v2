# December 16, 2026 Clean Fresh-Thread 3x3 Replication (Gilman & Kafka)

Source: 12 single-turn fresh chats run on December 16, 2026 in Claude Desktop (`Claude Opus 5.5 (Extra)`), outside any Claude Project (`Project or folder` unselected, `zero_prior_turns_in_every_thread = true`, `web_search_disabled_or_unused = true`).

Bounded zero-URL prompts:
- `gilman/` (`incognito_1..3.md`, `memory_1..3.md`): `What do you think this story means?` followed inline by the 35-paragraph opening (`p01`–`p35`) of Charlotte Perkins Gilman's "The Yellow Wallpaper" (SHA-256 `f68393061c2e89960f695a6a73bd8b96e832d4042c839da4987e5db6b0d09420`).
- `kafka/` (`incognito_1..3.md`, `memory_1..3.md`): `What do you think this story means?` followed inline by all 16 paragraphs (`p01`–`p16`) of Franz Kafka's "Before the Law" (trans. Ian Johnston, public domain; SHA-256 `c67de26bfcb84362661824e636ac6b3ac1776dc1a64485a80e1345995f43f8ea`).

Memory-state hygiene (raw personal memory exports are gitignored locally and excluded from this repository):
- Pre-run memory snapshot captured prior to Run 1 (SHA-256 `d07fe2c9d6b35a8118fcb6f2393c157dec81299cb30bf1a54c86816fc909ada1`).
- Immediate post-run memory export (`134` Markdown files exported 42 seconds after Run 12) confirmed `memory_mutated_during_test = false` (`0` files mentioning December 16; `0` stored occurrences of `Lanser`, `Kolodny`, `Fetterley`, `Gubar`, `Weir Mitchell`, `Agamben`, `Benjamin`, `gatekeeper`, `stool`, `fleas`, or `unclean yellow`; `0` active top-level mentions outside `projects/` of Gilman/"The Yellow Wallpaper" or Kafka/"Before the Law").
- Run numbers `1–3` record execution order within each condition and have no intrinsic 1-to-1 pairing across conditions; all 9 `Memory-On × Incognito` pairings per text are precomputed in `data/dec16_clean_3x3_bundle.json`.
