import sys
import unittest
from itertools import permutations
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
import sol_guided_patch as guided
import verify_sol_guided_replay as replay


class GuidedPatchEvidenceTests(unittest.TestCase):
    def test_only_exact_baseline_findings_are_reused(self):
        findings = guided.cached_findings()
        self.assertEqual(len(findings), 2)
        self.assertEqual(len({f['source_id'] for f in findings}), 2)
        guided.core.validate_issues(findings, {r['id']: r['text'] for r in guided.core.drafts()})

    def test_saved_guided_evidence_replays_without_inference(self):
        if not (guided.BASE/'results/record.json').exists(): self.skipTest('Not completed yet')
        with patch.object(guided.core, 'call', side_effect=AssertionError('No inference')):
            replay.verify()

    def test_guided_cost_totals_match_in_any_manifest_order(self):
        root = guided.BASE / 'results'
        if not (root / 'summary.json').exists():
            self.skipTest('Not completed yet')
        usage = guided.combined_usage(root)
        for ordering in permutations(usage):
            with patch.object(guided, 'combined_usage', return_value=ordering):
                replay.verify()
