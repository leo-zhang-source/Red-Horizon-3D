#!/usr/bin/env python3
"""Pure synthetic terminal and resource guard controls; no project geometry."""

import json
from types import SimpleNamespace
from unittest.mock import patch

from run_supervised_r2 import CLEANUP_RESERVE_SECONDS, completion_gate, in_cleanup_reserve, rss_for_group


reg = {"worker_seconds": 270, "process_tree_seconds": 300,
       "process_tree_bytes": 3 * 1024 ** 3}
good = (0, None, "complete_independent_single_mesh_review", True,
        270, 300, reg["process_tree_bytes"], reg)
cases = {
    "exact_limits_pass": (good, True),
    "changed_hash_rejected": (good[:3] + (False,) + good[4:], False),
    "worker_overtime_rejected": (good[:4] + (270.001,) + good[5:], False),
    "supervisor_overtime_rejected": (good[:5] + (300.001,) + good[6:], False),
    "over_rss_rejected": (good[:6] + (reg["process_tree_bytes"] + 1,) + good[7:], False),
    "worker_exit_rejected": ((1,) + good[1:], False),
    "incomplete_status_rejected": (good[:2] + ("in_progress",) + good[3:], False),
    "cleanup_stop_rejected": (good[:1] + ("cleanup_reserve_deadline",) + good[2:], False),
}
for name, (args, expected) in cases.items():
    actual = completion_gate(*args)
    assert actual is expected, (name, actual, expected)

assert CLEANUP_RESERVE_SECONDS == 15.0
assert not in_cleanup_reserve(284.999, 300)
assert in_cleanup_reserve(285, 300)
assert in_cleanup_reserve(300, 300)

fake_ps = SimpleNamespace(stdout="100 600 200\n101 601 300\n102 601 400\n103 777 900\n")
with patch("run_supervised_r2.subprocess.run", return_value=fake_ps):
    got = rss_for_group(601, 100)
assert got == (200 + 300 + 400) * 1024, got

print(json.dumps({"terminal_cases": len(cases), "clock_boundary_cases": 3,
                  "supervisor_plus_worker_rss_bytes": got,
                  "all_expected_outcomes": True}, sort_keys=True))
