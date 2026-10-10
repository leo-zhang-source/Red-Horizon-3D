from pathlib import Path
import json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
d=json.loads((R/'data/inspect_registration.json').read_text());d['task_id']='B16_core_render_r3_readonly';d['argv'][-1]=str((R/'scripts/render_core_readonly.py').relative_to(ROOT));d['task']['commands_sha256']=[hashlib.sha256(json.dumps(d['argv'],ensure_ascii=False,separators=(',',':')).encode()).hexdigest()]
d['task']['inputs']=[x for x in d['task']['inputs'] if not x['path'].endswith('inspect_core.py')];p=R/'scripts/render_core_readonly.py';d['task']['inputs'].append({'path':str(p.relative_to(ROOT)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest()});d['review_note']='Read-only inspection renders of fixed R3. Temporary cameras/render settings only; no geometry/material/light/hide changes; no save. Five views, original lights. Heavy slot required.'
(R/'data/render_registration.json').write_text(json.dumps(d,ensure_ascii=False,indent=2))
