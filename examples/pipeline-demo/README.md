# End-to-End Pipeline Demo (Voice, Local Repair, EPUB Verification)

This runnable `sample` showcase walks through the full workflow on five short blocks: two public-domain excerpts from Edgar Allan Poe's *The Tell-Tale Heart* (`poe-1`, `poe-2`) and three original synthetic blocks written for this repository (`ops-1`–`ops-3`, MIT).

## 1. Brief and failure modes targeted

See [brief.md](brief.md). The starting draft in [draft-blocks.json](draft-blocks.json) demonstrates five real failure patterns that surface even in grammatically valid Russian:

1. **Inline dictionary gloss in fiction** (`poe-1`): `— «часов смерти» —` inserted inside first-person narration.
2. **Contaminated idiom and broken collocation** (`poe-2`): `черно, как в смоле` and `<em>Взломайте доски!</em>` instead of `черно как смоль` and `<em>Срывайте половицы!</em>`.
3. **False literariness / sanitized sociolect** (`ops-1`): urgent 2 AM engineer speech flattened into `маршрутизаторы Cisco` and `компонент мгновенных сообщений`.
4. **Heavy genitive chain + invented grandiose object** (`ops-2`): `Запах и вкус воздуха были как у…`, `восстанавливать мир`, and pleonastic `снова начали с нуля`.
5. **Untouched clean block** (`ops-3`): sound prose kept literally unchanged when a reviewer proposes a stylistic `preference`.

## 2. Two-stage discovery and adjudicated decisions

Using [error-discovery.md](../../skills/literary-translation-qa/references/error-discovery.md) and [russian-editing.md](../../skills/literary-translation-craft/references/russian-editing.md), nine findings are accepted as `error` and one stylistic suggestion on `ops-3` is rejected in [review-decisions.json](review-decisions.json) (bound to `draft-blocks.json` via `input_sha256`).

## 3. Apply patches deterministically

Run [apply_review_patch.py](../../skills/literary-translation-qa/scripts/apply_review_patch.py) to apply only accepted `error` spans into a temporary output outside the repository:

```sh
python skills/literary-translation-qa/scripts/apply_review_patch.py \
  --input examples/pipeline-demo/draft-blocks.json \
  --decisions examples/pipeline-demo/review-decisions.json \
  --output /tmp/demo-corrected.json
```

This modifies four blocks (`poe-1`, `poe-2`, `ops-1`, `ops-2`), preserves `<em>...</em>` in `poe-2`, leaves `ops-3` untouched, and records `post_apply_read: false` until the full revised passage is reread aloud.

## 4. Verify the assembled EPUB mechanically

Once your EPUB builder packages `/tmp/demo-corrected.json` into `/tmp/demo.epub`, verify OCF packaging, XML IDs, language metadata, and ordered block correspondence with [verify_epub_edition.py](../../skills/epub-translation-production/scripts/verify_epub_edition.py):

```sh
python skills/epub-translation-production/scripts/verify_epub_edition.py \
  --epub /tmp/demo.epub \
  --expected-lang ru \
  --blocks /tmp/demo-corrected.json \
  --report-out /tmp/demo-verify.json
```

Automated tests execute this entire pipeline end-to-end inside a temporary directory (`python -m unittest tests/test_pipeline_demo.py -v`).
