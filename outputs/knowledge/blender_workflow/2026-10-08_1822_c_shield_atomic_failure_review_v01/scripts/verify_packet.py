"""C read-only SHA audit of the frozen P18/B37 handoff."""
import hashlib
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1755_shield_full_domain_numeric_v37"
HANDOFF = B / "data/final_handoff.json"
EXPECTED_HANDOFF = "13a948c1c1084a119514032e8055b0ab934d604668bc3ed27acd929fd9261514"
doc = json.loads(HANDOFF.read_text())
rows = []
for kind in ("files", "inputs"):
    for item in doc[kind]:
        path = ROOT / item["path"]
        data = path.read_bytes()
        actual = hashlib.sha256(data).hexdigest()
        rows.append({"kind": kind, "path": item["path"], "expected": item["sha256"], "actual": actual, "match": actual == item["sha256"], "bytes_match": "bytes" not in item or len(data) == item["bytes"]})
reg = json.loads((B / "data/registration_request.json").read_text())
registered = reg["scripts"] + [reg["parameters"], reg["inputs_manifest"]] + reg["scope_records"]
worker = json.loads((B / "data/watchdog_result.json").read_text())
checks = {
    "final_handoff_sha": hashlib.sha256(HANDOFF.read_bytes()).hexdigest() == EXPECTED_HANDOFF,
    "47_local_files": len(doc["files"]) == 47,
    "45_inputs": len(doc["inputs"]) == 45,
    "all_92_sha_and_size": all(r["match"] and r["bytes_match"] for r in rows),
    "57_worker_registration_refs": len(registered) == 12 and reg["input_count"] == 45,
    "registration_request_separate_SHA": hashlib.sha256((B / "data/registration_request.json").read_bytes()).hexdigest() == "fa8b92ce04afbbe70ac2d9c9efc01da9e64fae76d0467e8d65da55f5ec66ea00",
    "worker_input_checks_both_clean": worker["input_mismatches_before"] == worker["input_mismatches_after"] == [],
    "failed_once_no_model": doc["numeric_execution_count"] == 1 and doc["numeric_execution_remaining"] == 0 and doc["model_budget"] == 0,
}
out = {"checks": checks, "passed": all(checks.values()), "rows": rows, "registration_detail": {"worker_refs": len(registered) + reg["input_count"], "request_separate": 1}}
(RUN / "data/packet_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"passed": out["passed"], "checks": checks}, ensure_ascii=False))
raise SystemExit(0 if out["passed"] else 1)
