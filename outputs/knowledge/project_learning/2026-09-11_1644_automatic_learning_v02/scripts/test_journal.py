from pathlib import Path
import json,subprocess,sys
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
B=Path(__file__).resolve().parent.parent
store=B/'data/journal_fixture';runtime=B/'data/runtime_fixture'
store.mkdir(exist_ok=True);runtime.mkdir(exist_ok=True)
registry=json.loads((ROOT/'docs/run_registry.json').read_text())
(store/'state.json').write_text(json.dumps({'seen':[],'runs':list(registry['runs'])}))
base=[sys.executable,str(ROOT/'tools/project_journal.py'),'--store',str(store)]
log=B/'data/expected_command_failure.txt'
r=subprocess.run(base+['run','--log',str(log),'--',sys.executable,'-c',"import sys; print('ERROR: fixture command failed'); sys.exit(7)"],capture_output=True,text=True)
assert r.returncode==7,r.stdout+r.stderr
text=(store/'ERROR_LOG.md').read_text();assert 'fixture command failed' in text and 'exit_code=7' in text
(runtime/'runtime_errors.jsonl').write_text(json.dumps({'project':'Red Horizon 3D','file':'fixture.gd','line':4,'type':2,'message':'fixture runtime failure'})+'\n')
for _ in range(2):
 r=subprocess.run(base+['sync','--runtime-dir',str(runtime)],capture_output=True,text=True);assert r.returncode==0,r.stderr
text=(store/'ERROR_LOG.md').read_text();assert text.count('fixture runtime failure')==1
r=subprocess.run(base+['record','--kind','lesson','--title','fixture lesson','--detail','Evidence-based completion lesson','--evidence',str(log)],capture_output=True,text=True);assert r.returncode==0
assert 'Evidence-based completion lesson' in (store/'LESSONS.md').read_text()
(B/'data/journal_test.json').write_text(json.dumps({'checks':5,'failures':[],'verified':['nonzero exit preserved','error markdown written','runtime sync written','dedup on resync','lesson markdown written']},indent=2))
# One physical log accessed through relative and absolute runtime directories.
log2=runtime/'godot_alias.log'
rel=log2.relative_to(ROOT)
r=subprocess.run(base+['run','--log',str(rel),'--',sys.executable,'-c',"print('ERROR: alias fixture')"],capture_output=True,text=True)
assert r.returncode==0,r.stderr
for path in [runtime,runtime.relative_to(ROOT)]:
 r=subprocess.run(base+['sync','--runtime-dir',str(path)],capture_output=True,text=True)
 assert r.returncode==0,r.stderr
assert (store/'ERROR_LOG.md').read_text().count('alias fixture')==1
# Historical relative identity is recognized without another MD entry.
import hashlib
legacy=runtime/'godot_legacy.log';line='ERROR: historical alias fixture'
legacy.write_text(line+'\n')
state=json.loads((store/'state.json').read_text())
state['seen'].append(hashlib.sha256(('log:'+str(legacy.relative_to(ROOT))+':'+line).encode()).hexdigest())
(store/'state.json').write_text(json.dumps(state))
r=subprocess.run(base+['sync','--runtime-dir',str(runtime)],capture_output=True,text=True)
assert r.returncode==0,r.stderr
assert 'historical alias fixture' not in (store/'ERROR_LOG.md').read_text()
(B/'data/journal_test.json').write_text(json.dumps({'checks':7,'failures':[],'verified':['failed exit7','error MD','runtime sync','resync dedup','lesson MD','relative/absolute aliases','legacy ID compatibility']},indent=2))
print('JOURNAL_TEST_PASS 7')
