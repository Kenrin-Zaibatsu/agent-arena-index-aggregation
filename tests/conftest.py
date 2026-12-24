"""Shared fixtures. The tests read the pinned PDF once and never write.

The PDF is not stored with the published files. Where it is missing every test
is skipped and the reason is printed; a file that is there and is not the
pinned one still stops the tests with an error.
"""
from __future__ import annotations

import copy
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
# `tests/mutation_check.py` points this at a changed copy of `src/`.
SRC = Path(os.environ.get("ARENA_AUDIT_SRC", ROOT / "src"))
sys.path.insert(0, str(SRC))

import keyed      # noqa: E402
import report_bc  # noqa: E402
import route1     # noqa: E402
import route2     # noqa: E402
import source     # noqa: E402
import stage_a    # noqa: E402
import stage_c    # noqa: E402


def pytest_collection_modifyitems(config, items):
    if source.PDF.is_file():
        return
    reason = (f"the paper's PDF is not here: put it at paper/{source.PDF.name} "
              f"(README, 'Run it'); nothing was tested")
    for item in items:
        item.add_marker(pytest.mark.skip(reason=reason))


@pytest.fixture(scope="session")
def readings():
    source.check_pdf()
    return route1.read_all(source.PDF), route2.read_all(source.PDF)


@pytest.fixture(scope="session")
def data(readings):
    return keyed.check(*readings)


@pytest.fixture(scope="session")
def results(data):
    return stage_a.run(data)


@pytest.fixture(scope="session")
def released():
    """What the second command wrote for Stage B."""
    return report_bc.load_stage_b()


@pytest.fixture(scope="session")
def boards(data, results):
    """Stage C on the stored boards."""
    return stage_c.run(data, results)


@pytest.fixture()
def fresh(readings):
    """Two private copies of the readings, safe to change."""
    return copy.deepcopy(readings[0]), copy.deepcopy(readings[1])
