"""Shared fixtures. The tests read the pinned PDF once and write nothing into the project.
For the planted-fault check they write down what each test did, in the file that the check
names (`RECORD` below).

The PDF is not stored with the published files. Where it is missing every test
is skipped and the reason is printed; a file that is there and is not the
pinned one still stops the tests with an error.
"""
from __future__ import annotations

import copy
import json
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


# `tests/mutation_check.py` names a file here. The tests that pytest selected and what each
# of them did are then written to it, so that the check can compare the two and does not
# have to read them off the printed summary.
RECORD = os.environ.get("ARENA_AUDIT_RECORD")
_record: dict = {"selected": [], "results": {}}


def _where(excinfo) -> str:
    """The function of the code under test in which an error arose, as `module.function`: the
    innermost step of the error's path that lies in `src/`. Empty where none does."""
    for entry in reversed(excinfo.traceback):
        path = Path(str(entry.path))
        if path.parent.resolve() == SRC.resolve() and not entry.name.startswith("<"):
            return f"{path.stem}.{entry.name}"
    return ""


def pytest_collection_finish(session):
    _record["selected"] = [item.nodeid for item in session.items]


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    report = outcome.get_result()
    # One entry per test: its call, or what kept it from being called (a skip, an error in a
    # fixture). An error after the test, where a fixture is put away, does not take the place of
    # that entry: it is written into it as `after`, whatever the test itself did.
    if not RECORD:
        return
    raised = call.excinfo.value if call.excinfo else None
    earlier = _record["results"].get(item.nodeid)
    if report.outcome == "passed" and report.when != "call":
        return
    if earlier is not None:
        if report.when == "teardown":
            earlier["after"] = type(raised).__name__ if raised is not None else "an error"
        return
    inside = getattr(raised, "__context__", None)
    _record["results"][item.nodeid] = {
        "when": report.when, "outcome": report.outcome,
        "raised": type(raised).__name__ if raised is not None else "",
        "message": str(raised) if raised is not None else "",
        # Where `pytest.raises` saw an error with another message, that error is kept inside its own.
        "inside": type(inside).__name__ if inside is not None else "",
        "inside_message": str(inside) if inside is not None else "",
        "where": _where(call.excinfo) if call.excinfo else "",
        # An error after a test of which nothing was written down has an entry of its own.
        "after": type(raised).__name__ if report.when == "teardown" and raised is not None else ""}


def pytest_sessionfinish(session):
    if RECORD:
        Path(RECORD).write_text(json.dumps(_record), encoding="utf-8")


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
