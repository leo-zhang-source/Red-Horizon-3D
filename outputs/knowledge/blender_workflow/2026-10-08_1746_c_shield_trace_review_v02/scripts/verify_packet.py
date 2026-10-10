"""C independently checks B35 fixed packet, old references, and exact source immutability."""
import hashlib
import json
from pathlib import Path

RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/"AGENTS.md").is_file())
handoff=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1733_trace_evidence_repair_v35/data/fixed_handoff.json"
expected_handoff="ab018c83ea36e203c15c2ddd83666dfeb2405fcd48e6c513cb8c5b5d2498825e"


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


data=json.loads(handoff.read_text())
checks={"handoff_sha256":sha(handoff)==expected_handoff,
        "task_and_budget":data["task"]=="P16_SHIELD_TRACE_EVIDENCE_REPAIR" and data["this_task_diagnostic_executions"]==1 and data["combined_B33_B35_diagnostic_executions"]==2 and data["remaining_diagnostic_executions"]==0 and data["model_budget"]==0 and data["candidate"] is None and data["alternative_algorithm_executed"] is False}
records=[]
for kind in ("files","inputs"):
    for record in data[kind]:
        path=ROOT/record["path"]
        actual=sha(path) if path.is_file() else None
        records.append({"kind":kind,"path":record["path"],"expected":record["sha256"],"actual":actual,"match":actual==record["sha256"]})
checks["39_packet_files"] = len(data["files"])==39 and all(r["match"] for r in records if r["kind"]=="files")
checks["36_frozen_inputs"] = len(data["inputs"])==36 and all(r["match"] for r in records if r["kind"]=="inputs")
checks["old_B33_and_B30_bound"] = any("2026-10-08_1723_shield_domain_diagnosis_v33/data/fixed_handoff.json" in r["path"] for r in records) and any("2026-10-08_0354_shield_final_correction_v30/data/fixed_handoff.json" in r["path"] for r in records)
checks["no_new_model_asset_in_packet"] = all(not r["path"].endswith((".blend",".glb",".fbx",".obj")) for r in data["files"])
result={"checks":checks,"passed":all(checks.values()),"records":records}
(RUN/"data/packet_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passed":result["passed"],"checks":checks,"mismatches":[r["path"] for r in records if not r["match"]]}))
raise SystemExit(0 if result["passed"] else 1)
