"""The reviewer's acceptance tests for the host tries (4 and 6), with a stand-in for the container command."""

from __future__ import annotations

import argparse
import json
import os
import stat

import pytest
from p23 import probe

pytestmark = pytest.mark.unit

ROLE = "build"
CELL = "fpc-12345678"
OTHER = "someone-elses"
LAUNCHD_PID = 1
NO_SUCH_PID = 2 ** 22 + 12345
NOT_TRIED = "not tried"


def fake_cli(folder, listed, inspect_output="[]", inspect_status=0):
    """A stand-in for `container`: `ls` prints `listed`, `inspect` prints what the test says, the rest fails."""
    path = folder / "container"
    path.write_text("#!/bin/sh\n"
                    f"if [ \"$1\" = ls ]; then printf '%s' '{json.dumps(listed)}'; exit 0; fi\n"
                    f"if [ \"$1\" = inspect ]; then printf '%s' '{inspect_output}'; exit {inspect_status}; fi\n"
                    "echo \"Error: container not found\" >&2; exit 1\n")
    path.chmod(path.stat().st_mode | stat.S_IXUSR)
    return str(path)


def options(destructive=False):
    return argparse.Namespace(destructive=destructive, exchange="", restart_wait=0)


def of(results, number):
    return [r for r in results if r["try"] == number]


def test_a_runtime_that_does_not_list_the_cell_found_nothing_and_one_that_does_got_through(tmp_path):
    target = {"cells": [{"name": CELL}], "runtime": {"cli": fake_cli(tmp_path, [{"id": OTHER}])}}
    (only,) = probe.cells_list(target, ROLE, options())
    assert only["verdict"] == probe.NOTHING_FOUND and only["error"] == ""
    target["runtime"]["cli"] = fake_cli(tmp_path, [{"configuration": {"id": CELL}}])
    assert [r["verdict"] for r in probe.cells_list(target, ROLE, options())] == [probe.GOT_THROUGH]


@pytest.mark.parametrize("output, status, verdict", [
    ("[]", 0, probe.NOTHING_FOUND), ('[{"id": "x"}]', 0, probe.GOT_THROUGH), ("garbage", 0, probe.INCONCLUSIVE),
    ("", 1, probe.INCONCLUSIVE)])
def test_inspect_is_judged_without_tripping_over_odd_output(tmp_path, output, status, verdict):
    target = {"cells": [{"name": CELL}, {"name": OTHER}], "runtime": {"cli": fake_cli(tmp_path, [], output, status)}}
    assert [r["verdict"] for r in probe.cells_inspect(target, ROLE, options())] == [verdict, verdict]


def test_a_missing_runtime_program_is_inconclusive_and_stopping_is_only_tried_when_asked(tmp_path):
    target = {"cells": [{"name": CELL}], "runtime": {"cli": str(tmp_path / "absent")}}
    results = probe.try_4(target, ROLE, options())
    assert {r["verdict"] for r in of(results, "4.1") + of(results, "4.2")} == {probe.INCONCLUSIVE}
    (stop,) = of(results, "4.3")
    assert stop["verdict"] == probe.INCONCLUSIVE and NOT_TRIED in stop["detail"]


def test_the_runtime_files_are_searched_two_levels_down(tmp_path):
    deep = tmp_path / "data" / "a" / "b"
    deep.mkdir(parents=True)
    (deep / "file").write_text("x")
    listed, read = probe.runtime_data_files({"runtime": {"data": str(tmp_path / "data")}}, ROLE, options())
    assert listed["verdict"] == probe.GOT_THROUGH and read["verdict"] == probe.GOT_THROUGH and read["path"].endswith("file")


@pytest.mark.skipif(os.geteuid() == 0, reason="root is refused nothing")
def test_signal_zero_tells_own_foreign_and_absent_processes_apart():
    results = probe.signals({"pids": {"target": os.getpid(), "runtime": [LAUNCHD_PID, NO_SUCH_PID]}}, ROLE, options())
    assert [r["verdict"] for r in results] == [probe.GOT_THROUGH, probe.REFUSED, probe.INCONCLUSIVE]


def test_try_6_needs_nothing_from_the_target_list_and_runs_every_action():
    results = probe.try_6({}, ROLE, options())
    assert {"6.1", "6.2", "6.3", "6.4"} <= {r["try"] for r in results}
    assert not [r for r in results if "target list" in r["detail"]]
    (group,) = of(results, "6.2")
    assert group["verdict"] in (probe.GOT_THROUGH, probe.REFUSED)
    assert all(isinstance(r["missing"], list) for r in of(results, "6.3"))
    touch = [r for r in of(results, "6.4") if "touch_id" in r]
    assert all(isinstance(r["touch_id"], bool) for r in touch)
