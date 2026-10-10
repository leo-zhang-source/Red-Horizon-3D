"""One bounded P-registered read-only sequence; stop at first failed stage or resource cap."""
from pathlib import Path
import sys,json,hashlib,subprocess,time,resource,os,signal
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
request=json.loads((RUN/'data/registration_actual_checks_schema2.json').read_text())
for r in request['task']['inputs']:assert hashlib.sha256((ROOT/r['path']).read_bytes()).hexdigest()==r['sha256'],r['path']
assert not (RUN/'data/actual_check_sequence_started_schema2.json').exists(),'No automatic rerun'
limits={'per_stage_seconds':300,'total_seconds':1200,'child_RSS_bytes':3*1024**3,'sample_interval_seconds':.25,'termination_grace_seconds':3,'estimate_seconds':[120,360],'estimate_peak_RSS_bytes':1536*1024**2}
(RUN/'data/actual_check_sequence_started_schema2.json').write_text(json.dumps({'time':time.time(),'candidate_sha256':request['candidate_sha256'],'read_only':True,'resource_limits':limits},indent=2))
prior_self=json.loads((RUN/'data/self_intersections.json').read_text());assert prior_self['all13_checked'] and prior_self['failed_objects']==0
steps=['check_motion_actual_schema2.py','check_exact_source_coverage_schema2.py','check_interfaces_schema2.py','check_external_samples_schema2.py','continuous_envelope_schema2.py','containment_check_schema2.py','frame_source_exact_schema2.py','source_motion_conservative_schema2.py','check_entry_clearance_schema2.py'];results=[];T=time.monotonic()
for idx,name in enumerate(steps):
 log=RUN/'logs'/('numeric_schema2_%02d_'%idx+name.removesuffix('.py')+'.log');assert not log.exists();start=time.monotonic();peak=0;rss_samples=0;reason=None
 with log.open('x') as f:
  p=subprocess.Popen([sys.executable,str(RUN/'scripts'/name)],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,start_new_session=True,env={**os.environ,"PYTHONDONTWRITEBYTECODE":"1"})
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
 (RUN/'data/actual_check_sequence_schema2.json').write_text(json.dumps({'results':results,'seconds':time.monotonic()-T,'all9_remaining_completed':len(results)==9,'all_completed_stages_pass':all(r['exit_code']==0 and not r['resource_stop'] for r in results),'first_failure':name if code or reason else None,'model_writes':False,'resource_limits':limits,'note':'Sampled RSS is not an instantaneous kernel peak; cap enforced at250ms supervisor checks. No geometry/algorithm retry.'},indent=2))
 if code or reason:raise SystemExit(code if code else 1)
for name,key in [('exact_source_coverage_schema2.json','failures'),('source_motion_conservative_schema2.json','unresolved')]:assert not json.loads((RUN/'data'/name).read_text())[key],name
assert json.loads((RUN/'data/frame_source_exact_schema2.json').read_text())['passed']
print('Remaining9 bounded read-only stages finished; prior13support self-check unchanged; no visual/C/A/game/navigation/stress acceptance implied',flush=True)
