import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / 'examples' / 'pipeline-demo'
PATCH_CLI = ROOT / 'skills' / 'literary-translation-qa' / 'scripts' / 'apply_review_patch.py'
EPUB_CLI = ROOT / 'skills' / 'epub-translation-production' / 'scripts' / 'verify_epub_edition.py'


def package_blocks_as_epub(blocks: list[dict], output_epub: Path) -> Path:
    paragraphs = '\n'.join(f'<p id="{escape(b["id"])}">{b["target"]}</p>' for b in blocks)
    entries = [
        ('mimetype', b'application/epub+zip', zipfile.ZIP_STORED),
        ('META-INF/container.xml', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<container version="1.0" xmlns="urn:oasis:names:tc:opendocument:xmlns:container">'
            '<rootfiles><rootfile full-path="OEBPS/content.opf" media-type="application/oebps-package+xml"/></rootfiles>'
            '</container>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
        ('OEBPS/content.opf', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<package xmlns="http://www.idpf.org/2007/opf" xmlns:dc="http://purl.org/dc/elements/1.1/" version="3.0" unique-identifier="uid">'
            '<metadata><dc:identifier id="uid">urn:uuid:demo</dc:identifier><dc:title>Demo</dc:title><dc:language>ru</dc:language></metadata>'
            '<manifest>'
            '<item id="nav" href="nav.xhtml" media-type="application/xhtml+xml" properties="nav"/>'
            '<item id="scene" href="scene.xhtml" media-type="application/xhtml+xml"/>'
            '</manifest>'
            '<spine><itemref idref="scene"/></spine>'
            '</package>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
        ('OEBPS/nav.xhtml', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<html xmlns="http://www.w3.org/1999/xhtml" xmlns:epub="http://www.idpf.org/2007/ops">'
            '<head><title>TOC</title></head>'
            '<body><nav epub:type="toc" id="toc"><ol><li><a href="scene.xhtml">Сцена</a></li></ol></nav></body></html>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
        ('OEBPS/scene.xhtml', (
            '<?xml version="1.0" encoding="utf-8"?>'
            '<html xmlns="http://www.w3.org/1999/xhtml">'
            '<head><title>Demo</title></head>'
            f'<body>{paragraphs}</body></html>'
        ).encode('utf8'), zipfile.ZIP_DEFLATED),
    ]
    with zipfile.ZipFile(output_epub, 'w') as zf:
        for name, data, mode in entries:
            zf.writestr(name, data, compress_type=mode)
    return output_epub


class PipelineDemoTests(unittest.TestCase):
    def test_demo_patches_voice_and_verifies_assembled_epub(self):
        draft = json.loads((DEMO / 'draft-blocks.json').read_text(encoding='utf8'))
        original_ops3 = next(b['target'] for b in draft['blocks'] if b['id'] == 'ops-3')

        with tempfile.TemporaryDirectory() as temp:
            tmp = Path(temp)
            corrected_path = tmp / 'corrected.json'
            patch_run = subprocess.run(
                [
                    sys.executable, str(PATCH_CLI),
                    '--input', str(DEMO / 'draft-blocks.json'),
                    '--decisions', str(DEMO / 'review-decisions.json'),
                    '--output', str(corrected_path),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(patch_run.returncode, 0, patch_run.stderr)
            corrected = json.loads(corrected_path.read_text(encoding='utf8'))
            self.assertEqual(len(corrected['application']['changed_blocks']), 4)

            by_id = {b['id']: b['target'] for b in corrected['blocks']}
            self.assertEqual(by_id['ops-3'], original_ops3)
            self.assertIn('<em>Срывайте половицы!</em>', by_id['poe-2'])
            self.assertIn('черно как смоль', by_id['poe-2'])
            self.assertIn('большие «циски»', by_id['ops-1'])
            self.assertNotIn('часов смерти', by_id['poe-1'])
            self.assertNotIn('восстанавливать мир', by_id['ops-2'])

            demo_epub = package_blocks_as_epub(corrected['blocks'], tmp / 'demo.epub')
            report_path = tmp / 'verify-report.json'
            verify_run = subprocess.run(
                [
                    sys.executable, str(EPUB_CLI),
                    '--epub', str(demo_epub),
                    '--expected-lang', 'ru',
                    '--blocks', str(corrected_path),
                    '--report-out', str(report_path),
                ],
                cwd=ROOT,
                capture_output=True,
                text=True,
            )
            self.assertEqual(verify_run.returncode, 0, verify_run.stderr)
            report = json.loads(report_path.read_text(encoding='utf8'))
            self.assertTrue(report['ok'], report['errors'])
            self.assertEqual(report['blocks_verified'], 5)


if __name__ == '__main__':
    unittest.main()
