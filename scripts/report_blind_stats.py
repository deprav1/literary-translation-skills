"""Compare blind-test reader vote aggregates with frozen model evaluations offline."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'site'
BACKEND = ROOT / 'backend'
METHODS = ('skilled', 'published', 'baseline', 'reviewed')
EVAL_METHODS = ('baseline', 'skilled', 'reviewed')
EVAL_FILES = (
    SITE / 'research' / 'fresh-v5' / 'evaluation' / 'output.json',
    SITE / 'research' / 'fresh-modern-20261030' / 'evaluation' / 'output.json',
)


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding='utf8'))


def _load_catalog() -> dict[str, dict[str, dict[str, str]]]:
    raw = (BACKEND / 'catalog.js').read_text(encoding='utf8')
    return json.loads(raw.split('export const DATASETS = ', 1)[1].strip().rstrip(';'))


def _decode_evaluations(files: tuple[Path, ...]) -> dict[str, list[dict]]:
    by_fragment: dict[str, list[dict]] = {}
    for path in files:
        payload = _load_json(path)
        for finding in payload['findings']:
            fid = finding['id']
            cid = finding['candidate_id']
            matched = next(
                (m for m in EVAL_METHODS if hashlib.sha256(f'{fid}:{m}'.encode('utf8')).hexdigest()[:16] == cid),
                None,
            )
            if matched is None:
                raise ValueError(f'Unrecognized evaluation candidate_id {cid} for {fid}')
            by_fragment.setdefault(fid, []).append({
                'method': matched,
                'classification': finding['classification'],
                'source_quote': finding.get('source_quote', ''),
                'target_quote': finding.get('target_quote', ''),
                'reason': finding.get('reason', ''),
            })
    return by_fragment


def _summarize_model_eval(findings_by_fragment: dict[str, list[dict]], fragment_ids: set[str]) -> dict:
    counts = {m: {'error': 0, 'possible_issue': 0} for m in EVAL_METHODS}
    for fid in sorted(fragment_ids):
        for entry in findings_by_fragment.get(fid, ()):
            kind = entry['classification']
            if kind in ('error', 'possible_issue'):
                counts[entry['method']][kind] += 1
    return counts


def build_report(stats_payload: dict | None = None) -> dict:
    """Build corpus, model-evaluation and optional reader-vote comparison report."""
    live_data = _load_json(SITE / 'data.json')
    archive_v5 = _load_json(SITE / 'research' / 'archive-v5.json')['data']
    catalog = _load_catalog()
    all_findings = _decode_evaluations(EVAL_FILES)

    if stats_payload is None:
        dataset = live_data['version']
        rounds = live_data['rounds']
        eval_applicable = True
    else:
        if not isinstance(stats_payload, dict):
            raise ValueError('Stats payload must be a JSON object')
        dataset = stats_payload.get('dataset')
        if not isinstance(dataset, str) or dataset not in catalog:
            raise ValueError(f'Unknown dataset in stats payload: {dataset!r}')
        if dataset == live_data['version']:
            rounds = live_data['rounds']
            eval_applicable = True
        elif dataset == archive_v5['version']:
            rounds = archive_v5['rounds']
            eval_applicable = True
        else:
            rounds = []
            eval_applicable = False

    allowlist = catalog[dataset]
    voting_ids = set(allowlist.keys())
    work_by_fragment = {r['id']: r.get('workId', 'unknown') for r in rounds if r.get('votingEligible')}
    works = sorted(set(work_by_fragment.values())) if work_by_fragment else []

    report: dict = {
        'corpus_summary': {
            'dataset': dataset,
            'rounds': len(rounds) if rounds else len(voting_ids),
            'voting_fragments': len(voting_ids),
            'works': works,
        },
        'model_evaluation': {
            'applicable': eval_applicable,
            'counts': _summarize_model_eval(all_findings, voting_ids) if eval_applicable else {},
        },
    }

    if stats_payload is not None:
        frag_stats = stats_payload.get('fragments')
        if not isinstance(frag_stats, dict) or set(frag_stats.keys()) != voting_ids:
            raise ValueError('Stats fragments do not match catalog allowlist for dataset')
        browsers = stats_payload.get('participantBrowsers', 0)
        if isinstance(browsers, bool) or not isinstance(browsers, int) or browsers < 0:
            raise ValueError('participantBrowsers must be a non-negative integer')

        method_totals = {m: 0 for m in METHODS}
        by_work = {w: {'voting_fragments': 0, 'total_votes': 0, 'methods': {m: 0 for m in METHODS}} for w in works}
        for fid in work_by_fragment:
            by_work[work_by_fragment[fid]]['voting_fragments'] += 1

        divergences: list[dict] = []
        for fid in sorted(voting_ids):
            counts = frag_stats[fid]
            if not isinstance(counts, dict):
                raise ValueError(f'Invalid fragment stats object for {fid}')
            clean_counts = {}
            for m in METHODS:
                val = counts.get(m, 0)
                if isinstance(val, bool) or not isinstance(val, int) or val < 0:
                    raise ValueError(f'Invalid vote count for {fid}.{m}')
                clean_counts[m] = val
                method_totals[m] += val

            frag_total = sum(clean_counts.values())
            work_id = work_by_fragment.get(fid)
            if work_id is not None:
                by_work[work_id]['total_votes'] += frag_total
                for m in METHODS:
                    by_work[work_id]['methods'][m] += clean_counts[m]

            if frag_total == 0:
                continue
            reasons: list[str] = []
            flagged: list[dict] = []
            if eval_applicable:
                for entry in all_findings.get(fid, ()):
                    if entry['classification'] in ('error', 'possible_issue') and clean_counts.get(entry['method'], 0) > 0:
                        flagged.append({
                            'method': entry['method'],
                            'classification': entry['classification'],
                            'reason': entry['reason'],
                        })
                if flagged:
                    reasons.append('voted_method_flagged_by_model_eval')
            if clean_counts['baseline'] > clean_counts['reviewed']:
                reasons.append('baseline_exceeds_reviewed_votes')
            if reasons:
                divergences.append({
                    'fragment_id': fid,
                    'work_id': work_id,
                    'votes': clean_counts,
                    'reasons': reasons,
                    'flagged_findings': flagged,
                })

        total_votes = sum(method_totals.values())
        report['vote_summary'] = {
            'total_votes': total_votes,
            'participant_browsers': browsers,
            'low_sample_warning': total_votes < 30 or browsers < 10,
            'methods': method_totals,
            'by_work': by_work,
            'divergences': divergences,
        }

    report['limits'] = (
        'Convenience preference pilot counts and frozen same-model evaluations only; '
        'distinct browser identifiers are not unique people, small samples are unstable, '
        'and model flags are not human editorial truth.'
    )
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--stats-json', help='Path to /stats JSON payload, or - to read from stdin')
    parser.add_argument('--corpus-only', action='store_true', help='Report corpus and frozen model evaluation only')
    args = parser.parse_args()
    stats_payload = None
    if args.stats_json and not args.corpus_only:
        raw = sys.stdin.read() if args.stats_json == '-' else Path(args.stats_json).read_text(encoding='utf-8-sig')
        stats_payload = json.loads(raw)
    report = build_report(stats_payload)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == '__main__':
    sys.exit(main())
