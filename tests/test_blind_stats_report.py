import importlib.util
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts' / 'report_blind_stats.py'
SPEC = importlib.util.spec_from_file_location('report_blind_stats', SCRIPT)
REPORTER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(REPORTER)


def synthetic_stats(overrides: dict[str, dict[str, int]] | None = None, browsers: int = 3) -> dict:
    data = json.loads((ROOT / 'site' / 'data.json').read_text(encoding='utf8'))
    fragments = {
        r['id']: {'skilled': 0, 'published': 0, 'baseline': 0, 'reviewed': 0}
        for r in data['rounds'] if r['votingEligible']
    }
    for fid, counts in (overrides or {}).items():
        fragments[fid].update(counts)
    methods = {m: sum(f[m] for f in fragments.values()) for m in ('skilled', 'published', 'baseline', 'reviewed')}
    return {
        'dataset': data['version'],
        'totalVotes': sum(methods.values()),
        'participantBrowsers': browsers,
        'methods': methods,
        'fragments': fragments,
    }


class BlindStatsReportTests(unittest.TestCase):
    def test_corpus_only_report_decodes_all_frozen_findings(self):
        report = REPORTER.build_report()
        self.assertEqual(report['corpus_summary']['rounds'], 48)
        self.assertEqual(report['corpus_summary']['voting_fragments'], 44)
        self.assertEqual(report['corpus_summary']['works'], ['cat', 'doer', 'heart', 'sysadmin'])
        self.assertTrue(report['model_evaluation']['applicable'])
        self.assertEqual(report['model_evaluation']['counts']['baseline']['error'], 1)
        self.assertGreater(report['model_evaluation']['counts']['baseline']['possible_issue'], 0)
        self.assertNotIn('vote_summary', report)

    def test_vote_summary_aggregates_by_work_flags_small_sample_and_divergences(self):
        payload = synthetic_stats({
            'poe-silence': {'baseline': 2, 'reviewed': 1},
            'sysadmin-01': {'baseline': 1},
            'cat-07': {'reviewed': 1},
        }, browsers=2)
        report = REPORTER.build_report(payload)
        votes = report['vote_summary']
        self.assertEqual(votes['total_votes'], 5)
        self.assertEqual(votes['participant_browsers'], 2)
        self.assertTrue(votes['low_sample_warning'])
        self.assertEqual(votes['by_work']['heart']['methods']['baseline'], 2)
        self.assertEqual(votes['by_work']['sysadmin']['methods']['baseline'], 1)
        self.assertEqual(votes['by_work']['cat']['methods']['reviewed'], 1)

        by_fid = {d['fragment_id']: d for d in votes['divergences']}
        self.assertIn('poe-silence', by_fid)
        self.assertIn('baseline_exceeds_reviewed_votes', by_fid['poe-silence']['reasons'])
        self.assertIn('voted_method_flagged_by_model_eval', by_fid['poe-silence']['reasons'])
        self.assertIn('sysadmin-01', by_fid)
        self.assertNotIn('cat-07', by_fid)

    def test_rejects_unknown_dataset_or_tampered_fragment_ids(self):
        bad_ds = synthetic_stats()
        bad_ds['dataset'] = 'blind-v99-unknown'
        with self.assertRaises(ValueError):
            REPORTER.build_report(bad_ds)

        tampered = synthetic_stats()
        tampered['fragments']['invented-id'] = {'skilled': 0, 'published': 0, 'baseline': 1, 'reviewed': 0}
        with self.assertRaises(ValueError):
            REPORTER.build_report(tampered)

    def test_cli_reads_stats_from_stdin(self):
        payload = synthetic_stats({'cat-07': {'reviewed': 1}, 'doer-city': {'published': 1}}, browsers=1)
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), '--stats-json', '-'],
            input=json.dumps(payload),
            text=True,
            capture_output=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        parsed = json.loads(proc.stdout)
        self.assertEqual(parsed['vote_summary']['total_votes'], 2)
        self.assertEqual(parsed['vote_summary']['methods']['reviewed'], 1)
        self.assertEqual(parsed['vote_summary']['methods']['published'], 1)


if __name__ == '__main__':
    unittest.main()
