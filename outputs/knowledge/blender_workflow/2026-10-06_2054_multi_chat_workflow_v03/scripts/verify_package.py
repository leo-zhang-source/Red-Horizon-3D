import json,hashlib,re
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
manifest=json.loads((RUN/'data/input_manifest.json').read_text());checks=[]
def ck(n,p,d=None):checks.append({'name':n,'passed':bool(p),'detail':d})
changed=[n for n,h in manifest['protected'].items() if not (ROOT/n).is_file() or hashlib.sha256((ROOT/n).read_bytes()).hexdigest()!=h]
ck('model assets and runtime unchanged',not changed,{'count':len(manifest['protected']),'changed':changed})
# Non-modelling project instructions are out of scope and must remain byte-identical.
old=(RUN/'backups/AGENTS.md').read_text();new=(ROOT/'AGENTS.md').read_text()
a='## Blender 大型复杂建模工作流';b='## 错误与经验自动留档'
ck('other AGENTS sections unchanged',old.split(a)[0]==new.split(a)[0] and old.split(b)[1]==new.split(b)[1])
skill=Path(next(n for n in manifest['edited_inputs'] if n.endswith('/blender-modular-workflow/SKILL.md'))).parent
files=[ROOT/'AGENTS.md',ROOT/'docs/BLENDER_MODELING_PLAN.md',ROOT/'docs/MANTIS_ORIENTATION.md',ROOT/'outputs/art/assets/mantis_lux/2026-10-06_2021_orientation_fix_v06/reports/PLAN.md',skill/'SKILL.md',skill/'references/project-records.md',skill/'references/multi-chat-production.md']
missing=[]
for p in files:
 for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)',p.read_text()):
  if '://' in link or link.startswith('#'):continue
  target=link.split('#')[0].strip('<>')
  if not (p.parent/target).exists():missing.append({'file':str(p),'link':link})
ck('all maintained Markdown links resolve',not missing,missing)
different=[]
for p in (RUN/'exports/blender-modular-workflow').rglob('*'):
 if p.is_file():
  local=skill/p.relative_to(RUN/'exports/blender-modular-workflow')
  if not local.is_file() or p.read_bytes()!=local.read_bytes():different.append(str(p))
ck('archived skill equals installed skill',not different,different)
for n,rec in manifest['edited_inputs'].items():ck('backup '+Path(n).name,hashlib.sha256((RUN/rec['backup']).read_bytes()).hexdigest()==rec['sha256'])
r={'passed':all(c['passed'] for c in checks),'checks':checks,'document_sha256':{str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'scope':'Document/package integrity only; not actual modelling or live multi-chat production.'}
(RUN/'data/package_check.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps(r,ensure_ascii=False,indent=2));assert r['passed']
