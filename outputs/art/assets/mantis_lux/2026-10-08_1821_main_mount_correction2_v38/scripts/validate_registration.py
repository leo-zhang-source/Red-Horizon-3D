from pathlib import Path
import ast,json,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
r=json.loads((RUN/'data/registration_build.json').read_text());fail=[]
for v in r['task']['inputs']:
 if hashlib.sha256((ROOT/v['path']).read_bytes()).hexdigest()!=v['sha256']:fail.append(v['path'])
scripts=list((RUN/'scripts').glob('*.py'))
for s in scripts:ast.parse(s.read_text())
print('BOUND_INPUTS',len(r['task']['inputs']),'FAILED',fail,'AST_ONLY_SCRIPTS',len(scripts));print('REQUEST_SHA',hashlib.sha256((RUN/'data/registration_build.json').read_bytes()).hexdigest());assert not fail
