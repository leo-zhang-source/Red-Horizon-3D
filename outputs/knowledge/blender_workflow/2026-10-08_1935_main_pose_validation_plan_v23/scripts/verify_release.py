from pathlib import Path
import hashlib,json
R=next(p for p in Path(__file__).resolve().parents if (p/"AGENTS.md").exists()); P=Path(__file__).resolve().parents[1]
refs=json.loads((P/"data/inputs.json").read_text()); expected="39fae843d70ee7b9f03a62f9765ac79f00592370ced0b49bf9181d89eb9030a8"
assert refs[0]["sha256"]==expected
for x in refs: assert hashlib.sha256((R/x["path"]).read_bytes()).hexdigest()==x["sha256"],x["path"]
print({"verified_refs":len(refs),"scope":"metadata only; no Blender/numeric/model run"})
