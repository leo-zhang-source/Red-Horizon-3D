from pathlib import Path
import hashlib,json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"AGENTS.md").exists());P=Path(__file__).resolve().parents[1];B=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1935_main_pose_validation_v42"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(1048576),b""):h.update(c)
 return h.hexdigest()
f=B/"data/fixed_handoff.json";assert sha(f)=="fbefda77e05e6c5eb3ca8d13dedcc5f19411355b9bc02044679bca51109537fa";d=json.loads(f.read_text());refs=d["files"]+d["inputs"]
for r in refs:assert sha(ROOT/r["path"])==r["sha256"],r["path"]
out={"handoff_sha256":sha(f),"files":len(d["files"]),"inputs":len(d["inputs"]),"verified":len(refs),"scope":"hash integrity only; B actual pose pass not C acceptance"};(P/"data/P_B42_packet_verification.json").write_text(json.dumps(out,indent=2)+"\n");print(out)
