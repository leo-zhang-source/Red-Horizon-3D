# P52 narrow differential interface

P51 journal/backend public signatures and resource machine are retained. Trial and probe IDs change to P52_RESOURCE_ENTRY_TRIAL / P52_probe_H / P52_probe_L1 / P52_probe_L2; the new source points only at v09 and deadline2026-10-11T06:20:11.910095Z. Root alone migrates the existing empty canonical binding; author never calls initialize or resets history.

`verify_binding_identities(bindings)` calls the existing `sig(path)` for each previously hashed file. Same identity returns normally; changed identity or OSError (including missing input) raises Unknown. The actual final gate calls it before log reservation/Popen, so existing Unknown cleanup preserves reservation and canonical denial. Known control closure remains Rejected. Independent tests may replace module dependencies in private test processes; no such switch is exposed by production code.

`status_is_complete(status)` splits ASCII alphanumeric whole tokens, case-insensitively. Each complete/completed/delivered/validated token is affirmative unless immediately preceded by `not`. A different independent affirmative token still counts. Non-string, incomplete/uncompleted/unvalidated, not_completed/not_validated and embedded substrings do not qualify. Every new completion metadata record includes original status and says it is not acceptance. Historical journal/seen/runs are preserved.

| Status | Completion metadata |
|---|---|
| complete; completed; delivered; validated | yes |
| analysis_complete; stage1_complete; failed-boundary-test-completed | yes |
| completed_failure_method_audit; completed_pending_playtest | yes |
| delivered_journal_subset_full_workflow_incomplete_production_paused | yes |
| completed_not_validated | yes: completed token only |
| incomplete; failed_incomplete_not_installed; closed_failed_incomplete_rolled_back | no |
| not_completed; not_validated; not-delivered; unvalidated; autocomplete | no |
| not_completed_not_validated | no |

The readonly actual270-entry inventory changed old substring selection137→134, removing only three incomplete-only failures. This is classification compatibility evidence, not a reclassification of their actual outcomes. New fixture author tests remain private and independent test results remain required.
