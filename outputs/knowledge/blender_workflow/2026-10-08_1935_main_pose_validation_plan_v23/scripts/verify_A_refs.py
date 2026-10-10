from pathlib import Path
import hashlib,json
R=next(p for p in Path(__file__).resolve().parents if (p/"AGENTS.md").exists());P=Path(__file__).resolve().parents[1]
a=json.loads((P/"data/A_decision.json").read_text());assert hashlib.sha256((R/a["path"]).read_bytes()).hexdigest()==a["sha256"]
refs=json.loads((R/"outputs/knowledge/blender_workflow/2026-10-08_1937_main_readonly_pose_decision_v23/data/inputs.json").read_text())
for q in refs: assert hashlib.sha256((R/q["path"]).read_bytes()).hexdigest()==q["sha256"],q["path"]
print({"decision":a,"A_bound_refs":len(refs),"model_budget":0})
