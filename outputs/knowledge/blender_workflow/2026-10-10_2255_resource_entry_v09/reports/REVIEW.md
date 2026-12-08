# P52 independent technical review

**PASS — accepted for the bounded P52 repair and frozen installed entry only.** This is an independent technical review, not model C, production modeling approval or a hard isolation claim. The prior P51 failure remains unchanged.

The reviewed initial freeze is `1addc9342d208f87492ad096723911e6de603e824334925537091cce2cab52a4`, recorded at 2026-10-11 06:04:42.355025 UTC. The exact final source hashes are:

| Source | SHA-256 |
|---|---|
| project_journal.py | 41765a76ce1142a6d30fe7932612170d863f71dae0332f7e8681cef46275a9e1 |
| resource_runtime.py | 370e1bd9d288c3836ffa98f6da992599af1c068d218048da894ca08845d3164a |
| p52_probe_worker.py | c039ac6fed051326bed6e8ffd39c04b11f5a6a8af02b545e3f9eadbafe5d77cb |

The shared journal helper and Blender guard retain their original `ab0be9a4…ecf58` and `4cca9246…67101` hashes. All test results and the final receipt bind full hashes. No candidate correction or new test-tool maintenance was used.

| Independent group | Actual evidence and result | Charged seconds / cap |
|---|---|---:|
| 1: final input verification | Separate private backend processes reached actual reserved state. Real token mutation, real missing file and explicitly injected stat OSError each produced durable Unknown, zero workload Popen attempts and retained reservation/denial. Fresh processes using another store remained blocked after token restoration. An unchanged-input execution completed and its group exited. PASS. | 1.171179667 / 7 |
| 2: sync | 24 finite token cases, wrong types, actual P51 failed/incomplete statuses, diagnostic/partial positive statuses; private sync preserves historical seen/runs/text and is idempotent. New records include original status and distinguish metadata from acceptance. Real ordinary CLI succeeds. PASS. | 0.142305375 / 3 |
| 3: installed entry and rollback | Real installed CLI binds actual argv, leader/child marker, PID/PGID, log and backend SHA. Separate observer process sees the workload and confirms exit. Root restores exact old entry/control, checks old managed-argument rejection, original model guard and ordinary compatibility, reinstalls the identical candidate, and receives independent checks at both nodes. PASS. | 1.508271334 / 6 |
| 4: real canonical faults and recovery | Separate actual CLI cases exercise stale backend binding, damaged registered input, malformed control and unavailable canonical gate. Each reports its specific fault as unconfirmed without PID/PGID or worker log. After restoring the damaged input/state, a fresh CLI in another store still refuses admission. Independent per-ID receipts authorize root reconciliation; original Unknown receipts and read-only denial/stopping archives remain. PASS. | 1.900541166 / 10 |

Group 1 is explicitly backend-branch evidence, not installed-CLI timing injection. OSError is synthetic; mutation and missing-file cases alter real private files. Group 4 uses the installed CLI and actual canonical gate. Each fault is separately reconciled before the next, so an earlier denial does not mask the next claimed fault reason. Root performed every installed-file/control/canonical mutation; the reviewer supplied and executed the independent assertions.

The group 3 observer recorded maximum interval 0.045095834 s, whole query 0.025335333 s, peak two workload processes and 18,544 KiB group RSS. This is one smoke workload, not new full-capacity evidence. Applicable P50 and P51 finite resource/control evidence is carried forward by their signed receipts; those suites were not rerun, and P51's unobserved exact reserved-to-spawn pause window remains a limitation.

Final metadata audit `data/review/close_audit.json` passed. It verifies all 15 frozen inputs, allowing only the reviewed journal installation and receipted canonical binding migration; all other input bytes and every prior canonical file except the authorized ledger binding remain unchanged. Original control SHA `3c80320f284917265d011c501cd15a31f7782b81669c2a2cb1548ecb508c256b` is restored, including old tasks/roles and production pause, with no P52 probe authorization. The canonical ledger has no active operations or occupied slots, and denial/stopping directories are settled. Original synthetic Unknown operation receipts remain in history; the three private branch fixtures intentionally retain their Unknown evidence. Both owned workload groups and the observer have exited. The audit excluded only its explicitly identified active operation; its completed/confirmed exit-0 receipt was then read separately.

At audit time the batch contained 8,129,551 logical file bytes, below 8 MiB; each log was below 1 MiB. Later closeout additions must stay within the same bound. Reviewer execution is 4.722297542 s; author execution is 0.034357625 s; new total is 4.756655167 s, and the carried lineage total is 57.015456472 / 120 s. The separate metadata audit took 0.042667166 s; overlapping wrapper durations are not added again. Root's pre-backup draft-input selection failure is retained in its activation/log record; it is a preparation error, not a candidate test failure. The final receipt lists immutable evidence hashes and wrapper operations.

This acceptance does not approve modeling, role migration, hostile same-user isolation, arbitrary escaping process sessions, or every possible input race. Sync does not rewrite old misleading automatic titles; their historical corrections and P51 failure remain available. Synthetic reconciliation says those known test faults were reconciled, not that Unknown never occurred. The final installed state and original-control restoration are bound to root's `final_control_receipt.json`.

Signed: runtime_review, independent technical reviewer, P52 finite contract scope.
