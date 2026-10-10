"""Validate C review deliverables and print immutable hashes for P handoff."""
import hashlib
import json
from pathlib import Path

batch = Path(__file__).resolve().parents[1]
read = lambda name: json.loads((batch / name).read_text())
audit = read("data/static_audit.json")
conditions = read("data/definition_conditions.json")
visual = read("data/visual_receipt.json")
state = read("data/state.json")
metadata = read("data/registry_metadata.json")
assert all(audit["checks"].values()) and not audit["binding_mismatches"]
assert len(visual["viewed"]) == 7
assert conditions["representation"]["status"].startswith("Conflict")
assert state["status"] == metadata["status"] == "complete"
assert metadata["version"] == "v01" and metadata["primary_outputs"][0] == "reports/B52_STATIC_REVIEW.md"
files = ["reports/B52_STATIC_REVIEW.md", "data/static_audit.json", "data/definition_conditions.json", "data/visual_receipt.json", "data/state.json", "data/registry_metadata.json"]
result = {}
for item in files:
    p = batch / item
    assert p.is_file() and p.stat().st_size > 0
    result[item] = hashlib.sha256(p.read_bytes()).hexdigest()
print(json.dumps({"status": "verified", "files": result}, ensure_ascii=False, indent=2))
