# A practical literary translation workflow

## Process map

```mermaid
flowchart LR
  A["1. Scope & Brief"] --> B["2. Pilot & Draft (craft)"]
  B --> C["3. Two-Stage Discovery (QA)"]
  C --> D["4. Editorial Adjudication"]
  D --> E["5. Exact Local Patch (apply_review_patch.py)"]
  E --> F["6. Post-Apply Voice & Aloud Read"]
  F --> G["7. Edition Build & Verify (verify_epub_edition.py)"]
```

For a runnable 5-block demonstration of stages 1–7, see [the end-to-end pipeline demo](../examples/pipeline-demo/README.md).

## Scope matrix

Scale artifacts and checks to the actual request instead of running a book pipeline on two paragraphs:

| Request scope | Primary skills | Required artifacts | Skipped unless requested | Verification gate |
|---|---|---|---|---|
| **Chat excerpt** (1–3 paragraphs) | `craft`, optional `qa` | Inline context & prose notes | JSON logs, hashes, EPUB tools | Source alignment + aloud reading feel |
| **Sample / short story** | `craft`, `qa` | Short brief, two-stage findings | Full-book passport, EPUB build | `apply_review_patch.py` if file-backed + aloud reread |
| **Full book** | `craft`, `qa`, optional book profile | Versioned brief, glossary, `execution-record.json` | Premature CSS/EPUB passes | Chunk ID parity, continuity across boundaries, aloud reread |
| **Translated EPUB release** | `epub-translation-production` | Accepted blocks JSON, `release-record.json` | Rewriting approved prose | `verify_epub_edition.py`, EPUBCheck, multi-viewport screenshots, reader TTS check |
| **Blind evaluation study** | `literary-translation-evaluation` | Isolated contexts, `rubric.md` record | Unlogged reference exposure | Content/context/form gates before scores; masked pairwise choice |

## 1. Agree on the task

Identify the source and target languages, edition, genre, audience, available context, and requested result. Distinguish an original text from an intermediary translation. An excerpt, a sample review, a full book, and an EPUB release are different scopes.

For a book, use a versioned translation brief and a manageable chapter map. Record source locations for important decisions about voices, character knowledge, forms of address, names, recurring images, and ambiguous meanings. The source remains authoritative; the passport, glossary and summaries are editable aids. For two paragraphs, a concise statement of viewpoint and intended tone may be enough.

## 2. Translate a representative passage first

Before scaling a long project, translate representative scenes that expose different voices and formal challenges. Read them both against the source and as target-language writing. Adjust the plan where needed; do not scale an obviously calqued approach merely because its JSON is valid.

When more than one model is available and authorized, assign planning, difficult passages, and adjudication to a capable coordinator/editor. A less costly model may draft passages only after a representative sample shows acceptable performance and full route cost, including planning, audit and corrections, remains worthwhile. Route wordplay, verse, plot-critical ambiguity, or inadequate drafts to a more capable translator/editor when available. Record actual model roles and do not claim a model or independent reviewer that was not used. If only one model is available, label self-review and report unresolved difficulties.

Record decisions about names, titles, terms by sense, forms of address, recurring formulas, and poetry. A project glossary is revisable. It must not turn a provisional choice into a claim of unique correctness.

## 3. Preserve function and effect

Reordering, idiomatic substitution, necessary explicitation, and compensation can be faithful. Smoothing away intentional broken speech or compressing a pivotal scene can be unfaithful even when the result reads well.

Ask what each detail does: establishes a viewpoint, moves an action, repeats a ritual, carries irony, or changes emotional temperature. Preserve that function rather than counting matching words.

For chunked work, split on meaningful scene or paragraph boundaries, retaining enough adjacent source context. Supply only relevant accepted decisions and, where useful, the prior accepted ending. Clearly mark read-only context so it is not translated as part of the passage. A separate proposal records any newly discovered term or uncertainty.

## 4. Review in two directions

Apply the **dual editorial criterion**—fidelity to the source and natural reading pleasure inside the author's voice:

**Source-based review:** actions, agents, facts, scalar quantities, verb manner, qualifications, chronology, spatial relations, cultural meaning, repetition, omissions, and additions.

**Target-language editing (aloud check):** syntax, lexical collocation (`сочетаемость`), rhythm, breath, dialogue sociolect, and voice authenticity. Distinguish intentional authorial roughness (preserve) from unintended translationese friction—false literariness sanitizing slang, inline dictionary glosses inside fiction, broken idioms, or heavy nominal/genitive chains—which are real defects rather than taste.

A smoother alternative is not automatically a correction. A literal alternative is not automatically more precise. Classify the issue (`error`, `possible_issue`, `valid_alternative`, `preference`) and make the reasoning visible; for `sample` or `full` batches, use two-stage discovery ([error-discovery.md](../skills/literary-translation-qa/references/error-discovery.md)).

For a comparison study, add [literary-translation-evaluation](../skills/literary-translation-evaluation/SKILL.md): apply content, context, and form gates first, then use blind pairwise choices or dimension notes. Keep the actual context, candidate identities, reviewer disagreements, and coverage with the result. Preference counts describe the tested set; they do not establish general literary quality.

Before scoring, confirm that source and historical translation cover the same events and boundaries. For a skill-effect comparison, isolate the generators and hold other conditions constant; record any reference exposure. Keep contaminated or differently generated items in a separate results group. See [comparison design](../skills/literary-translation-evaluation/references/comparison-design.md).

## 5. Adjudicate before writing

Use `accept`, `edit`, `reject`, or `defer`:

- `accept`: the proposed correction is supported and usable as written;
- `edit`: the issue is real but the proposed replacement needs adjustment;
- `reject`: the alleged error is unsupported or the current wording is valid;
- `defer`: more context or specialist evidence is needed.

Record the complete source context and complete before/after target block. Exclude quotation marks that only format a suggestion in a report. A skipped patch remains unresolved until explicitly handled.

For a local defect, give the editor the exact source quote, a unique current target span and its reason. Apply only an adjudicated replacement, leaving unrelated text intact. The QA skill includes an optional [standalone patch helper](../skills/literary-translation-qa/scripts/apply_review_patch.py) and [file format](../skills/literary-translation-qa/references/local-repair.md). It rejects stale inputs, ambiguous or overlapping edits and broken declared token sequences; it does not establish literary correctness. No actionable findings means no extra editor call, while earlier supported and deferred issues remain tracked.

After applying a change, reread the actual result for new errors in grammar, attribution, punctuation, referents, and inline markup.

Recheck substantive edits against the source. Assemble the actual accepted passages in reading order, then read across boundaries and inspect book-level continuity of voices, relationships, names, address, and recurring images. When a glossary decision changes, find and inspect occurrences of that meaning; retranslate only passages whose accepted text needs it.

## 6. Keep book work resumable

For long tasks, use nonoverlapping output responsibilities and one editor responsible for accepted changes. A reviewer should not also silently rewrite the publication artifact.

Keep checkpoints based on actual files, not intentions. Before restarting work, inspect any still-live worker/process and preserve validated completed chunks. Resume the first missing or invalid part. Use the model/provider chosen for the task; do not silently swap in an external translation service.

The [execution record](../skills/literary-translation-craft/references/execution-record.json) distinguishes planned work from completed stages. Record the source and decision versions, actual model roles, references/context read, draft, source review, target editing and post-edit check. `not_run` is preferable to implying a stage happened. A short excerpt can state the same facts without a file.

These are collaboration practices, not an instruction to spawn parallel agents without the user's or host's authorization.

## 7. Release the exact reviewed text

A new edition gets a separate output path, an input/output hash link, and the exact accepted decision set. Technical checks must run against that output. A later stylesheet pass must not reconstruct the book from an older textual edition.

Check reading order, navigation, all internal targets, notes, media, metadata, and meaningful emphasis. Run [verify_epub_edition.py](../skills/epub-translation-production/scripts/verify_epub_edition.py) against the built `.epub` and accepted blocks JSON (`--blocks`), then inspect actual renders at narrow and wide widths and with larger text. Poetic columns require a deliberate adaptation, not a blanket CSS rule.

For a pass limited to existing stylesheets, also use `--css-only --source-epub <approved-translated.epub>`. This compares every other packaged file byte for byte against the approved edition.

## Evidence levels

| Stage | Evidence | What it does not prove |
|---|---|---|
| Delivered | Expected text blocks exist | Meaning or literary quality |
| Read | Assigned review coverage is recorded | Error-free or human-proofread text |
| Adjudicated | Specific reasons and decisions | Correct application of patches |
| Applied | Exact before/after and post-edit reading | Correct final assembly |
| Artifact verified | Target hash and structural reports | Literary quality or reader layout |
| Rendered | Engine, viewport, content and screenshots | Every reading app or TTS voice |
| Reader tested | Named app, settings and observed behavior | Universal reader compatibility |

Finish when the requested scope is closed. Further full passes need a concrete purpose. Report unresolved substantive issues and genuine limitations without presenting technical success as artistic perfection.

See [test findings and adopted changes](TEST_FINDINGS.md) for what the project's experiments do and do not support.
