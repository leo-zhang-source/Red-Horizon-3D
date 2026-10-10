from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/"AGENTS.md").exists());P=Path(__file__).resolve().parents[1];B=ROOT/"outputs/art/assets/mantis_lux/2026-10-08_1921_shield_finite_execution_v41"
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(1048576),b""):h.update(c)
 return h.hexdigest()
f=B/"data/final_handoff.json";assert sha(f)=="882fcc94776735bdaaefe7cf855cf125a92cb1e23af47c612a2d51033defbd88";d=json.loads(f.read_text());refs=d["files"]+d["inputs"]
for r in refs:assert sha(ROOT/r["path"])==r["sha256"],r["path"]
out={"handoff_sha256":sha(f),"files":len(d["files"]),"inputs":len(d["inputs"]),"verified":len(refs),"scope":"hash only; B bridge target failure pending independent diagnosis"};(P/"data/P_B41_fixed_packet_verification.json").write_text(json.dumps(out,indent=2)+"\n");print(out)
