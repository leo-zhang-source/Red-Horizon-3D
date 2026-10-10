"""Bounded literal-only harness. Does not execute/import production entries."""
import sys,time,os,json,subprocess,selectors
START=time.monotonic();sys.dont_write_bytecode=True
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import runtime_support as U
from execution_support import Observer
RUN=Path(__file__).resolve().parents[1];OUT=RUN/'data/synthetic'/sys.argv[1];OUT.mkdir(exist_ok=False)
l=json.loads((RUN/'data/parameters.json').read_text())['limits'];l.update(supervisor_seconds=285,early_rss_bytes=805306368,hard_rss_bytes=1073741824,evidence_total_bytes=67108864,metadata_reserve_bytes=4194304)
o=Observer(RUN,l,os.getppid(),START,OUT/'resources.jsonl');p=None;failure=None
try:
 o.start_thread();env=os.environ.copy();env['PYTHONDONTWRITEBYTECODE']='1';env['PYTHONHASHSEED']='0'
 p=subprocess.Popen([sys.executable,'-I','-S','-B',str(RUN/'scripts/synthetic_checks.py'),str(OUT)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT,start_new_session=True,env=env);o.worker=p
 sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);total=0
 with (OUT/'child.log').open('xb',buffering=0) as f:
  while sel.get_map():
   o.check()
   for key,mask in sel.select(.02):
    raw=os.read(key.fd,4096)
    if not raw:sel.unregister(key.fileobj);continue
    total+=len(raw)
    if total>1048576:raise RuntimeError('literal child log exceeds1MiB')
    f.write(raw);sys.stdout.buffer.write(raw);sys.stdout.flush()
 p.wait(timeout=.5)
 if p.returncode:raise RuntimeError('literal child exit '+str(p.returncode))
except BaseException as e:failure=repr(e)
finally:
 try:cleanup=U.cleanup(p)
 except BaseException as e:failure=failure or repr(e)
 try:o.stop();o.sample()
 except BaseException as e:failure=failure or repr(e)
 (OUT/'supervision.json').write_text(json.dumps({'failure':failure,'elapsed':time.monotonic()-START,'samples':o.samples,'peak_tree_RSS':o.peak,'max_gap':o.max_gap,'unobserved_peak_limitation':True,'actual_geometry_used':False,'production_entry_executed':False},indent=2)+'\n')
print(json.dumps({'synthetic_status':'failed' if failure else 'passed','failure':failure,'elapsed':time.monotonic()-START}));raise SystemExit(2 if failure else 0)
