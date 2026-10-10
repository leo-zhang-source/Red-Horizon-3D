"""One bounded P-registered read-only sequence; stop at first failed stage or resource cap."""
from pathlib import Path
import sys,json,hashlib,subprocess,time,resource,os,signal
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
request=json.loads((RUN/'data/registration_actual_checks.json').read_text())
for r in request['task']['inputs']:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
assert not (RUN/'data/actual_check_sequence_started.json').exists(),'No automatic rerun'
limits={'per_stage_seconds':300,'total_seconds':1200,'child_RSS_bytes':3*1024**3,'sample_interval_seconds':.25,'termination_grace_seconds':3,'estimate_seconds':[120,360],'estimate_peak_RSS_bytes':1536*1024**2}
(RUN/'data/actual_check_sequence_started.json').write_text(json.dumps({'time':time.time(),'candidate_sha256':request['candidate_sha256'],'read_only':True,'resource_limits':limits},indent=2))
steps=['check_self_intersections.py','check_motion_actual.py','check_exact_source_coverage.py','check_interfaces.py','check_external_samples.py','continuous_envelope.py','containment_check.py','frame_source_exact.py','source_motion_conservative.py','check_entry_clearance.py'];results=[];T=time.monotonic()
for idx,name in enumerate(steps):
 log=RUN/'logs'/('numeric_%02d_'%idx+name.removesuffix('.py')+'.log');assert not log.exists();start=time.monotonic();peak=0;rss_samples=0;reason=None
 with log.open('x') as f:
  p=subprocess.Popen([sys.executable,str(RUN/'scripts'/name)],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True)
  while p.poll() is None:
   now=time.monotonic()
   try:
    measurement=subprocess.run(['/bin/ps','-o','rss=','-p',str(p.pid)],capture_output=True,text=True,timeout=2)
    if measurement.returncode==0 and measurement.stdout.strip():
     measured=int(measurement.stdout.strip())*1024
     if measured>0:peak=max(peak,measured);rss_samples+=1
     elif p.poll() is None:reason='RSS supervision unavailable: live process zero RSS'
    elif p.poll() is None:reason='RSS supervision unavailable'
   except (ValueError,subprocess.TimeoutExpired):reason='RSS supervision unavailable'
   if now-start>limits['per_stage_seconds']:reason='per-stage wall limit'
   if now-T>limits['total_seconds']:reason='whole-sequence wall limit'
   if peak>limits['child_RSS_bytes']:reason='observed child RSS limit'
   if reason:
    print('RESOURCE_STOP',reason,file=f,flush=True)
    try:os.killpg(p.pid,signal.SIGTERM)
    except ProcessLookupError:pass
    try:p.wait(timeout=limits['termination_grace_seconds'])
    except subprocess.TimeoutExpired:
     try:os.killpg(p.pid,signal.SIGKILL)
     except ProcessLookupError:pass
     p.wait()
    break
   time.sleep(limits['sample_interval_seconds'])
  code=p.wait()
 row={'script':name,'log':str(log.relative_to(ROOT)),'exit_code':code,'seconds':time.monotonic()-start,'sampled_peak_RSS_bytes':peak if rss_samples else None,'RSS_samples':rss_samples,'worker_scope':'single Python worker; audited check scripts do not spawn subprocesses; NumPy threads share its RSS','resource_stop':reason};results.append(row);print(json.dumps(row),flush=True)
 (RUN/'data/actual_check_sequence.json').write_text(json.dumps({'results':results,'seconds':time.monotonic()-T,'all10_completed':len(results)==10,'all_completed_stages_pass':all(r['exit_code']==0 and not r['resource_stop'] for r in results),'first_failure':name if code or reason else None,'model_writes':False,'resource_limits':limits,'note':'Sampled RSS is not an instantaneous kernel peak; cap enforced at250ms supervisor checks. No geometry/algorithm retry.'},indent=2))
 if code or reason:raise SystemExit(code if code else 1)
for name,key in [('exact_source_coverage.json','failures'),('source_motion_conservative.json','unresolved')]:assert not json.loads((RUN/'data'/name).read_text())[key],name
assert json.loads((RUN/'data/frame_source_exact.json').read_text())['passed']
print('All10 bounded read-only stages finished; no visual/C/A/game/navigation/stress acceptance implied',flush=True)
