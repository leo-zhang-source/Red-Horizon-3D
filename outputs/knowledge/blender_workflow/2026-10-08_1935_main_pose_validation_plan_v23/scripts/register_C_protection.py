from pathlib import Path
import datetime,hashlib,json,sys
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"AGENTS.md").exists());P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import preflight,evidence_ok,command_hash
regpath=ROOT/sys.argv[1];reviewpath=ROOT/sys.argv[2];r=json.loads(regpath.read_text());review=json.loads(reviewpath.read_text());t=r["task"];tid=r["task_id"];cp=ROOT/"config/blender_workflow_control.json";prior=cp.read_text();c=json.loads(prior)
assert review["registration_sha256"]==hashlib.sha256(regpath.read_bytes()).hexdigest()
assert review["scope_review"]=="accepted_C_readonly_inspection" and review["task_id"]==tid
assert t["role"]=="C" and t["thread_id"]==c["C_thread"] and t["writes_model"] is False and t["operation"] in ("inspect","check")
assert tid not in c["tasks"]
assert all(evidence_ok(ROOT,q) for q in t["inputs"]) and evidence_ok(ROOT,t["task_evidence"])
assert t["planning_contract"] in c["approved_planning_contracts"] and evidence_ok(ROOT,t["planning_contract"])
output=(ROOT/review["output_root"]).resolve();assert output==ROOT/"outputs/knowledge/blender_workflow/2026-10-08_1948_c_main_pose_independent_review_v01" and output.is_dir()
assert command_hash(r["argv"]) in t["commands_sha256"]
c["tasks"][tid]=t;cp.write_text(json.dumps(c,ensure_ascii=False,indent=2)+"\n")
try:
 for argv in [r["argv"]]+([r["blender_argv"]] if "blender_argv" in r else []):
  assert command_hash(argv) in t["commands_sha256"];reason=preflight(ROOT,argv,output/"logs/preflight_only.log",tid);assert reason is None,reason
except Exception:
 cp.write_text(prior);raise
review.update(guard_preflight="passed",execution="not executed by P",registered_at=datetime.datetime.now(datetime.timezone.utc).isoformat());reviewpath.write_text(json.dumps(review,indent=2)+"\n");print({"task":tid,"preflight":"passed","model_execution_by_P":False})
