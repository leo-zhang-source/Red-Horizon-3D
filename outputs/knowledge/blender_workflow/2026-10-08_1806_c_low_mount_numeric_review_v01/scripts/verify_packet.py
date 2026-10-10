"""C independently verifies frozen B34 packet and referenced input bytes."""
import hashlib,json
from pathlib import Path
RUN=Path(__file__).resolve().parent.parent
ROOT=next(p for p in RUN.parents if (p/"AGENTS.md").is_file())
PATH=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34/data/fixed_handoff.json"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
d=json.loads(PATH.read_text())
rows=[]
for key in ("files","inputs"):
    for r in d[key]:
        p=ROOT/r["path"]
        actual=sha(p) if p.is_file() else None
        rows.append({"kind":key,"path":r["path"],"expected":r["sha256"],"actual":actual,"match":r["sha256"]==actual})
checks={"handoff_sha":sha(PATH)=="01debf45c09374397ffac578dd502134dc5cf52fab4a5a0cf20927b55e625b4c",
        "70_files":len(d["files"])==70 and all(r["match"] for r in rows if r["kind"]=="files"),
        "20_inputs":len(d["inputs"])==20 and all(r["match"] for r in rows if r["kind"]=="inputs"),
        "one_numeric_layout_no_model":d["layout_variants_tested"]==1 and d["model_files_created"]==0 and d["attempts_consumed"]==0 and d["P02_remaining"]==2 and d["review_status"].endswith("no modeling release"),
        "old_B24_B31_packet_hashes":all(sha(ROOT/r["packet"])==r["sha256"] for r in d["prior_fixed_packages_unchanged"]),
        "no_model_deliverable":all(not r["path"].endswith((".blend",".glb",".fbx")) for r in d["files"])}
out={"checks":checks,"passed":all(checks.values()),"rows":rows,"mismatches":[r for r in rows if not r["match"]]}
(RUN/"data/packet_audit.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps({"passed":out["passed"],"checks":checks,"mismatch_count":len(out["mismatches"])}))
raise SystemExit(0 if out["passed"] else 1)
