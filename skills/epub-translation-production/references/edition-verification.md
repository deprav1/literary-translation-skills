# Verify an EPUB edition mechanically

Use this helper to verify OCF packaging, XML structure, internal links, and source/target edition separation before release or external validation. Mechanical checks do not replace EPUBCheck, visual inspection, TTS testing, or bilingual editing.

## Standalone usage

Python 3.10+; standard library only. It requires no external packages, network access, or repository files, and never modifies the EPUB.

Run from the skill directory:

```sh
python scripts/verify_epub_edition.py \
  --epub build/edition-v2.epub \
  --source-epub inputs/source.epub \
  --expected-lang ru \
  --blocks accepted-blocks.json \
  --report-out build/edition-v2-verify.json
```

Optional flags:

- `--source-epub`: verifies that the candidate edition has a distinct path and distinct SHA-256 bytes from the input or prior release.
- `--css-only`: pair with `--source-epub` and point it at the approved translated edition. The set of files and the uncompressed bytes of each file must match the baseline, except for existing `.css` files declared as `text/css` in the manifest. ZIP compression, timestamps, and directory entries may differ. The verifier rechecks both archive hashes before reporting `css_only_verified`.
- `--expected-lang`: checks that `<dc:language>` in the OPF matches the expected primary language subtag (for example, `ru` matches `ru` or `ru-RU`).
- `--blocks`: checks accepted JSON blocks (`{"blocks": [{"id": "...", "target": "..."}]}`) in reading order against the EPUB spine text, stripping inline HTML tags when matching visible prose. Add `"merged_or_split_ids": ["..."]` when intentional merging or splitting makes an individual block string unmatched.
- `--report-out`: writes a JSON report to a brand-new file and refuses to overwrite an existing report or input artifact.

## What it catches

- Missing, compressed, out-of-order, or extra-padded `mimetype`, or invalid ZIP CRC entries.
- Missing `META-INF/container.xml`, malformed OPF/XHTML/NCX/SVG XML, duplicate IDs, or missing navigation.
- Broken local `href`/`src` paths, unmanifested internal resources, missing `#fragment` anchors, empty visible `<a>` links, and empty inline emphasis (`<em>`, `<i>`, `<strong>`, `<b>`).
- Missing or reordered accepted blocks relative to the OPF spine.

## What it does not prove

The JSON report leaves `epubcheck_run`, `visual_render_verified`, `reader_tts_verified`, and `literary_quality_verified` as `false`. Record [release-record.json](release-record.json) separately with actual EPUBCheck output, screenshots across viewports, named reader/TTS observations, and editorial verification.

After a CSS-only update, inspect actual renders for text hidden or added by CSS and for changes to reading layout.
