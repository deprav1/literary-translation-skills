"""Replay the frozen Sol guided trial with stable cost totals across Python versions."""
from __future__ import annotations

import math
from unittest.mock import patch

import sol_guided_patch as archived


def stable_sum(values):
    values = tuple(values)
    if any(isinstance(value, float) for value in values):
        return math.fsum(values)
    return sum(values)


def verify() -> None:
    # Keep the preregistered script and saved results byte-for-byte intact.
    with patch.object(archived, 'sum', stable_sum, create=True), patch.object(archived.core, 'BASE', archived.BASE):
        archived.verify()


if __name__ == '__main__':
    verify()
