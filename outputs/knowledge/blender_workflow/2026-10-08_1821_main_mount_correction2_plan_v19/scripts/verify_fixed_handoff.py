from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"AGENTS.md").exists())
B=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1821_main_mount_correction2_v38"
P=Path(__file__).resolve().parents[1]
f=B/"data/fixed_handoff.json"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert sha(f)=="8f7b40be1cd40993c8d85e40c61522b8ba1afa172dc36f8c79375b6967f5a44d"
d=json.loads(f.read_text());refs=d["files"]+d["inputs"]
for r in refs:
 p=ROOT/r["path"]
 assert sha(p)==r["sha256"],str(p)
assert sha(ROOT/d["candidate"]["path"])==d["candidate"]["sha256"]
out={"handoff":{"path":str(f.relative_to(ROOT)),"sha256":sha(f)},"files":len(d["files"]),"inputs":len(d["inputs"]),"verified":len(refs),"candidate":d["candidate"],"scope":"hash integrity only; failed motion gate remains; no model or numerical checks executed"}
(P/"data/P_fixed_failure_packet_verification.json").write_text(json.dumps(out,indent=2)+"\n")
print(json.dumps(out,indent=2))
