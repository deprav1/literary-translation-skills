# Changelog

## Unreleased

- Added stylesheet-only EPUB verification against an approved translated edition. It compares all other packaged files byte for byte and rechecks both archive hashes before reporting success.
- Updated the public pilot documentation to link both generation runs and the separately published revisions. Clarified standalone skill validation and D1 setup.
- Made the quote-guided Sol replay independent of manifest enumeration order when totaling API-equivalent costs. Frozen experiment files retain their original checksums.

## 0.6.0 — 2026-11-17

- Added voice authenticity, aloud reading-flow checks, lexical collocation (`сочетаемость`), sociolect preservation, and anti-false-literariness rules across `literary-translation-craft`, `literary-translation-qa`, and `literary-translation-evaluation` (`rubric.md`), plus aligned `review-decision.json` directly with `apply_review_patch.py`.
- Added runnable end-to-end showcase `examples/pipeline-demo/` demonstrating brief, two-stage voice/semantic repair via `apply_review_patch.py`, and EPUB block verification via `verify_epub_edition.py`.
- Organized `docs/WORKFLOW.md` with a process flowchart and scope matrix, and added unified `scripts/check_all.py` running all 9 verification stages (`--fast` / `--only`) plus CI integration in `validate.yml`.
- Extended `validate.yml` CI to run `scripts/validate_site.py`, `node --test`, and frozen experiment replays on every push and pull request; added `site/tests/**` to `pages.yml` triggers.
- Added standalone stdlib EPUB verifier `skills/epub-translation-production/scripts/verify_epub_edition.py` and `references/edition-verification.md` checking OCF/ZIP `mimetype`, OPF language/manifest/spine, XML IDs, internal `#fragment` links, empty emphasis/links, immutable `--source-epub` hashes, and ordered `--blocks` correspondence without claiming EPUBCheck or literary proof.
- Added two-stage semantic and prose-flow discovery protocol `skills/literary-translation-qa/references/error-discovery.md` separating high-recall candidate spotting from independent adjudication.
- Added offline reader-vs-model statistics reporter `scripts/report_blind_stats.py` aggregating `/stats` JSON by work and surfacing model-flagged divergences.
- Synchronized `docs/BLIND_TEST.md` to v6 (48 fragments, 44 vote-eligible), added `scripts/README.md` index (checked by tests), `docs/BOOK_PROFILES.md` local authoring guide, and `docs/solutions/` operational note.

## 0.5.0 — 2026-10-31

- Expanded the blind pilot to `blind-v6` (48 fragments, 44 vote-eligible) by adding 8 contemporary Cory Doctorow (2006) excerpts with CC BY-NC-SA 2.5 attribution and isolated Sol generation records.
- Published preregistered evaluation series (`targeted-review-20261030`, `budget-translation-20261030` plus `replication-2`, `sol-micro-20261031`, and `sol-patch-20261031`) with deterministic replay validators.
- Updated `literary-translation-craft`, `literary-translation-qa`, and `literary-translation-evaluation` around adjudicated local repairs, skipped zero-finding editor calls, full-route cost accounting, and added the standalone `apply_review_patch.py` helper inside `literary-translation-qa`.

## 0.4.0 — 2026-10-30

- Regenerated all 120 AI candidates in eight fresh tool-disabled Sol sessions: short request, source-linked plan, four-scene pilot, calibration, craft draft, QA critique, adjudicated editing and frozen-output diagnostics.
- Published stage outputs, instructions, hashes, runtime summaries and actual coverage; historical translations were supplied only to the final corpus builder.
- Kept previous datasets and vote identities separate; current statistics can be filtered by work.

## 0.3.0 — 2026-10-30

- Added traceable execution stages, source/translation boundary checks, and conflict resolution for literary editing.
- Added standalone comparison-design guidance on isolated generation, reference exposure, skipped votes and versioned results.
- Improved the reading interface with passage navigation, skipping without a vote, reading controls, and results grouped by generation conditions.

## 0.2.0 — 2026-10-29

- Added `literary-translation-evaluation`: a standalone, context-first evaluation skill with hard gates, blind pairwise review, compact dimensions, and explicit limits.
- Added a source-backed evaluation/discovery note without bundling third-party skill files or book material.
- Inspected popular translation implementations; added compact context handoffs, glossary sense/alias decisions, and conditional Russian editing checks to the craft skill.
- Kept automated assessments distinct from professional human acceptance and preference collection distinct from diagnostic filtering.

## 0.1.0 — 2026-10-29

- Three general skills for literary craft, independent review, and EPUB production.
- Three optional Russian-language book profiles.
- English and Russian documentation, installation recipes, and synthetic examples.
- Standalone reference templates and Codex picker metadata.
- Standard-library validation, behavior tests, and GitHub Actions CI.

Initial public release. No translation-quality benchmark or universal reader/TTS compatibility is claimed.
