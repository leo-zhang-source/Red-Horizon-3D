from pathlib import Path
import json,hashlib,sys,copy
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"AGENTS.md").exists());P=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT));from tools.blender_workflow_guard import command_hash
B=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1921_shield_finite_execution_v41";source=B/"data/registration_request.json"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
 return h.hexdigest()
assert sha(source)=="0a9b84e6036b7b8729cfaf15af5c6bdcd29cba233d797b7ac5f0b46c503d0c1d"
d=json.loads(source.read_text());refs=d["inputs"]+d["scripts"]+d["scope_records"]+d["runtime_dependencies"]
for r in refs: assert sha(ROOT/r["path"])==r["sha256"],r["path"]
assert len(refs)==227 and d["numeric_budget"]==1 and d["model_budget"]==0
assert not (B/"data/execution_started.json").exists()
old=json.loads((ROOT/"outputs/knowledge/blender_workflow/2026-10-08_1755_shield_full_domain_plan_v18/data/B37_normalized_registration.json").read_text());t=copy.deepcopy(old["task"])
t["planning_assignment_id"]="P22_SHIELD_FINITE_EXECUTION";t["planning_contract"]=json.loads((P/"data/state.json").read_text())["contract"]
t["task_evidence"]={"path":str((B/"reports/SPEC.md").relative_to(ROOT)),"sha256":sha(B/"reports/SPEC.md")}
t["inputs"]=refs+[{"path":str(source.relative_to(ROOT)),"sha256":sha(source)}];t["commands_sha256"]=[command_hash(d["argv"])];t["design_references"]=[r for r in t["design_references"] if "1753_shield_numeric_method_gate" not in r["path"]]
a=ROOT/"outputs/knowledge/blender_workflow/2026-10-08_1918_shield_finite_execution_decision_v21/reports/DECISION.md";t["design_references"].append({"path":str(a.relative_to(ROOT)),"sha256":sha(a)})
t["visual_acceptance"]=["Numerical mathematical certificates only, no actual model/evaluation/reopen/visual acceptance"]
out={"task_id":"B41_FINITE_NUMERIC_ONCE","task":t,"argv":d["argv"],"P_note":"Metadata normalization only; B source registration immutable; no B implementation changed; model0"};(P/"data/B41_normalized_registration.json").write_text(json.dumps(out,ensure_ascii=False,indent=2)+"\n")
(P/"data/B41_registration_hash_verification.json").write_text(json.dumps({"source_registration_sha256":sha(source),"verified_refs":len(refs),"guard_refs_with_registration":len(t["inputs"]),"normalized_registration_sha256":sha(P/"data/B41_normalized_registration.json"),"production_executed":False},indent=2)+"\n")
print({"verified_refs":len(refs),"source_sha256":sha(source),"normalized_sha256":sha(P/"data/B41_normalized_registration.json")})
