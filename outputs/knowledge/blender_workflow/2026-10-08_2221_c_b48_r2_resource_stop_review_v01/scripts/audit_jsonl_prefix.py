#!/usr/bin/env python3
"""One-pass, bounded JSONL prefix and repeated-field accounting; no geometry."""

from collections import Counter
import hashlib
import json
import resource
import sys
import time
from pathlib import Path


def root():
    for parent in Path(__file__).resolve().parents:
        if (parent / "AGENTS.md").is_file():
            return parent
    raise RuntimeError("AGENTS.md not found")


ROOT = root()
RUN = Path(__file__).resolve().parent.parent
R2 = ROOT / "outputs/art/assets/mantis_lux/2026-10-08_2118_bridge_coherent_numeric_v48/workfiles/registration_r2"
start = time.monotonic()


def budget():
    if time.monotonic() - start >= 300:
        raise TimeoutError("C JSONL audit exceeded 300 seconds")
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024)
    if peak >= 1024 ** 3:
        raise MemoryError("C JSONL audit exceeded 1 GiB")


def encoded_field_size(key, value):
    return len(json.dumps(key, ensure_ascii=True, separators=(",", ":")).encode()) + 1 + len(
        json.dumps(value, ensure_ascii=True, separators=(",", ":")).encode())


numeric = json.loads((R2 / "data/numeric_result.json").read_text())
blocks = numeric["blocks"]
assert len(blocks) == 9
tables = {}
repeated = ("authoritative_inputs", "input_path", "input_sha256", "json_pointer", "status")
first_repeated = {}
field_bytes = Counter()
kinds = Counter()
maximum_line = 0
for table, meta in blocks.items():
    path = R2 / meta["path"]
    h = hashlib.sha256()
    rows = 0
    total = 0
    first_id = last_id = None
    with path.open("rb") as stream:
        for line in stream:
            assert line.endswith(b"\n"), (table, rows + 1, "unterminated line")
            h.update(line)
            total += len(line)
            rows += 1
            row = json.loads(line)
            assert isinstance(row, dict), (table, rows)
            if first_id is None:
                first_id = row.get("id")
            last_id = row.get("id")
            if table == "parameter_segment_pair_coverage":
                kinds[row["kind"]] += 1
                maximum_line = max(maximum_line, len(line))
                for key in repeated:
                    assert key in row, (table, rows, key)
                    if key not in first_repeated:
                        first_repeated[key] = row[key]
                    else:
                        assert row[key] == first_repeated[key], (key, rows, "distinct value")
                    field_bytes[key] += encoded_field_size(key, row[key])
                for key in ("left", "right"):
                    if key in row:
                        field_bytes[key] += encoded_field_size(key, row[key])
            if rows % 1000 == 0:
                budget()
    budget()
    assert total == path.stat().st_size == meta["bytes"], table
    assert rows == meta["records"] and h.hexdigest() == meta["sha256"], table
    tables[table] = {"path": meta["path"], "bytes": total, "complete_jsonl_rows": rows,
                     "sha256": h.hexdigest(), "first_id": first_id, "last_id": last_id}

total_evidence = sum(row["bytes"] for row in tables.values())
assert total_evidence == numeric["first_failure"]["witness"]["total_bytes"] == 287446998
target = tables["parameter_segment_pair_coverage"]
assert target["bytes"] == 268434340 and target["complete_jsonl_rows"] == 220140
assert numeric["counters"]["pair_output_parameter_segment_pair_coverage"] == 220141
assert numeric["counters"]["pair_nodes_parameter_arrangement"] == 220141
assert numeric["counters"]["pair_leaves_parameter_arrangement"] == 30906
assert maximum_line == 54105
assert kinds == {"split_left": 45666, "split_right": 64410, "self_diagonal_or_reversed": 43168,
                 "tested": 30905, "excluded": 35991}
assert sum(kinds.values()) == target["complete_jsonl_rows"]
assert {key: field_bytes[key] for key in repeated} == {
    "authoritative_inputs": 154978560, "input_path": 26857080, "input_sha256": 17831340,
    "json_pointer": 3742380, "status": 11887560}
assert field_bytes["left"] == 4284453 and field_bytes["right"] == 5097053
five_bytes = sum(field_bytes[key] for key in repeated)
assert five_bytes == 215296920
limit = json.loads((R2 / "data/parameters.json").read_text())["limits"]["file_bytes"]
assert limit == 256 * 1024 ** 2 == 268435456
remaining = limit - target["bytes"]
assert remaining == 1116

samples = []
with (R2 / "data/resource_samples.jsonl").open("rb") as stream:
    for line in stream:
        assert line.endswith(b"\n")
        samples.append(json.loads(line))
        budget()
supervisor = json.loads((R2 / "data/supervisor_result.json").read_text())
assert len(samples) == supervisor["samples"] == 151
assert max(row["rss_tree_bytes"] for row in samples if row["child_observed"]) == supervisor["sampled_peak_tree_rss_bytes"] == 92946432
assert all(row["child_observed"] for row in samples)

writer_source = (R2 / "scripts/evidence.py").read_text()
assert writer_source.index("self.reserve(('pair_output_' if 'pair' in table") < writer_source.index("self.check(b['bytes']+size<=self.limits['file_bytes']")
assert "self.streams[table].write(line)" in writer_source
assert "size+addition<=4*1024**2" in writer_source
assert "self.bytes+size<=self.limits['total_bytes']-4*1024**2" in writer_source
total_cap = json.loads((R2 / "data/parameters.json").read_text())["limits"]["total_bytes"] - 4 * 1024 ** 2
total_headroom = total_cap - total_evidence
assert total_headroom > 4 * 1024 ** 2

result = {
    "status": "nine_complete_JSONL_prefixes_match_and_capacity_stop_confirmed",
    "tables": tables,
    "total_evidence_bytes": total_evidence,
    "target_table": "parameter_segment_pair_coverage",
    "target_persisted_rows": target["complete_jsonl_rows"],
    "target_pre_write_reserved_counter": numeric["counters"]["pair_output_parameter_segment_pair_coverage"],
    "pre_write_counter_minus_persisted_rows": numeric["counters"]["pair_output_parameter_segment_pair_coverage"] - target["complete_jsonl_rows"],
    "target_file_bytes": target["bytes"],
    "target_file_limit_bytes": limit,
    "target_remaining_capacity_bytes": remaining,
    "total_evidence_cap_after_metadata_reserve_bytes": total_cap,
    "total_evidence_headroom_at_stop_bytes": total_headroom,
    "single_record_precheck_limit_bytes": 4 * 1024 ** 2,
    "capacity_side_proven": "single_table_file_limit; total headroom exceeds the maximum admitted record size",
    "maximum_complete_line_bytes": maximum_line,
    "target_record_kinds": dict(kinds),
    "repeated_fields_distinct_value_count": {key: 1 for key in repeated},
    "key_value_bytes_excluding_field_separators": dict(field_bytes),
    "five_repeated_field_bytes": five_bytes,
    "five_repeated_field_fraction_of_target_bytes": five_bytes / target["bytes"],
    "resource_sample_count": len(samples),
    "sampled_peak_supervisor_tree_rss_bytes": supervisor["sampled_peak_tree_rss_bytes"],
    "elapsed_seconds": time.monotonic() - start,
    "peak_C_audit_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (1 if sys.platform == "darwin" else 1024),
    "limit": "Valid JSONL persisted prefix only. Attempted row bytes and uncomputed geometry cannot be recovered from this persisted prefix.",
}
(RUN / "data/jsonl_prefix_audit.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
budget()
print(json.dumps({"status": result["status"], "tables": len(tables), "target_rows": target["complete_jsonl_rows"],
                  "attempt_counter": result["target_pre_write_reserved_counter"], "target_bytes": target["bytes"],
                  "five_repeated_bytes": five_bytes, "elapsed_seconds": result["elapsed_seconds"]}, sort_keys=True))
