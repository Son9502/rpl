"""Pytest fixtures built on the sample data in tests/sample.py."""

from __future__ import annotations

from datetime import datetime

import pytest

from rpl.engine import Catalog, Rules, compute_state, validate_catalog
from tests.sample import TZ, Log, local, sample_catalog


@pytest.fixture
def rules() -> Rules:
    return Rules()


@pytest.fixture
def catalog(rules: Rules) -> Catalog:
    cat = sample_catalog()
    validate_catalog(cat, rules)
    return cat


@pytest.fixture
def log() -> Log:
    return Log()


@pytest.fixture
def state_of(catalog: Catalog, rules: Rules):
    def run(events, as_of: datetime | None = None):
        when = as_of or max((e.occurred_at for e in events), default=local("2027-01-01"))
        return compute_state(events, catalog, rules, tz=TZ, as_of=when)

    return run
