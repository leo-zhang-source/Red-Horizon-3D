"""Single guarded Blender process; 600s/3GiB; own-group cleanup and hashes."""
from pathlib import Path
import sys,json,subprocess,time,os,signal,traceback
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/scripts'))
from supervisor_support import parse_ps,stop_owned_group,hash_inputs
sys.path.insert(0,str(ROOT/'tools'))
from blender_workflow_guard import preflight,command_hash
request=json.loads((RUN/'data/registration_preview.json').read_text());registered=json.loads((ROOT/'config/blender_workflow_control.json').read_text())['tasks'][request['task_id']]
assert registered==request['task'];assert command_hash(request['argv']) in registered['commands_sha256']
refs=request['task']['inputs']+request['runtime_inputs'];integrity={'before':hash_inputs(ROOT,refs),'after':None}
with (RUN/'data/input_integrity.json').open('x') as f:json.dump(integrity,f,indent=2)
assert not integrity['before']['mismatches']
log=RUN/'logs/03_blender_preview.log';reason=preflight(ROOT,request['blender_argv'],log,request['task_id']);assert reason is None,reason
with (RUN/'data/supervisor_started.json').open('x') as f:json.dump({'time':time.time(),'seconds_cap':600,'RSS_cap':3*1024**3,'attempt':1},f)
T=time.monotonic();active=None;reason=None;exception=None;peak=0;samples=0;code=None;cleanup=[]
def stop_signal(signum,frame):raise RuntimeError('Supervisor signal '+str(signum))
signal.signal(signal.SIGTERM,stop_signal);signal.signal(signal.SIGINT,stop_signal)
try:
    with log.open('x') as f:
        active=subprocess.Popen(request['blender_argv'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        while active.poll() is None:
            try:
                ps=subprocess.run(['/bin/ps','-axo','pid=,pgid=,rss='],capture_output=True,text=True,timeout=2,check=True);rows=parse_ps(ps.stdout);rss=sum(r[2]*1024 for r in rows if r[1]==active.pid)
                if rss>0:peak=max(peak,rss);samples+=1
                elif active.poll() is None:reason='RSS unavailable in live own group'
            except (ValueError,subprocess.SubprocessError,OSError) as e:reason='RSS supervision unavailable '+repr(e)
            if time.monotonic()-T>600:reason='600second wall cap'
            if peak>3*1024**3:reason='3GiB process-group RSS cap'
            if reason:print('RESOURCE_STOP',reason,file=f,flush=True);break
            time.sleep(.25)
except BaseException as e:exception=traceback.format_exc();reason='supervisor exception '+repr(e)
finally:
    cleanup=stop_owned_group(active)
    if active is not None:code=active.wait()
    if log.exists():print(log.read_text(),flush=True)
    integrity['after']=hash_inputs(ROOT,refs)
    (RUN/'data/input_integrity.json').write_text(json.dumps(integrity,indent=2))
    p=RUN/'data/render_result.json';render=json.loads(p.read_text()) if p.exists() else None
    passed=code==0 and reason is None and render is not None and render['completed'] and not integrity['after']['mismatches']
    result={'exit_code':code,'resource_stop':reason,'exception':exception,'cleanup':cleanup,'seconds':time.monotonic()-T,'sampled_peak_process_group_RSS_bytes':peak if samples else None,'RSS_samples':samples,'interval_seconds':.25,'completed':passed,'inputs_unchanged':not integrity['before']['mismatches'] and not integrity['after']['mismatches'],'retry':False}
    with (RUN/'data/supervisor_result.json').open('x') as f:json.dump(result,f,indent=2)
    print(json.dumps(result),flush=True)
raise SystemExit(0 if passed else 1)
