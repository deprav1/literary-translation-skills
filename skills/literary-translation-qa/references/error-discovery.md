# Two-stage semantic error discovery

Use this protocol for `sample` or `full` batch reviews where subtle semantic distortions must be caught without turning stylistic alternatives into rewrites. Short chat excerpts can apply the same checks directly without extra JSON or multi-step overhead.

## Observed failure trade-off

Single-pass audits instructed to report only definite errors can self-censor subtle losses—such as scalar inflation (*a big* rendered as *основную*) or dropped physical manner (*kicked in* rendered as *вколачивала*). Conversely, unfiltered single-pass critique floods the editor with valid alternatives and preferences. Separating candidate spotting from adjudication preserves recall without sacrificing precision.

## Stage 1: High-recall candidate spotting

Compare each block clause by clause against its source and immediate scene context without proposing full rewrites. Inspect six high-miss semantic slots:

1. **Scalar quantifiers and proportions**: *a big / many / most / half / almost / only* — check whether a rough quantity turned into a majority, superlative, or absolute.
2. **Verb manner, instrument, and causality**: *kicked / pushed / let / seemed to* — check whether an explicit physical action, means, or deliberate non-intervention was flattened or dropped.
3. **Modality and epistemic stance**: *perhaps / might / must / appeared* — confirm uncertainty was not converted into narrator fact.
4. **Negation and scope**: verify *not*, *hardly*, *without*, and exception clauses govern the same clause element.
5. **Agents, pronouns, and spatial direction**: check subject switching, gender/animacy forced by target grammar, and motion relative to characters.
6. **Plot-bearing recurring labels and formulas**: verify deliberate repetitions and institutional phrasing remain stable by meaning.

For every suspect span, record only `block_id`, literal `source_quote`, literal `target_quote`, and a brief hypothesis of the distortion.

## Stage 2: High-precision adjudication

Evaluate each Stage 1 candidate independently against wider scene context and natural target-language syntax:

- Reject idioms, metaphors, or syntactic restructurings that preserve the source's scene function (`valid_alternative` or `preference`).
- Mark genuinely ambiguous cases `possible_issue` (`defer`) rather than inventing certainty.
- Forward only supported `error` findings—with exact unique anchors and editorial reasons—to [local repair](local-repair.md) and the optional [patch helper](../scripts/apply_review_patch.py).

## Limits

This workflow structures inspection around failure modes observed during repository development. Autonomous discovery recall on arbitrary unseen books has not been measured in an independent held-out evaluation.
