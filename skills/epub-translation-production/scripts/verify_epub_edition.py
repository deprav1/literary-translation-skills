"""Verify translated EPUB structure, links and block correspondence; never proves literary quality."""
from __future__ import annotations

import argparse
import hashlib
import json
import posixpath
import sys
import xml.etree.ElementTree as ET
import zipfile
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

DC_LANG = '{http://purl.org/dc/elements/1.1/}language'
XML_ID = '{http://www.w3.org/XML/1998/namespace}id'
XLINK_HREF = '{http://www.w3.org/1999/xlink}href'
XHTML_TYPES = {'application/xhtml+xml', 'text/html'}
XML_TYPES = XHTML_TYPES | {'application/x-dtbncx+xml', 'image/svg+xml'}
XHTML_SUFFIXES = {'.xhtml', '.html', '.htm'}
XML_SUFFIXES = XHTML_SUFFIXES | {'.ncx', '.svg'}
BLOCK_TAGS = {'p', 'div', 'br', 'li', 'blockquote', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'section', 'article', 'tr', 'td', 'th', 'dt', 'dd'}


class _TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs) -> None:
        if tag.lower() in BLOCK_TAGS:
            self.parts.append(' ')

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() in BLOCK_TAGS:
            self.parts.append(' ')

    def handle_data(self, data: str) -> None:
        self.parts.append(data)


def _plain_text(fragment: str) -> str:
    parser = _TextExtractor()
    parser.feed(fragment)
    parser.close()
    return ' '.join(''.join(parser.parts).split())


def _element_text(root: ET.Element) -> str:
    parts: list[str] = []

    def walk(node: ET.Element) -> None:
        is_block = _localname(node.tag) in BLOCK_TAGS
        if is_block:
            parts.append(' ')
        if node.text:
            parts.append(node.text)
        for child in node:
            walk(child)
            if child.tail:
                parts.append(child.tail)
        if is_block:
            parts.append(' ')

    walk(root)
    return ' '.join(''.join(parts).split())


def _localname(tag: str) -> str:
    return tag.rsplit('}', 1)[-1].lower()


def _file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def _resolve_archive_path(base_file: str, raw_path: str) -> str | None:
    if not raw_path or raw_path.startswith('/'):
        return None
    base_dir = posixpath.dirname(base_file)
    joined = posixpath.join(base_dir, raw_path) if base_dir else raw_path
    normalized = posixpath.normpath(joined)
    if normalized in {'', '.', '..'} or normalized.startswith('../') or normalized.startswith('/'):
        return None
    return normalized


def _collect_ids(root: ET.Element, path: str, errors: list[str]) -> set[str]:
    seen: set[str] = set()
    for elem in root.iter():
        for val in {elem.get('id'), elem.get(XML_ID)}:
            if val is None or val == '':
                continue
            if val in seen:
                errors.append(f'Duplicate id {val!r} in {path}')
            else:
                seen.add(val)
    return seen


def _check_blocks(blocks_pack: dict, spine_text: str, errors: list[str]) -> int:
    if not isinstance(blocks_pack, dict) or not isinstance(blocks_pack.get('blocks'), list):
        errors.append('Blocks payload must be an object with a blocks array')
        return 0
    raw_skip = blocks_pack.get('merged_or_split_ids', [])
    if not isinstance(raw_skip, list) or not all(isinstance(x, str) for x in raw_skip):
        errors.append('merged_or_split_ids must be an array of strings')
        return 0
    allow_skip = set(raw_skip)
    seen_ids: set[str] = set()
    cursor = 0
    verified = 0
    for idx, block in enumerate(blocks_pack['blocks']):
        if not isinstance(block, dict) or not isinstance(block.get('id'), str) or not block['id']:
            errors.append(f'Invalid block ID at index {idx}')
            continue
        bid = block['id']
        if bid in seen_ids:
            errors.append(f'Duplicate block ID: {bid}')
            continue
        seen_ids.add(bid)
        target = block.get('target')
        if not isinstance(target, str):
            errors.append(f'Expected string target for block {bid}')
            continue
        if bid in allow_skip:
            continue
        needle = _plain_text(target)
        if not needle:
            errors.append(f'Empty normalized target text for block {bid}')
            continue
        pos = spine_text.find(needle, cursor)
        if pos == -1:
            if spine_text.find(needle) != -1:
                errors.append(f'Block {bid} appears out of spine reading order')
            else:
                errors.append(f'Block {bid} text missing from spine XHTML')
            continue
        cursor = pos + len(needle)
        verified += 1
    return verified


def _check_css_only(
    source_epub: Path,
    candidate: zipfile.ZipFile,
    manifest: dict[str, dict],
    errors: list[str],
) -> None:
    stylesheets = {
        item['path'] for item in manifest.values()
        if item['media_type'] == 'text/css' and (item['path'] or '').lower().endswith('.css')
    }
    try:
        with zipfile.ZipFile(source_epub, 'r') as source:
            source_names = source.namelist()
            if len(set(source_names)) != len(source_names):
                errors.append('Duplicate ZIP entry in CSS-only baseline EPUB')
                return
            before = {info.filename for info in source.infolist() if not info.is_dir()}
            after = {info.filename for info in candidate.infolist() if not info.is_dir()}
            for path in sorted(before - after):
                errors.append(f'CSS-only update removed {path}')
            for path in sorted(after - before):
                errors.append(f'CSS-only update added {path}')
            for path in sorted(before & after):
                if source.read(path) != candidate.read(path) and path not in stylesheets:
                    errors.append(f'CSS-only update changed {path}')
    except (zipfile.BadZipFile, OSError, RuntimeError) as exc:
        errors.append(f'Failed comparing CSS-only update with baseline EPUB: {exc}')


def verify_epub(
    epub_path: Path,
    *,
    source_epub: Path | None = None,
    expected_lang: str | None = None,
    blocks_pack: dict | None = None,
    css_only: bool = False,
) -> dict:
    """Verify the EPUB, with optional block and stylesheet-only comparisons."""
    errors: list[str] = []
    epub_sha256: str | None = None
    source_sha256: str | None = None
    language: str | None = None
    manifest_items = 0
    spine_items = 0
    links_checked = 0
    blocks_verified = 0

    if not epub_path.is_file():
        errors.append(f'EPUB file not found: {epub_path}')
    else:
        epub_sha256 = _file_sha256(epub_path)

    if source_epub is not None:
        if not source_epub.is_file():
            errors.append(f'Source EPUB file not found: {source_epub}')
        else:
            source_sha256 = _file_sha256(source_epub)
            if epub_path.resolve() == source_epub.resolve():
                errors.append('Output EPUB path must differ from source EPUB')
            elif epub_sha256 is not None and epub_sha256 == source_sha256:
                errors.append('Output EPUB bytes match source EPUB unchanged')
    elif css_only:
        errors.append('--css-only requires --source-epub')

    if epub_sha256 is not None:
        if not zipfile.is_zipfile(epub_path):
            errors.append('File is not a valid ZIP archive')
        else:
            try:
                with zipfile.ZipFile(epub_path, 'r') as zf:
                    bad_member = zf.testzip()
                    if bad_member is not None:
                        errors.append(f'Corrupted ZIP entry (CRC mismatch): {bad_member}')
                    infos = zf.infolist()
                    archive_names: set[str] = set()
                    for info in infos:
                        if info.filename in archive_names:
                            errors.append(f'Duplicate ZIP entry: {info.filename}')
                        archive_names.add(info.filename)
                    if not infos:
                        errors.append('EPUB ZIP archive is empty')
                    else:
                        first = infos[0]
                        if first.filename != 'mimetype':
                            errors.append('First ZIP entry must be mimetype')
                        if first.compress_type != zipfile.ZIP_STORED:
                            errors.append('mimetype entry must use ZIP_STORED (uncompressed)')
                        if first.extra:
                            errors.append('mimetype entry must have empty extra header')
                    if 'mimetype' in archive_names and zf.read('mimetype') != b'application/epub+zip':
                        errors.append('mimetype content must be application/epub+zip')

                    opf_path = _locate_opf(zf, archive_names, errors)
                    if opf_path is not None:
                        lang, manifest, spine_idrefs = _parse_opf(zf, opf_path, archive_names, expected_lang, errors)
                        language = lang
                        manifest_items = len(manifest)
                        spine_items = len(spine_idrefs)
                        parsed_docs, doc_ids = _parse_xml_items(zf, manifest, archive_names, errors)
                        links_checked = _check_xhtml_items(manifest, parsed_docs, doc_ids, archive_names, errors)
                        if css_only and source_epub is not None and source_sha256 is not None:
                            _check_css_only(source_epub, zf, manifest, errors)
                        if blocks_pack is not None:
                            spine_parts = []
                            for idref in spine_idrefs:
                                item = manifest.get(idref)
                                if not item or item['path'] not in parsed_docs:
                                    continue
                                root = parsed_docs[item['path']]
                                body = next((el for el in root.iter() if _localname(el.tag) == 'body'), root)
                                text = _element_text(body)
                                if text:
                                    spine_parts.append(text)
                            blocks_verified = _check_blocks(blocks_pack, ' '.join(spine_parts), errors)
            except (zipfile.BadZipFile, OSError) as exc:
                errors.append(f'Failed reading EPUB archive: {exc}')

    if css_only and not errors and source_epub is not None:
        for path, initial_hash in ((epub_path, epub_sha256), (source_epub, source_sha256)):
            try:
                if _file_sha256(path) != initial_hash:
                    errors.append(f'EPUB changed during CSS-only verification: {path}')
            except OSError as exc:
                errors.append(f'Failed rechecking EPUB after CSS-only verification: {exc}')

    return {
        'ok': not errors,
        'epub_sha256': epub_sha256,
        'source_epub_sha256': source_sha256,
        'language': language,
        'manifest_items': manifest_items,
        'spine_items': spine_items,
        'internal_links_checked': links_checked,
        'blocks_verified': blocks_verified,
        'css_only_verified': css_only and not errors,
        'errors': errors,
        'epubcheck_run': False,
        'visual_render_verified': False,
        'reader_tts_verified': False,
        'literary_quality_verified': False,
    }


def _locate_opf(zf: zipfile.ZipFile, archive_names: set[str], errors: list[str]) -> str | None:
    if 'META-INF/container.xml' not in archive_names:
        errors.append('Missing META-INF/container.xml')
        return None
    try:
        container = ET.fromstring(zf.read('META-INF/container.xml'))
    except ET.ParseError as exc:
        errors.append(f'Invalid XML in META-INF/container.xml: {exc}')
        return None
    rootfiles = [el for el in container.iter() if _localname(el.tag) == 'rootfile']
    if not rootfiles:
        errors.append('No rootfile declared in META-INF/container.xml')
        return None
    raw_path = (rootfiles[0].get('full-path') or '').strip()
    opf_path = _resolve_archive_path('', unquote(raw_path))
    if not opf_path or opf_path not in archive_names:
        errors.append(f'Declared OPF rootfile missing or invalid: {raw_path!r}')
        return None
    return opf_path


def _parse_opf(
    zf: zipfile.ZipFile,
    opf_path: str,
    archive_names: set[str],
    expected_lang: str | None,
    errors: list[str],
) -> tuple[str | None, dict[str, dict], list[str]]:
    try:
        opf = ET.fromstring(zf.read(opf_path))
    except ET.ParseError as exc:
        errors.append(f'Invalid XML in OPF {opf_path}: {exc}')
        return None, {}, []
    langs = [el.text.strip() for el in opf.iter(DC_LANG) if el.text and el.text.strip()]
    language = langs[0] if langs else None
    if not langs:
        errors.append('Missing dc:language in OPF metadata')
    elif expected_lang:
        want = expected_lang.strip().lower().split('-')[0]
        if not any(lang.lower().split('-')[0] == want for lang in langs):
            errors.append(f'Expected dc:language {expected_lang!r}, found {langs}')

    manifest_el = next((el for el in opf.iter() if _localname(el.tag) == 'manifest'), None)
    spine_el = next((el for el in opf.iter() if _localname(el.tag) == 'spine'), None)
    manifest: dict[str, dict] = {}
    if manifest_el is None:
        errors.append('Missing OPF manifest')
    else:
        for item in manifest_el:
            if _localname(item.tag) != 'item':
                continue
            iid = (item.get('id') or '').strip()
            raw_href = (item.get('href') or '').strip()
            if not iid or iid in manifest:
                errors.append(f'Missing or duplicate manifest item id: {iid!r}')
                continue
            parsed = urlsplit(raw_href)
            if parsed.scheme or parsed.netloc:
                path = None
            else:
                path = _resolve_archive_path(opf_path, unquote(parsed.path))
                if not path or path not in archive_names:
                    errors.append(f'Manifest item {iid} missing from archive: {raw_href!r}')
            manifest[iid] = {
                'path': path,
                'media_type': (item.get('media-type') or '').strip().lower(),
                'properties': (item.get('properties') or '').split(),
            }

    spine_idrefs: list[str] = []
    if spine_el is None:
        errors.append('Missing OPF spine')
    else:
        for ref in spine_el:
            if _localname(ref.tag) != 'itemref':
                continue
            idref = (ref.get('idref') or '').strip()
            if not idref or idref not in manifest:
                errors.append(f'Spine itemref references unknown manifest id: {idref!r}')
            else:
                spine_idrefs.append(idref)
        if not spine_idrefs:
            errors.append('OPF spine contains no itemrefs')
        toc_id = (spine_el.get('toc') or '').strip()
        has_nav = any('nav' in info['properties'] for info in manifest.values())
        if toc_id and toc_id not in manifest:
            errors.append(f'Spine toc references unknown manifest id: {toc_id!r}')
            toc_id = ''
        if not has_nav and not toc_id:
            errors.append('Missing navigation document (manifest nav property or spine toc)')
    return language, manifest, spine_idrefs


def _parse_xml_items(
    zf: zipfile.ZipFile,
    manifest: dict[str, dict],
    archive_names: set[str],
    errors: list[str],
) -> tuple[dict[str, ET.Element], dict[str, set[str]]]:
    parsed_docs: dict[str, ET.Element] = {}
    doc_ids: dict[str, set[str]] = {}
    for info in manifest.values():
        path = info['path']
        if not path or path not in archive_names or path in parsed_docs:
            continue
        suffix = posixpath.splitext(path)[1].lower()
        if info['media_type'] in XML_TYPES or suffix in XML_SUFFIXES:
            try:
                root = ET.fromstring(zf.read(path))
            except ET.ParseError as exc:
                errors.append(f'Invalid XML in {path}: {exc}')
                continue
            parsed_docs[path] = root
            doc_ids[path] = _collect_ids(root, path, errors)
    return parsed_docs, doc_ids


def _check_xhtml_items(
    manifest: dict[str, dict],
    parsed_docs: dict[str, ET.Element],
    doc_ids: dict[str, set[str]],
    archive_names: set[str],
    errors: list[str],
) -> int:
    manifest_paths = {info['path'] for info in manifest.values() if info['path']}
    links_checked = 0
    seen_paths: set[str] = set()
    for info in manifest.values():
        path = info['path']
        if not path or path in seen_paths or path not in parsed_docs:
            continue
        suffix = posixpath.splitext(path)[1].lower()
        if info['media_type'] not in XHTML_TYPES and suffix not in XHTML_SUFFIXES:
            continue
        seen_paths.add(path)
        root = parsed_docs[path]
        for elem in root.iter():
            tag = _localname(elem.tag)
            if tag in {'em', 'i', 'strong', 'b'} and ''.join(elem.itertext()).strip() == '' and len(list(elem)) == 0:
                errors.append(f'Empty emphasis element <{tag}> in {path}')
            if tag == 'a' and elem.get('href') is not None and ''.join(elem.itertext()).strip() == '':
                has_alt = any(
                    _localname(sub.tag) in {'img', 'svg'} and bool((sub.get('alt') or sub.get('aria-label') or '').strip())
                    for sub in elem.iter()
                )
                if not has_alt:
                    errors.append(f'Empty visible link in {path}: {elem.get("href")!r}')
            for attr in ('href', 'src', XLINK_HREF):
                raw = elem.get(attr)
                if raw is None:
                    continue
                val = raw.strip()
                if not val:
                    errors.append(f'Empty {attr} attribute in {path}')
                    continue
                parsed = urlsplit(val)
                if parsed.scheme or parsed.netloc:
                    continue
                links_checked += 1
                target = path if parsed.path == '' else _resolve_archive_path(path, unquote(parsed.path))
                if not target or target not in archive_names:
                    errors.append(f'Missing link target {val!r} in {path}')
                    continue
                if target not in manifest_paths and not target.startswith('META-INF/'):
                    errors.append(f'Unmanifested internal target {target} referenced from {path}')
                if parsed.fragment:
                    frag = unquote(parsed.fragment)
                    if target in doc_ids and frag not in doc_ids[target]:
                        errors.append(f'Broken fragment #{frag} in {target} (referenced from {path})')
    return links_checked


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--epub', type=Path, required=True)
    parser.add_argument('--source-epub', type=Path)
    parser.add_argument('--css-only', action='store_true',
                        help='allow changes only to existing manifest stylesheets in --source-epub')
    parser.add_argument('--expected-lang')
    parser.add_argument('--blocks', type=Path)
    parser.add_argument('--report-out', type=Path)
    args = parser.parse_args()
    blocks_pack = None
    try:
        if args.report_out is not None:
            protected = {p.resolve() for p in (args.epub, args.source_epub, args.blocks) if p is not None}
            if args.report_out.resolve() in protected:
                raise ValueError('Report output must be a separate file')
        if args.blocks is not None:
            blocks_pack = json.loads(args.blocks.read_text(encoding='utf-8-sig'))
        report = verify_epub(
            args.epub,
            source_epub=args.source_epub,
            expected_lang=args.expected_lang,
            blocks_pack=blocks_pack,
            css_only=args.css_only,
        )
        encoded = (json.dumps(report, ensure_ascii=False, indent=2) + '\n').encode('utf8')
        if args.report_out is not None:
            with args.report_out.open('xb') as stream:
                stream.write(encoded)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
