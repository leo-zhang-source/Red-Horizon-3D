"""One registered neutral-only JSON preflight. No Blender, model mutation or retry."""
from pathlib import Path
import json,sys,time,traceback
from fractions import Fraction as F
sys.dont_write_bytecode=True
from exact_preflight import Budget,Stop,qualify
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
def read(p):return json.loads(p.read_text())
out_bytes=0
def encode(x):
    if isinstance(x,F):return str(x)
    raise TypeError(type(x).__name__)
def write(n,x):
    global out_bytes
    b=json.dumps(x,indent=2,default=encode,allow_nan=False).encode();out_bytes+=len(b)
    if len(b)>16*1024**2 or out_bytes>64*1024**2:raise Stop('output_budget',{'file':n,'bytes':len(b),'total':out_bytes})
    with (RUN/'data'/n).open('xb') as f:f.write(b)
request=read(RUN/'data/registration_neutral_r2.json');scope=request['scope'];budget=Budget()
result={'status':'running','coordinate_checks':[],'mesh_checks':[],'first_failure':None,'unperformed':[],'model_writes':0,'Blender_runs':0,'Mask_runs':0,'continuous_runs':0}
write('worker_started.json',{'time':time.time(),'attempt':1})
current=None
try:
    actual=read(ROOT/scope['actual_path'])['candidate'];old=read(ROOT/scope['reference_path'])['current']
    licenses=read(ROOT/scope['license_path'])['licenses'];mapping=read(ROOT/scope['map_path'])['licenses']
    if [r['original_license'] for r in mapping]!=licenses:raise Stop('license_identity',{'note':'Original ordered fields changed'})
    budget.cell(scope['input_triangle_count'])
    for index,name in enumerate(scope['reference_ids']):
        budget.check();source=old[name];target=actual[name]
        if source['type']!='MESH' or target['type']!='MESH':raise Stop('reference_type',{'object':name})
        if len(source['vertices'])!=len(target['vertices']) or source['triangles']!=target['triangles']:
            raise Stop('index_correspondence',{'object':name,'source_vertices':len(source['vertices']),'target_vertices':len(target['vertices']),'ordered_triangles_equal':source['triangles']==target['triangles']})
        rows=[];maxdiff=F(0);first_bad=None
        for vi,(a,b) in enumerate(zip(source['vertices'],target['vertices'])):
            source_neutral=[F(x)+F(d) for x,d in zip(a,scope['translation'])];delta=[F(y)-x for x,y in zip(source_neutral,b)]
            e=max(abs(x) for x in delta);maxdiff=max(maxdiff,e)
            row={'vertex':vi,'reference_world':a,'reference_neutral_exact':source_neutral,'actual_world':b,'difference_exact':delta,'max_coordinate_difference_exact':e,'within_representation_bound':e<=F(1,10000)};rows.append(row)
            if e>F(1,10000):first_bad=row;break
        payload={'object':name,'correspondence':'same ID, same vertex count, exact same ordered triangles','translation':scope['translation'],'vertex_count':len(source['vertices']),'tested_vertices':len(rows),'maximum_exact':maxdiff,'bound_exact':'1/10000','rows':rows,'passed':first_bad is None,'physical_tolerance_added':False}
        file='coordinate_'+str(index)+'.json';write(file,payload);result['coordinate_checks'].append({'object':name,'file':file,'passed':first_bad is None,'tested_vertices':len(rows),'maximum_exact':str(maxdiff)})
        if first_bad is not None:raise Stop('representation_bound',{'object':name,'vertex':first_bad['vertex'],'difference_exact':first_bad['difference_exact'],'file':file})
    for group,names,dataset in [('candidate',scope['owned_ids'],actual),('reference_original_world',scope['reference_ids'],old)]:
        for name in names:
            budget.check();data=dataset[name];current={'dataset':group,'object':name,'status':'in_progress'};result['mesh_checks'].append(current)
            qualify(data['vertices'],data['triangles'],budget,current)
    result['status']='neutral_surface_preflight_pass'
except Stop as e:
    result['status']='stopped_first_failure_or_unknown';result['first_failure']={'reason':e.reason,'active_mesh':{'dataset':current.get('dataset'),'object':current.get('object'),'gate':current.get('gate')} if current else None,'evidence':e.evidence}
    if current:current['status']='stopped'
except BaseException:
    result['status']='exception';result['first_failure']={'reason':'exception','traceback':traceback.format_exc()}
finally:
    result.update(seconds=time.monotonic()-budget.start,global_cells_used=budget.cells,global_narrow_pairs=budget.narrow,coordinate_references_expected=scope['reference_ids'],mesh_scope_expected=[{'dataset':g,'object':n} for g,ns in [('candidate',scope['owned_ids']),('reference_original_world',scope['reference_ids'])] for n in ns])
    done={(q['dataset'],q['object']) for q in result['mesh_checks'] if q.get('status')=='applicable_closed_oriented_components'}
    result['unperformed']=[q for q in result['mesh_scope_expected'] if (q['dataset'],q['object']) not in done]
    result['limits']='No Mask volume/copper complement/containment/continuous/open hull/entry or visual acceptance'
    result['geometry_seconds']=time.monotonic()-budget.start
    from independent_audit_r2 import audit,check_deadline
    audit_started=time.monotonic()
    try:
        check_deadline(budget.start+budget.seconds)
        audited=audit(ROOT,RUN,scope,result,budget.start+budget.seconds)
        check_deadline(budget.start+budget.seconds)
        write('independent_audit.json',audited)
        check_deadline(budget.start+budget.seconds)
    except TimeoutError:
        result['audit_status']='stopped_worker_deadline'
        if result['first_failure'] is None:
            result['first_failure']={'reason':'worker_time_budget_including_audit','seconds':time.monotonic()-budget.start}
        result['status']='stopped_first_failure_or_unknown'
        write('independent_audit_timeout.json',{'status':'stopped_worker_deadline','seconds':time.monotonic()-budget.start})
    except BaseException:
        result['audit_status']='failed'
        if result['first_failure'] is None:result['first_failure']={'reason':'independent_audit_exception'}
        result['status']='exception'
        write('independent_audit_exception.json',{'status':'failed','traceback':traceback.format_exc()})
    result['audit_seconds']=time.monotonic()-audit_started
    result['seconds']=time.monotonic()-budget.start
    if result['seconds']>budget.seconds:
        result['status']='stopped_first_failure_or_unknown'
        if result['first_failure'] is None:result['first_failure']={'reason':'worker_time_budget_after_audit','seconds':result['seconds']}
    write('neutral_result.json',result)
    final_seconds=time.monotonic()-budget.start
    within_deadline=final_seconds<=budget.seconds
    write('worker_finished.json',{'seconds_including_audit_and_result_write':final_seconds,'worker_limit_seconds':budget.seconds,'within_deadline':within_deadline,'qualification_passed':within_deadline and result['status']=='neutral_surface_preflight_pass','authoritative_final_worker_status':True})
print(json.dumps({'status':result['status'],'first_failure':result['first_failure'],'seconds':result['seconds'],'global_narrow_pairs':result['global_narrow_pairs']},default=encode),flush=True)
raise SystemExit(0 if within_deadline and result['status']=='neutral_surface_preflight_pass' else 2)
