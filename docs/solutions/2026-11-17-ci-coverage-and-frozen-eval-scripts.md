# CI Coverage and Frozen Eval Script Constraints

**Date:** 2026-11-17

## Problem

1. Push and pull-request CI only ran Python skill validation and Python unit tests, leaving blind-test site integrity (`site/`), `backend/catalog.js` parity, and Node voting/Worker tests unchecked on ordinary commits and PRs.
2. `scripts/` contained 34 Python scripts in a flat directory mixing live utilities with archived experiment runners, tempting a naive refactor to move scripts into subdirectories.
3. Adding EPUB edition verification tests requires `.epub` fixture files, yet committing binary `.epub` or `.zip` fixtures breaks repository packaging rules.

## Root Cause

1. [validate.yml](../../.github/workflows/validate.yml) did not configure Node or run `scripts/validate_site.py` and `node --test`; [pages.yml](../../.github/workflows/pages.yml) only ran on specific path filters (missing `site/tests/**`).
2. Seventeen experiment scripts in `scripts/` are cryptographically pinned by exact relative path and SHA-256 digest inside `evals/**/preregistration.json`. Moving or editing those files breaks frozen replay verification.
3. [validate.py](../../scripts/validate.py) enforces `BOOK_EXTENSIONS = {'.epub', '.pdf', '.docx', '.mp3', '.wav', '.zip'}` repository-wide so copyrighted book files or build artifacts are never committed.

## Solution

1. Extended [validate.yml](../../.github/workflows/validate.yml) with `actions/setup-node@v4` (Node 22), `python scripts/validate_site.py`, and `node --test site/tests/logic.test.mjs backend/worker.test.js`; added `'site/tests/**'` to [pages.yml](../../.github/workflows/pages.yml).
2. Left all frozen preregistered scripts untouched in place and documented every script's role and lock status in [scripts/README.md](../../scripts/README.md), backed by a unit test verifying 100% index coverage.
3. Implemented EPUB verification tests in [test_epub_verify.py](../../tests/test_epub_verify.py) by building minimal EPUB 3 archives dynamically inside `tempfile.TemporaryDirectory()`.

## Prevention

- Check `evals/**/preregistration.json` before moving, renaming, or editing any file in `scripts/` or `evals/`.
- Never commit `.epub`, `.zip`, `.pdf`, `.docx`, `.mp3`, or `.wav` test fixtures; generate temporary archives in `unittest` instead.
- Keep CI workflows aligned so every push and PR exercises Python, static-site, and Node/Worker test suites.
