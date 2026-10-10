"""Read-only SHA and scope audit of frozen B39 proposal packet."""
import hashlib
import json
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1830_shield_representation_proposal_v39"
HANDOFF = B / "data/fixed_handoff.json"
EXPECTED = "2972899830de911100b8acaf1efa72a363749010040ff562e7af0d696487a5e9"
packet = json.loads(HANDOFF.read_text())
rows = []
for kind in ("files", "inputs"):
    for entry in packet[kind]:
        p = ROOT / entry["path"]
        blob = p.read_bytes()
        rows.append({"kind": kind, "path": entry["path"], "expected": entry["sha256"], "actual": hashlib.sha256(blob).hexdigest(), "bytes_match": "bytes" not in entry or len(blob) == entry["bytes"]})
checks = {
    "handoff_sha": hashlib.sha256(HANDOFF.read_bytes()).hexdigest() == EXPECTED,
    "18_local_files": len(packet["files"]) == 18,
    "79_inputs": len(packet["inputs"]) == 79,
    "all_97_refs_match": all(x["actual"] == x["expected"] and x["bytes_match"] for x in rows),
    "proposal_only_budgets": packet["numeric_execution_count_this_task"] == packet["numeric_execution_budget"] == packet["model_execution_count_this_task"] == packet["model_budget"] == 0 and packet["method_count"] == 1 and packet["technical_rules_active"] is False,
}
out = {"checks": checks, "passed": all(checks.values()), "rows": rows, "packet_keys": list(packet)}
(RUN / "data/packet_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"passed": out["passed"], "checks": checks, "packet_keys": out["packet_keys"]}, ensure_ascii=False))
raise SystemExit(0 if out["passed"] else 1)
