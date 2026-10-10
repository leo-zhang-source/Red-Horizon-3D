"""Independent read-only B53 binding, AST, budget and literal-semantic audit."""
import ast
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import resource
import signal

signal.alarm(300)
ROOT = Path(__file__).resolve().parents[5]
assert (ROOT / "AGENTS.md").is_file()
B53 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2233_evidence_protocol_proposal_v53"
P34 = ROOT / "outputs/knowledge/blender_workflow/2026-10-08_2233_evidence_protocol_revision_plan_v34"
OLD = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48/workfiles/registration_r2/scripts"
OUT = Path(__file__).resolve().parents[1] / "data/static_audit.json"

def read(path): return json.loads(path.read_text())
def sha(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for b in iter(lambda: f.read(1024 * 1024), b""):
            h.update(b)
    return h.hexdigest()

fixed = read(B53 / "data/fixed_handoff.json")
bindings = []
for group in ("files", "external_inputs"):
    for item in fixed[group]:
        p = Path(item["path"])
        if not p.is_absolute(): p = ROOT / p
        actual = sha(p) if p.is_file() else None
        bindings.append({"group": group, "path": item["path"], "match": actual == item["sha256"]})

emits = {}
dynamic = []
pair_calls = []
scanned = []
for path in sorted(OLD.glob("*.py")):
    source = path.read_text()
    tree = ast.parse(source, filename=path.name)
    scanned.append(path.name)
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call): continue
        if isinstance(node.func, ast.Attribute) and node.func.attr == "emit":
            first = node.args[0] if node.args else None
            if isinstance(first, ast.Constant) and isinstance(first.value, str):
                emits.setdefault(first.value, []).append((path.name, node.lineno))
            else:
                dynamic.append((path.name, node.lineno))
        if isinstance(node.func, ast.Name) and node.func.id == "pair_tree":
            pair_calls.append((path.name, node.lineno))

old_audit = read(B53 / "data/static_audit.json")
budget = read(B53 / "data/budget_ledger.json")
schema = read(B53 / "data/schema.json")
inherited = read(P34 / "data/inherited_limits.json")["limits"]
synthetic = read(B53 / "data/synthetic_results.json")
matrix = read(B53 / "data/validation_matrix.json")
tables = budget["logical_tables"]
R, M, F, T = budget["record_bytes"], budget["per_table_metadata_reserved_bytes"], inherited["file_bytes"], inherited["total_bytes"]
by_name = {row["table"]:row for row in tables}
count_old_rule = {name:(inherited["pair_limit"] if "pair" in name else inherited["events"]) for name in emits}
maxima = {name:row["maximum_rows"] for name,row in by_name.items()}

# A literal Fraction shows which domain an equivalence statement has to name.
literal = Fraction(1, 2)
old_json_decoded = json.loads(json.dumps({"v":literal}, default=lambda x: [str(x.numerator),str(x.denominator)]))
ep1_untyped = {"v": Fraction(1, 2)}
legacy_projected = json.loads(json.dumps(ep1_untyped, default=lambda x: [str(x.numerator),str(x.denominator)]))

checks = {
    "fixed_self_sha": sha(B53 / "data/fixed_handoff.json") == "446efd77e86d0fdc6dec02e11d196f55fcb0a3003a6abdd3faa96d28bbaec79b",
    "46_plus_36_bound": len(fixed["files"]) == 46 and len(fixed["external_inputs"]) == 36,
    "all_82_hashes": len(bindings) == 82 and all(r["match"] for r in bindings),
    "66_tables_independent_AST": len(emits) == len(by_name) == 66 and set(emits) == set(by_name) and not dynamic,
    "6_pair_tree_calls_independent_AST": len(pair_calls) == len(budget["pair_tree_calls"]) == 6 and sorted(pair_calls) == sorted((r["script"],r["line"]) for r in budget["pair_tree_calls"]),
    "all_emit_locations_match_B_static": {name:sorted(emits[name]) for name in emits} == {r["table"]:sorted((loc["script"],loc["line"]) for loc in r["locations"]) for r in old_audit["tables"]},
    "old_count_rule_not_relaxed": all(maxima[name] <= count_old_rule[name] for name in emits),
    "budget_table_rows_and_sum": all(row["independent_maximum_demand_bytes"] == M + row["maximum_rows"] * R and row["allowed_logical_table_bytes"] == F for row in tables) and sum(row["independent_maximum_demand_bytes"] for row in tables) == budget["independent_demand_sum_bytes"] == 107545641353216,
    "budget_reserve_and_remaining": budget["all_table_metadata_plus_global_reserved_bytes"] == (66+1)*M == 281018368 and budget["remaining_shared_row_and_scratch_budget_bytes"] == T-(66+1)*M == 1866465280,
    "original_limits_retained": inherited["fraction_bits"] == 2048 and inherited["worker_seconds"] == 1680 and inherited["supervisor_seconds"] == 1740 and inherited["overall_seconds"] == 1800 and inherited["early_rss_bytes"] == 6*1024**3 and inherited["overall_rss_bytes"] == 8*1024**3 and inherited["rss_poll_seconds"] == 0.1,
    "geometry_budget_retained": budget["geometry_errors_m"] == {"geometry":"1/50000","storage":"1/12500","total":"1/10000","Eeval":None},
    "schema_five_fields_and_row_exclusion": len(schema["binding_keys"]) == 5 and set(schema["binding_keys"]) == {"authoritative_inputs","input_path","input_sha256","json_pointer","status"} and len(schema["row_keys"]) == 6 and schema["row_sha_excludes"] == ["sha256"],
    "69_synthetic_claim_internal_consistency": len(synthetic["checks"]) == synthetic["passed"] == matrix["passed"] == 69 and synthetic["failed"] == matrix["failed"] == 0 and all(r["passed"] is True for r in synthetic["checks"]) and all(r["passed"] is True for r in matrix["checks"]) and [r["name"] for r in synthetic["checks"]] == [r["name"] for r in matrix["checks"]],
    "legacy_fraction_projection_example": old_json_decoded == legacy_projected and old_json_decoded != ep1_untyped,
}
peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
assert peak < 1024**3, peak
result = {
    "scope": "stream-hash documents, AST source text, arithmetic and tiny literal only; no production import or geometry",
    "counts": {"bound_files":len(fixed["files"]),"external_inputs":len(fixed["external_inputs"]),"scanned_python_files":len(scanned),"tables":len(emits),"emit_sites":sum(map(len,emits.values())),"dynamic_emit_sites":len(dynamic),"pair_tree_calls":len(pair_calls),"synthetic_checks_claimed":len(synthetic["checks"])},
    "checks": checks,
    "binding_mismatches": [r for r in bindings if not r["match"]],
    "unbound_scanned_files": sorted(set(scanned) - {Path(r["path"]).name for r in fixed["external_inputs"] if r["path"].endswith(".py")}),
    "old_fraction_literal": {"old_json_decoded":old_json_decoded,"EP1_untyped_repr":repr(ep1_untyped),"legacy_projection_equal":old_json_decoded==legacy_projected,"direct_untyped_equal":old_json_decoded==ep1_untyped},
    "peak_rss_bytes_macos": peak
}
OUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")
print(json.dumps({"counts":result["counts"],"checks":checks,"binding_mismatches":result["binding_mismatches"],"peak_rss_bytes_macos":peak},ensure_ascii=False,indent=2))
assert all(checks.values()), "binding, AST or budget discrepancy"
