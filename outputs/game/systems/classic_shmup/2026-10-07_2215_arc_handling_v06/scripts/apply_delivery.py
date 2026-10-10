"""Reapply the frozen, verified v05 source; refuses to replace unrelated later edits."""
from pathlib import Path
import json,hashlib,shutil
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
old=json.loads((RUN/'data/input_hashes.json').read_text())
new=json.loads((RUN/'data/delivered_hashes.json').read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for name,digest in new.items():
 src=RUN/'backups/delivered_source'/name;dst=ROOT/'godot_project'/name
 assert sha(src)==digest,name+' frozen delivery mismatch'
 assert not dst.exists() or sha(dst) in [digest,old.get('godot_project/'+name)],name+' contains subsequent edits'
for name in new:
 dst=ROOT/'godot_project'/name;dst.parent.mkdir(parents=True,exist_ok=True)
 shutil.copy2(RUN/'backups/delivered_source'/name,dst)
print('Verified v05 sources applied. Reimport in Godot before F6.')
