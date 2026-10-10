"""Validate completed C B53 packet and emit hashes for P."""
import hashlib
import json
from pathlib import Path
import resource
import signal

signal.alarm(300)
batch = Path(__file__).resolve().parents[1]
read = lambda name: json.loads((batch / name).read_text())
audit = read("data/static_audit.json")
examples = read("data/literal_counterexamples.json")
assessment = read("data/assessment.json")
state = read("data/state.json")
metadata = read("data/registry_metadata.json")
assert all(audit["checks"].values()) and not audit["binding_mismatches"]
assert examples["after_explicit_legacy_projection_equals_old_json_value"]
assert not examples["direct_expand_equals_old_json_value"]
assert len(assessment["normative_definition_gaps"]) == 5
assert state["status"] == metadata["status"] == "complete"
assert metadata["version"] == "v01" and metadata["primary_outputs"][0] == "reports/B53_PROTOCOL_REVIEW.md"
assert not assessment["production_numeric_or_model_run_by_C"]
files = ["reports/B53_PROTOCOL_REVIEW.md", "data/static_audit.json", "data/literal_counterexamples.json", "data/assessment.json", "data/state.json", "data/registry_metadata.json"]
hashes={}
for name in files:
    p=batch/name
    assert p.is_file() and p.stat().st_size>0
    hashes[name]=hashlib.sha256(p.read_bytes()).hexdigest()
assert sum((batch/name).stat().st_size for name in ("data/literal_counterexamples.json",)) < 64*1024**2
assert resource.getrusage(resource.RUSAGE_SELF).ru_maxrss < 1024**3
print(json.dumps({"status":"verified", "files":hashes},ensure_ascii=False,indent=2))
