"""Read-only SHA audit for P21/B40 frozen specification packet."""
import hashlib
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1852_shield_contract_completion_v40"
handoff = B / "data/fixed_handoff.json"
doc = json.loads(handoff.read_text())
rows = []
for kind in ("files", "inputs"):
    for item in doc[kind]:
        path = ROOT / item["path"]
        blob = path.read_bytes()
        rows.append({"kind": kind, "path": item["path"], "expected": item["sha256"], "actual": hashlib.sha256(blob).hexdigest(), "bytes_match": "bytes" not in item or len(blob) == item["bytes"]})
checks = {
    "handoff_sha": hashlib.sha256(handoff.read_bytes()).hexdigest() == "142ca7547f235a4ee52711ceed3a42f95338680251bc91710983dad22f9a8d3d",
    "20_files_106_inputs": len(doc["files"]) == 20 and len(doc["inputs"]) == 106,
    "all_126_sha_and_size": all(r["actual"] == r["expected"] and r["bytes_match"] for r in rows),
    "proposal_only_zero_budgets": doc["numeric_execution_count_this_task"] == doc["numeric_execution_budget"] == doc["model_execution_count_this_task"] == doc["model_budget"] == 0 and doc["technical_rules_active"] is False,
}
out = {"checks": checks, "passed": all(checks.values()), "rows": rows, "packet_keys": list(doc)}
(RUN / "data/packet_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"passed": out["passed"], "checks": checks}, ensure_ascii=False))
raise SystemExit(0 if out["passed"] else 1)
