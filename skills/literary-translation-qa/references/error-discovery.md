# Two-stage semantic and prose-flow error discovery

Use this protocol for `sample` or `full` batch reviews where subtle semantic distortions and translationese friction must be caught without turning stylistic alternatives into rewrites. Short chat excerpts can apply the same checks directly without extra JSON or multi-step overhead.

## Observed failure trade-off

Single-pass audits instructed to report only definite errors can self-censor subtle losses—such as scalar inflation (*a big* rendered as *основную*), dropped physical manner (*kicked in* rendered as *вколачивала*), or "false literariness" that sanitizes live character speech into press-release prose. Conversely, unfiltered single-pass critique floods the editor with preferences. Separating candidate spotting from adjudication preserves recall without sacrificing precision.

## Stage 1: High-recall candidate spotting

Run two focused passes without proposing full rewrites. For every suspect span, record only `block_id`, literal `source_quote`, literal `target_quote`, and a brief hypothesis of the distortion.

### Pass 1A: Source-to-target semantic alignment

Compare each block clause by clause against its source and immediate scene context across six high-miss semantic slots:

1. **Scalar quantifiers and proportions**: *a big / many / most / half / almost / only* — check whether a rough quantity turned into a majority, superlative, or inflated melodramatic object on a bare verb (*started to rebuild* ≠ *восстанавливать мир*).
2. **Verb manner, instrument, and causality**: *kicked / pushed / let / seemed to* — check whether an explicit physical action, means, or deliberate non-intervention was flattened or dropped.
3. **Modality and epistemic stance**: *perhaps / might / must / appeared* — confirm uncertainty was not converted into narrator fact.
4. **Negation and scope**: verify *not*, *hardly*, *without*, and exception clauses govern the same clause element.
5. **Agents, pronouns, and spatial direction**: check subject switching, gender/animacy forced by target grammar, and motion relative to characters.
6. **Plot-bearing recurring labels and formulas**: verify deliberate repetitions and institutional phrasing remain stable by meaning.

### Pass 1B: Target-prose voice, collocation, and reading-flow scan

Read the translation aloud as standalone target-language prose inside the declared register to catch unintended translationese friction:

1. **Broken lexical collocations and contaminated idioms**: *взломать доски* instead of *срывать доски/половицы*, *черно, как в смоле* instead of *черно как смоль*.
2. **False literariness / sanitized sociolect**: spoken occupational slang or urgent dialogue upgraded into textbook terminology (*маршрутизаторы Cisco* / *мгновенные сообщения* in a colloquial call).
3. **Inline dictionary glosses**: translator explanations slipped into narration or dialogue in parentheses or dashes (*— «часов смерти» —*).
4. **Cadence-choking case and pronoun pileups**: stacked genitives or nominalizations (*Запах и вкус были как у… как у…*) and repeated object pronouns where direct verbs read cleanly aloud.

## Stage 2: High-precision adjudication

Evaluate each Stage 1 candidate independently against wider scene context and the author's voice:

- Reject edits targeting intentional authorial roughness, deliberate repetition, or idioms/restructurings that already read naturally in register (`valid_alternative` or `preference`).
- Mark genuinely ambiguous cases `possible_issue` (`defer`) rather than inventing certainty.
- Forward only supported `error` findings—both source-semantic defects and genuine voice/collocation/translationese distortions—with exact unique anchors and editorial reasons to [local repair](local-repair.md) and the optional [patch helper](../scripts/apply_review_patch.py).

## Limits

This workflow structures inspection around failure modes observed during repository development. Autonomous discovery recall on arbitrary unseen books has not been measured in an independent held-out evaluation.
