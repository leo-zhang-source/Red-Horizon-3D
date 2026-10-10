"""One registered pure-JSON preflight. All bindings checked, total 300s/3GiB."""
from pathlib import Path
import sys,json,subprocess,time,os,signal,traceback,hashlib
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_2011_main_physical_checks_v43/scripts'))
from supervisor_support import parse_ps,stop_owned_group,hash_inputs
request=json.loads((RUN/'data/registration_neutral_r2.json').read_text());registered=json.loads((ROOT/'config/blender_workflow_control.json').read_text())['tasks'][request['task_id']]
assert registered==request['task']
for argv in [request['argv'],request['worker_argv']]:assert hashlib.sha256(json.dumps(argv,ensure_ascii=False,separators=(',',':')).encode()).hexdigest() in registered['commands_sha256']
refs=request['task']['inputs']+request['runtime_inputs'];integrity={'before':hash_inputs(ROOT,refs),'after':None}
with (RUN/'data/input_integrity.json').open('x') as f:json.dump(integrity,f,indent=2)
assert not integrity['before']['mismatches']
with (RUN/'data/supervisor_started.json').open('x') as f:json.dump({'time':time.time(),'seconds_cap':300,'RSS_cap':3*1024**3,'attempt':1,'Blender_runs':0},f)
T=time.monotonic();active=None;reason=None;exception=None;peak=0;samples=0;code=None;cleanup=[];log=RUN/'logs/06_neutral_worker_r2.log'
def stop_signal(signum,frame):raise RuntimeError('Supervisor signal '+str(signum))
signal.signal(signal.SIGTERM,stop_signal);signal.signal(signal.SIGINT,stop_signal)
try:
    with log.open('x') as f:
        active=subprocess.Popen(request['worker_argv'],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1'})
        while active.poll() is None:
            try:
                ps=subprocess.run(['/bin/ps','-axo','pid=,pgid=,rss='],capture_output=True,text=True,timeout=2,check=True);rows=parse_ps(ps.stdout);rss=sum(r[2]*1024 for r in rows if r[1]==active.pid)
                if rss>0:peak=max(peak,rss);samples+=1
                elif active.poll() is None:reason='RSS unavailable in live own group'
            except (ValueError,subprocess.SubprocessError,OSError) as e:reason='RSS supervision unavailable '+repr(e)
            if time.monotonic()-T>295:reason='295second worker cap reserves cleanup within300'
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
    p=RUN/'data/neutral_result.json';result=json.loads(p.read_text()) if p.exists() else None
    auditpath=RUN/'data/independent_audit.json';audit=json.loads(auditpath.read_text()) if auditpath.exists() else None
    intact=not integrity['before']['mismatches'] and not integrity['after']['mismatches']
    finishedpath=RUN/'data/worker_finished.json';finished=json.loads(finishedpath.read_text()) if finishedpath.exists() else None
    qualified=finished is not None and finished['qualification_passed'] and finished['within_deadline'] and code==0 and reason is None and result is not None and result['status']=='neutral_surface_preflight_pass' and intact and audit is not None and audit['status']=='limited_independent_arithmetic_checks_passed'
    record={'exit_code':code,'resource_stop':reason,'exception':exception,'cleanup':cleanup,'seconds':time.monotonic()-T,'sampled_peak_process_group_RSS_bytes':peak if samples else None,'RSS_samples':samples,'interval_seconds':.25,'qualification_passed':qualified,'worker_status':result['status'] if result else None,'worker_finished':finished,'inputs_unchanged':intact,'retry':False,'Blender_runs':0}
    with (RUN/'data/supervisor_result.json').open('x') as f:json.dump(record,f,indent=2)
    print(json.dumps(record),flush=True)
raise SystemExit(0 if qualified else 2)
