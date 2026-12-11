import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
SKILL_DIR = ROOT / 'skills' / 'epub-translation-production'
SCRIPT = SKILL_DIR / 'scripts' / 'verify_epub_edition.py'
SPEC = importlib.util.spec_from_file_location('verify_epub_edition', SCRIPT)
VERIFIER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VERIFIER)


def build_epub(path: Path, *, compress_mimetype: bool = False, mimetype_first: bool = True,
               lang: str = 'ru', ch1_body: str | None = None, ch2_body: str | None = None,
               extra_files: dict[str, bytes] | None = None,
               extra_manifest: str = '', css: bytes = b'body { margin: 1em; }\n') -> Path:
    ch1 = ch1_body or (
        '<p><em>Первая</em> строка со <a id="ref1" href="ch2.xhtml#fn1">сноской</a>.</p>'
        '<p>Вторая строка.</p>'
    )
    ch2 = ch2_body or (
        '<p id="fn1">Примечание. <a href="ch1.xhtml#ref1">Назад</a></p>'
        '<p>Финал главы.</p>'
    )
    entries: list[tuple[str, bytes, int]] = [
        ('mimetype', b'application/epub+zip', zipfile.ZIP_DEFLATED if compress_mimetype else zipfile.ZIP_STORED),
        ('META-INF/container.xml', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>'
            '</container>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
        ('OEBPS/content.opf', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/" version="3.0" unique-identifier="uid">'
            f'<metadata><dc:identifier id="uid">urn:uuid:1</dc:identifier><dc:title>Test</dc:title><dc:language>{lang}</dc:language></metadata>'
            '<manifest>'
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
            '<item id="ch1" href="ch1.xhtml" media-type="application/xhtml+xml"/>'
            '<item id="ch2" href="ch2.xhtml" media-type="application/xhtml+xml"/>'
            '<item id="css" href="style.css" media-type="text/css"/>'
            f'{extra_manifest}'
            '</manifest>'
            '<spine><itemref idref="ch1"/><itemref idref="ch2"/></spine>'
            '</package>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
        ('OEBPS/nav.xhtml', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
            '<head><title>TOC</title><link rel="stylesheet" href="style.css"/></head>'
            '<body><nav epub:type="toc" id="toc"><ol><li><a href="ch1.xhtml">Глава 1</a></li></ol></nav></body></html>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
        ('OEBPS/ch1.xhtml', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<html xmlns="http://www.w3.org/1999/xhtml">'
            '<head><title>1</title><link rel="stylesheet" href="style.css"/></head>'
            f'<body>{ch1}</body></html>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
        ('OEBPS/ch2.xhtml', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<html xmlns="http://www.w3.org/1999/xhtml">'
            '<head><title>2</title><link rel="stylesheet" href="style.css"/></head>'
            f'<body>{ch2}</body></html>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
        ('OEBPS/style.css', css, zipfile.ZIP_DEFLATED),
    ]
    if extra_files:
        for name, data in extra_files.items():
            entries.append((name, data, zipfile.ZIP_DEFLATED))
    if not mimetype_first:
        entries = [entries[1], entries[0], *entries[2:]]
    with zipfile.ZipFile(path, 'w') as zf:
        for name, data, mode in entries:
            zf.writestr(name, data, compress_type=mode)
    return path


class EpubEditionVerifierTests(unittest.TestCase):
    def test_valid_epub_passes_language_links_and_block_order(self):
        with tempfile.TemporaryDirectory() as temp:
            epub = build_epub(Path(temp) / 'edition.epub', lang='ru-RU')
            blocks = {
                'blocks': [
                    {'id': 'b1', 'target': '<em>Первая</em> строка со сноской.'},
                    {'id': 'b2', 'target': 'Вторая строка.'},
                    {'id': 'b3', 'target': 'Финал главы.'},
                ]
            }
            report = VERIFIER.verify_epub(epub, expected_lang='ru', blocks_pack=blocks)
            self.assertTrue(report['ok'], report['errors'])
            self.assertEqual(report['blocks_verified'], 3)
            self.assertGreaterEqual(report['internal_links_checked'], 6)
            self.assertFalse(report['epubcheck_run'])
            self.assertFalse(report['visual_render_verified'])
            self.assertFalse(report['reader_tts_verified'])
            self.assertFalse(report['literary_quality_verified'])

    def test_compressed_or_misplaced_mimetype_fails(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            compressed = build_epub(tmp / 'compressed.epub', compress_mimetype=True)
            reordered = build_epub(tmp / 'reordered.epub', mimetype_first=False)
            r1 = VERIFIER.verify_epub(compressed)
            r2 = VERIFIER.verify_epub(reordered)
            self.assertFalse(r1['ok'])
            self.assertTrue(any('ZIP_STORED' in e for e in r1['errors']))
            self.assertFalse(r2['ok'])
            self.assertTrue(any('First ZIP entry' in e for e in r2['errors']))

    def test_broken_fragment_missing_file_and_unmanifested_resource_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            bad_frag = build_epub(tmp / 'frag.epub', ch1_body='<p><a href="ch2.xhtml#missing">x</a></p>')
            bad_target = build_epub(tmp / 'target.epub', ch1_body='<p><img src="missing.png" alt="x"/></p>')
            unmanifested = build_epub(
                tmp / 'unmanifested.epub',
                ch1_body='<p><img src="secret.png" alt="cover"/></p>',
                extra_files={'OEBPS/secret.png': b'png'},
            )
            self.assertFalse(VERIFIER.verify_epub(bad_frag)['ok'])
            self.assertTrue(any('Broken fragment #missing' in e for e in VERIFIER.verify_epub(bad_frag)['errors']))
            self.assertTrue(any('Missing link target' in e for e in VERIFIER.verify_epub(bad_target)['errors']))
            self.assertTrue(any('Unmanifested internal target' in e for e in VERIFIER.verify_epub(unmanifested)['errors']))

    def test_empty_emphasis_and_empty_visible_link_fail(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            empty_em = build_epub(tmp / 'em.epub', ch1_body='<p><em>   </em>Текст</p>')
            empty_a = build_epub(tmp / 'link.epub', ch1_body='<p><a href="ch2.xhtml#fn1">  </a>Текст</p>')
            r_em = VERIFIER.verify_epub(empty_em)
            r_a = VERIFIER.verify_epub(empty_a)
            self.assertFalse(r_em['ok'])
            self.assertTrue(any('Empty emphasis' in e for e in r_em['errors']))
            self.assertFalse(r_a['ok'])
            self.assertTrue(any('Empty visible link' in e for e in r_a['errors']))

    def test_block_missing_out_of_order_and_merged_allowlist(self):
        with tempfile.TemporaryDirectory() as temp:
            epub = build_epub(Path(temp) / 'edition.epub')
            swapped = {'blocks': [{'id': 'b2', 'target': 'Вторая строка.'}, {'id': 'b1', 'target': 'Первая строка со сноской.'}]}
            r_swap = VERIFIER.verify_epub(epub, blocks_pack=swapped)
            self.assertFalse(r_swap['ok'])
            self.assertTrue(any('out of spine reading order' in e for e in r_swap['errors']))

            missing = {'blocks': [{'id': 'b1', 'target': 'Отсутствующий абзац.'}]}
            r_miss = VERIFIER.verify_epub(epub, blocks_pack=missing)
            self.assertFalse(r_miss['ok'])
            self.assertTrue(any('missing from spine' in e for e in r_miss['errors']))

            merged = {
                'blocks': [
                    {'id': 'b1', 'target': 'Первая строка со сноской.'},
                    {'id': 'b-merged', 'target': 'Устаревший черновой блок.'},
                    {'id': 'b3', 'target': 'Финал главы.'},
                ],
                'merged_or_split_ids': ['b-merged'],
            }
            r_merged = VERIFIER.verify_epub(epub, blocks_pack=merged)
            self.assertTrue(r_merged['ok'], r_merged['errors'])
            self.assertEqual(r_merged['blocks_verified'], 2)

    def test_css_only_cli_accepts_stylesheet_and_rejects_extra_text(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            first = '<p><em>Первая</em> строка со <a id="ref1" href="ch2.xhtml#fn1">сноской</a>.</p>'
            last = '<p>Вторая строка.</p>'
            baseline = build_epub(tmp / 'approved.epub', ch1_body=first + last)
            updated = b'body { margin: 2em; }\n'
            styled = build_epub(tmp / 'styled.epub', ch1_body=first + last, css=updated)
            added_text = build_epub(
                tmp / 'added-text.epub', ch1_body=first + '<p>Старый черновик.</p>' + last,
                css=updated,
            )
            blocks_path = tmp / 'blocks.json'
            blocks = {
                'blocks': [
                    {'id': 'first', 'target': 'Первая строка со сноской.'},
                    {'id': 'last', 'target': 'Вторая строка.'},
                ]
            }
            blocks_path.write_text(json.dumps(blocks, ensure_ascii=False), encoding='utf8')

            for epub, expected_code in ((styled, 0), (added_text, 1)):
                with self.subTest(epub=epub.name):
                    done = subprocess.run(
                        [sys.executable, str(SCRIPT), '--epub', str(epub), '--blocks', str(blocks_path),
                         '--source-epub', str(baseline), '--css-only'],
                        capture_output=True, encoding='utf8',
                    )
                    self.assertEqual(done.returncode, expected_code, done.stderr)
                    report = json.loads(done.stdout)
                    self.assertEqual(report['blocks_verified'], 2)
                    self.assertEqual(report['css_only_verified'], expected_code == 0)
                    if expected_code:
                        self.assertIn('CSS-only update changed OEBPS/ch1.xhtml', report['errors'])

    def test_css_only_requires_baseline_and_preserves_file_set(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            baseline = build_epub(tmp / 'approved.epub', extra_files={'OEBPS/old.css': b''})
            candidate = build_epub(tmp / 'styled.epub', extra_files={'OEBPS/new.css': b''})

            missing_baseline = VERIFIER.verify_epub(candidate, css_only=True)
            self.assertFalse(missing_baseline['ok'])
            self.assertIn('--css-only requires --source-epub', missing_baseline['errors'])

            changed_files = VERIFIER.verify_epub(candidate, source_epub=baseline, css_only=True)
            self.assertFalse(changed_files['ok'])
            self.assertIn('CSS-only update removed OEBPS/old.css', changed_files['errors'])
            self.assertIn('CSS-only update added OEBPS/new.css', changed_files['errors'])

    def test_css_only_rejects_baseline_changed_after_comparison(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            baseline = build_epub(tmp / 'approved.epub')
            candidate = build_epub(tmp / 'styled.epub', css=b'body { margin: 2em; }\n')
            compare = VERIFIER._check_css_only

            def compare_then_replace(source_epub, archive, manifest, errors):
                compare(source_epub, archive, manifest, errors)
                build_epub(source_epub, css=b'body { margin: 3em; }\n')

            with patch.object(VERIFIER, '_check_css_only', side_effect=compare_then_replace):
                report = VERIFIER.verify_epub(candidate, source_epub=baseline, css_only=True)
            self.assertFalse(report['ok'])
            self.assertFalse(report['css_only_verified'])
            self.assertIn(f'EPUB changed during CSS-only verification: {baseline}', report['errors'])

    def test_source_epub_protection_and_standalone_cli_no_overwrite(self):
        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            copied_skill = tmp / 'epub-translation-production'
            shutil.copytree(SKILL_DIR, copied_skill)
            standalone_script = copied_skill / 'scripts' / 'verify_epub_edition.py'

            src_epub = build_epub(tmp / 'source.epub', lang='en')
            same_bytes = tmp / 'copy.epub'
            shutil.copyfile(src_epub, same_bytes)
            new_epub = build_epub(tmp / 'translated.epub', lang='ru')
            blocks_file = tmp / 'blocks.json'
            blocks_file.write_text(json.dumps({'blocks': [{'id': 'b1', 'target': 'Вторая строка.'}]}, ensure_ascii=False), encoding='utf8')
            report_file = tmp / 'report.json'

            r_same_path = VERIFIER.verify_epub(src_epub, source_epub=src_epub)
            self.assertFalse(r_same_path['ok'])
            self.assertTrue(any('must differ' in e for e in r_same_path['errors']))

            r_same_bytes = VERIFIER.verify_epub(same_bytes, source_epub=src_epub)
            self.assertFalse(r_same_bytes['ok'])
            self.assertTrue(any('match source EPUB unchanged' in e for e in r_same_bytes['errors']))

            cmd = [
                sys.executable, str(standalone_script),
                '--epub', str(new_epub),
                '--source-epub', str(src_epub),
                '--expected-lang', 'ru',
                '--blocks', str(blocks_file),
                '--report-out', str(report_file),
            ]
            done = subprocess.run(cmd, cwd=copied_skill, capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            written = json.loads(report_file.read_text(encoding='utf8'))
            self.assertTrue(written['ok'])
            self.assertEqual(written['blocks_verified'], 1)

            repeat = subprocess.run(cmd, cwd=copied_skill, capture_output=True, text=True)
            self.assertNotEqual(repeat.returncode, 0)
            self.assertEqual(json.loads(report_file.read_text(encoding='utf8')), written)


if __name__ == '__main__':
    unittest.main()
