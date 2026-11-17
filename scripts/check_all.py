"""Run repository, site, unit, and frozen-eval verification gates in one command."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_stages() -> list[tuple[str, list[str]]]:
    node = shutil.which('node') or 'node'
    return [
        ('packaging', [sys.executable, 'scripts/validate.py']),
        ('site_corpus', [sys.executable, 'scripts/validate_site.py']),
        ('python_tests', [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests']),
        ('node_tests', [node, '--test', 'site/tests/logic.test.mjs', 'backend/worker.test.js']),
        ('eval_budget', [sys.executable, 'scripts/validate_budget_trial.py']),
        ('eval_budget_repeat', [sys.executable, 'scripts/verify_budget_repeat.py', '--published']),
        ('eval_targeted', [sys.executable, 'scripts/validate_targeted_trial.py']),
        ('eval_sol_patch', [sys.executable, 'scripts/sol_patch_trial.py', 'verify']),
        ('eval_sol_guided', [sys.executable, 'scripts/sol_guided_patch.py', 'verify']),
    ]


def select_stages(stages: list[tuple[str, list[str]]], *, fast: bool = False, only: str | None = None) -> list[tuple[str, list[str]]]:
    by_name = dict(stages)
    if only:
        names = [part.strip() for part in only.split(',') if part.strip()]
        unknown = [name for name in names if name not in by_name]
        if unknown:
            raise ValueError(f'Unknown stage(s): {unknown}. Valid: {list(by_name)}')
        return [(name, by_name[name]) for name in names]
    if fast:
        return stages[:4]
    return stages


def run_stages(selected: list[tuple[str, list[str]]]) -> dict:
    results = []
    failed = []
    for name, cmd in selected:
        started = time.perf_counter()
        proc = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        elapsed = round(time.perf_counter() - started, 3)
        ok = proc.returncode == 0
        results.append({'stage': name, 'ok': ok, 'returncode': proc.returncode, 'elapsed_seconds': elapsed})
        if not ok:
            failed.append(name)
            snippet = (proc.stderr or proc.stdout or '').strip()[-1500:]
            if snippet:
                print(f'[{name}] failed (rc={proc.returncode}):\n{snippet}', file=sys.stderr)
    return {'ok': not failed, 'stages_run': len(results), 'failed': failed, 'stages': results}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fast', action='store_true', help='Run core packaging, site, Python, and Node checks only')
    parser.add_argument('--only', help='Comma-separated list of stage names to run')
    parser.add_argument('--list', action='store_true', help='List available stage names as JSON and exit')
    args = parser.parse_args()
    stages = build_stages()
    if args.list:
        print(json.dumps([name for name, _ in stages], indent=2))
        return 0
    try:
        selected = select_stages(stages, fast=args.fast, only=args.only)
    except ValueError as exc:
        parser.error(str(exc))
    summary = run_stages(selected)
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary['ok'] else 1


if __name__ == '__main__':
    sys.exit(main())
