"""C read-only audit of P18/B37 saved execution stage and resource claims."""
import json
from collections import Counter
from pathlib import Path

RUN = Path(__file__).resolve().parent.parent
ROOT = next(p for p in RUN.parents if (p / "AGENTS.md").is_file())
B = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_1755_shield_full_domain_numeric_v37"
data = B / "data"
source = json.loads((ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json").read_text())
proposal = json.loads((ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json").read_text())
bridge = json.loads((ROOT / "outputs/art/assets/mantis_lux/2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json").read_text())
typed = json.loads((data / "typed_intersections.json").read_text())
inventory = json.loads((data / "raw_source_inventory.json").read_text())
static = json.loads((data / "static_inventory.json").read_text())
graph = json.loads((data / "graph_B26.root.1.json").read_text())
failure = json.loads((data / "first_failure.json").read_text())
state = json.loads((data / "state.json").read_text())
watchdog = json.loads((data / "watchdog_result.json").read_text())
started = json.loads((data / "execution_started.json").read_text())
checks_record = json.loads((data / "checks.json").read_text())
log10 = json.loads((B / "logs/10_single_numeric_execution.log").read_text())
parts = [p for plate in proposal["plates"].values() for p in plate["parts"]]
source_count = sum(len(x["triangles"]) for x in source.values())
kind_counts = Counter(x["kind"] for x in typed)
projection_types = Counter(x["projection"]["type"] for x in inventory)
intersection_types = Counter(x["intersection"]["type"] for x in typed)
samples = watchdog["recent_samples"]
files = {p.name for p in data.iterdir() if p.is_file()}
checks = {
    "frozen_inputs_scope_4_87_12_1840": len(parts) == 4 and sum(len(p["source_pieces"]) for p in parts) == 87 and sum(len(p["feet"]) for p in parts) == 12 and len(bridge["surfaces"]) == 1840,
    "all_raw_3863_saved_including_436_lines": source_count == len(inventory) == 3863 and projection_types["Polygon"] == 3427 and projection_types["LineString"] == 436,
    "all_15539_typed_intersections_saved": len(typed) == 4 * source_count + 87 and kind_counts["raw_source"] == 4 * source_count and kind_counts["source_piece"] == 87,
    "root_graph_saved_full_counts": graph["stats"] == {"original_segments": 342, "intersection_candidates": 7327, "nodes": 867, "edges": 1766, "cycles": 901, "cells": 900},
    "only_root_graph_no_mapped_or_compiled": "graph_B26.root.1.json" in files and not any(n.startswith(("graph_B26.inner", "owned_graph_", "mapping_", "mapped_heights_", "source_domain_", "compiled_mesh")) for n in files),
    "only_inventory_pass_recorded": len(checks_record) == 1 and checks_record[0]["check"] == "full_inventory" and checks_record[0]["status"] == "pass",
    "worker_failed_at_owner_check": failure["code"] == "uncovered_atomic_cell" and failure["part"] == "B26.root.1" and failure["detail"]["cell"] == "cell.000001" and state["exception"] == "RuntimeError('uncovered_atomic_cell')" and "check(bool(owners)" in state["traceback"],
    "single_started_numeric_no_model": started["numeric_execution"] == state["numeric_executions"] == 1 and started["model_budget"] == state["model_executions"] == 0,
    "worker_exit_not_watchdog_stop": watchdog["status"] == "worker_failed" and watchdog["worker_exit_code"] == 1 and watchdog["stop"] is None and watchdog["termination_events"] == [] and log10 == watchdog,
    "resource_samples_are_bounded_not_kernel_peak": watchdog["rss_samples"] == len(samples) == 19 and max(x["tree_rss_bytes"] for x in samples) == watchdog["peak_tree_rss_bytes_sampled"] == 125730816 and watchdog["elapsed_seconds"] == 2.309480625 and watchdog["peak_tree_rss_bytes_sampled"] < watchdog["ceiling_tree_rss_bytes"] and watchdog["elapsed_seconds"] < watchdog["ceiling_seconds"],
    "no_input_mismatches": watchdog["input_mismatches_before"] == watchdog["input_mismatches_after"] == [],
}
out = {"checks": checks, "passed": all(checks.values()), "typed_intersections": {"count": len(typed), "kind_counts": dict(kind_counts), "top_level_types": dict(intersection_types)}, "raw_projection_types": dict(projection_types), "graph_stats": graph["stats"], "saved_data_filenames": sorted(files), "resource": {"elapsed_seconds": watchdog["elapsed_seconds"], "sampled_peak_tree_rss_bytes": watchdog["peak_tree_rss_bytes_sampled"], "rss_samples": watchdog["rss_samples"], "stop": watchdog["stop"]}, "limit": "Saved-stage audit only; not a replay of unexecuted full-domain, float32, feet, bridge, or model checks."}
(RUN / "data/execution_audit.json").write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n")
print(json.dumps({"passed": out["passed"], "checks": checks, "typed_types": out["typed_intersections"]["top_level_types"]}, ensure_ascii=False))
raise SystemExit(0 if out["passed"] else 1)
