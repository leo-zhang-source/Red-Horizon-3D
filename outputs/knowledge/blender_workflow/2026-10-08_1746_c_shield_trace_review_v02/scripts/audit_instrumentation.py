"""Independent B33/B35 diff and run-boundary audit, without execution of numeric trace."""
import difflib
import hashlib
import json
from pathlib import Path

RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/"AGENTS.md").is_file())
B33=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1723_shield_domain_diagnosis_v33"
B35=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1733_trace_evidence_repair_v35"
old=(B33/"scripts/trace_failed_node.py").read_text().splitlines(keepends=True)
new=(B35/"scripts/trace_failed_node.py").read_text().splitlines(keepends=True)
diff="".join(difflib.unified_diff(old,new,fromfile="frozen_B33_trace_failed_node.py",tofile="B35_trace_failed_node.py"))
saved=(B35/"data/instrumentation_diff.txt").read_text()
data=json.loads((B35/"data/incident_trace.json").read_text())
old_marker=json.loads((B33/"data/execution_started.json").read_text())
new_marker=json.loads((B35/"data/execution_started.json").read_text())
old_log=(B33/"logs/04_trace_failed_node.log").read_text()
new_log=(B35/"logs/03_trace_evidence_repair.log").read_text()
checks={
    "saved_full_diff_exact":diff==saved,
    "four_bounded_diff_hunks":sum(line.startswith("@@ ") for line in diff.splitlines())==4,
    "all_changes_are_evidence_or_wording":all(token in diff for token in ("representation_status","unrepresented_line_metadata","line_description=describe(line)","Earlier numeric nodes were evaluated")) and "-   line=m['pre_union'];distance=edge.distance(line)" in diff and "+   distance=edge.distance(line)" in diff,
    "B33_marker_and_failure_preserved":old_marker.get("model_budget")==0 and "AttributeError" in old_log and "NoneType" in old_log,
    "B35_exclusive_marker_and_expected_stop":new_marker.get("model_budget")==0 and new_marker.get("script_sha256")==hashlib.sha256((B35/"scripts/trace_failed_node.py").read_bytes()).hexdigest() and "expected_failed_assertion_reproduced_and_stopped" in new_log and "no production mesh" in new_log,
    "no_candidate_in_B35_handoff":json.loads((B35/"data/fixed_handoff.json").read_text())["candidate"] is None,
    "trace_assertion_unchanged":data["unchanged_threshold_m"]==0.0001 and data["model_created"] is False and data["compiler_advanced_past_assertion"] is False,
}
result={"checks":checks,"passed":all(checks.values()),"diff_sha256":hashlib.sha256(diff.encode()).hexdigest(),"hunk_count":sum(line.startswith("@@ ") for line in diff.splitlines()),"old_marker":old_marker,"new_marker":new_marker}
(RUN/"data/instrumentation_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passed":result["passed"],"checks":checks,"hunks":result["hunk_count"]}))
raise SystemExit(0 if result["passed"] else 1)
