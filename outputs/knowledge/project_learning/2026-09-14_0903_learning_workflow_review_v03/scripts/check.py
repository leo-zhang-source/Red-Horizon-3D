from pathlib import Path
import hashlib,json
root=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
b=Path(__file__).resolve().parent.parent
manifest=json.loads((b/'data/input_manifest.json').read_text())
checks={}
for item in manifest:
    p=Path(item['path'])
    if p.name=='AUTOMATIC_WORKFLOW.md':continue
    checks['unchanged:'+str(p)]=hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
s=(root/'docs/learning/AUTOMATIC_WORKFLOW.md').read_text()
checks['document_matches_daily_schedule']='每天上午 09:00' in s and '3. **每小时自动归档。**' not in s
checks['runtime_capture_registered']='ProjectErrorCapture="*res://diagnostics/error_capture.gd"' in (root/'godot_project/project.godot').read_text()
(b/'data/check.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(checks,ensure_ascii=False))
assert all(checks.values()),'documentation review failed'
