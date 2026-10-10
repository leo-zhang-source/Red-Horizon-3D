"""P18 one-shot full-domain numerical feasibility; produces 2D graphs, never meshes."""
from pathlib import Path
from fractions import Fraction as F
from collections import defaultdict,Counter
import json,sys,os,time,hashlib,traceback,platform,signal,importlib.metadata,math
import numpy as np
from shapely.geometry import Polygon,LineString,Point,mapping,box
from shapely.ops import unary_union
from shapely.strtree import STRtree
from exact_graph import Q,area,covers,location_ring,intersections,between,cross,sub,add,mul,point,rat,graph_from_constraints
R=Path(__file__).resolve().parent.parent
ROOT=next(p for p in R.parents if (p/'AGENTS.md').exists())
P=json.loads((R/'data/parameters.json').read_text());START=time.monotonic();CHECKS=[];PHASE='start';CURRENT=None
STATE={'task':P['assignment'],'status':'running','numeric_executions':1,'model_executions':0,'complete_parts':[],'not_performed':['whole-model closure','model self-intersection','model protection regression','visual design approval','Godot testing'],'first_failure':None}
def encode(x):
 if isinstance(x,F):return str(x)
 if isinstance(x,np.generic):return x.item()
 raise TypeError(type(x).__name__)
def write(name,x):
 p=R/'data'/name;t=p.with_suffix(p.suffix+'.writing')
 with t.open('w') as f:json.dump(x,f,indent=2,default=encode,allow_nan=False)
 os.replace(t,p)
 if p.stat().st_size>P['max_graph_file_bytes'] and name!='first_failure.json':fail('evidence_file_resource_cap',{'path':name,'bytes':p.stat().st_size})
def progress(phase,detail=None):
 global PHASE
 PHASE=phase;STATE.update(phase=phase,part=CURRENT,elapsed_seconds=time.monotonic()-START,progress=detail)
 write('state.json',STATE)
 if time.monotonic()-START>=P['worker_stop_seconds']:fail('worker_wall_guard',{'seconds':time.monotonic()-START})
def fail(code,detail):
 STATE['first_failure']={'code':code,'phase':PHASE,'part':CURRENT,'detail':detail};write('first_failure.json',STATE['first_failure']);raise RuntimeError(code)
def check(ok,code,detail=None):
 if not ok:fail(code,detail)
def audit(code,detail):CHECKS.append({'check':code,'status':'pass','detail':detail});write('checks.json',CHECKS)
def signal_stop(sig,frame):fail('supervisor_or_external_termination',{'signal':sig})
signal.signal(signal.SIGTERM,signal_stop)
def ring(x):
 v=[Q(p) for p in x]
 return v[:-1] if len(v)>1 and v[0]==v[-1] else v

def rings(x):return [ring(x['boundary'])]+[ring(h) for h in x.get('holes',[])]
def poly(rr):return Polygon([point(p) for p in rr[0]],[[point(p) for p in h] for h in rr[1:]])
def segment_covered(a,b,rr):
 if not covers(a,rr) or not covers(b,rr):return False
 ts={F(0),F(1)}
 if a==b:return True
 for r in rr:
  for u,v in zip(r,r[1:]+r[:1]):
   for h in intersections(a,b,u,v):ts.add((h[0]-a[0])/(b[0]-a[0]) if b[0]!=a[0] else (h[1]-a[1])/(b[1]-a[1]))
 st=sorted(ts)
 return all(covers(add(a,mul(sub(b,a),(u+v)/2)),rr) for u,v in zip(st,st[1:]))
def typed(g):
 if g is None:return {'type':'None','supported':False}
 d={'type':g.geom_type,'empty':g.is_empty,'area':g.area,'length':g.length}
 if hasattr(g,'geoms'):d['components']=[typed(q) for q in g.geoms]
 else:d['geometry']=mapping(g)
 return d

def ref(suffix):
 refs=json.loads((R/'data/inputs.json').read_text());found=[q for q in refs if q['path'].endswith(suffix)];check(len(found)==1,'input_reference_ambiguous',{'suffix':suffix,'count':len(found)})
 return json.loads((ROOT/found[0]['path']).read_text())
def z(plane,p):return plane[0]*p[0]+plane[1]*p[1]+plane[2]
def plane3(v):
 a,b,c=[tuple(F(float(x)) for x in q) for q in v];u=[b[i]-a[i] for i in range(3)];w=[c[i]-a[i] for i in range(3)];n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]]
 if not n[2]:return None
 aa=-n[0]/n[2];bb=-n[1]/n[2];return (aa,bb,a[2]-aa*a[0]-bb*a[1])
def clip(r,tri):
 # Exact half-plane clipping. Concave signed rings may touch but all boundary extrema are retained.
 out=r[:];sgn=1 if area(tri)>0 else -1
 for a,b in zip(tri,tri[1:]+tri[:1]):
  inp=out;out=[]
  if not inp:break
  for u,v in zip(inp,inp[1:]+inp[:1]):
   du=sgn*cross(sub(b,a),sub(u,a));dv=sgn*cross(sub(b,a),sub(v,a));iu=du>=0;iv=dv>=0
   if iu:out.append(u)
   if iu!=iv:out.append(add(u,mul(sub(v,u),du/(du-dv))))
 return out

def source_extrema(rr,field,raw,rawtree,diagnostic_id):
 # Every positive projection uses exact clipping, all degenerate triangle edges use exact segment events.
 bd=poly(rr).bounds;bounds=box(np.nextafter(bd[0],-np.inf),np.nextafter(bd[1],-np.inf),np.nextafter(bd[2],np.inf),np.nextafter(bd[3],np.inf));records=[];minimum=None;evidence_points=0
 candidates=sorted(int(i) for i in rawtree.query(bounds))
 for i in candidates:
  q=raw[i];rv=q['xy'];vals=[];overlaps=[]
  if q['plane'] is not None:
   for ri,r in enumerate(rr):
    cr=clip(r,rv)
    if cr:
     evidence_points+=len(cr);check(evidence_points<=P['max_source_points_per_call'],'source_intersection_evidence_resource_cap',{'id':diagnostic_id,'points':evidence_points})
     overlaps.append({'ring':ri,'points':[rat(p) for p in cr],'signed_area':str(area(cr))})
     # Hole ring boundaries are part of closure; extrema there remain relevant.
     vals.extend((z(field,p)-z(q['plane'],p),p) for p in cr if covers(p,rr))
   inter=poly(rr).intersection(q['geometry'])
  else:
   # A vertical projected triangle has no z(x,y); compare every clipped 3D edge's linear z.
   for a3,b3 in zip(q['xyz'],q['xyz'][1:]+q['xyz'][:1]):
    a=Q(a3);b=Q(b3);ts={F(0),F(1)}
    for r in rr:
     for u,v in zip(r,r[1:]+r[:1]):
      for pp in intersections(a,b,u,v):
       if a!=b:ts.add((pp[0]-a[0])/(b[0]-a[0]) if b[0]!=a[0] else (pp[1]-a[1])/(b[1]-a[1]))
    for t in sorted(ts):
     pp=add(a,mul(sub(b,a),t))
     if covers(pp,rr):vals.append((z(field,pp)-(F(float(a3[2]))+t*(F(float(b3[2]))-F(float(a3[2])))),pp))
   inter=poly(rr).intersection(q['geometry'])
  if vals:
   vv,where=min(vals,key=lambda a:a[0]);record={'source':q['source'],'projected_type':q['geometry'].geom_type,'overlaps':overlaps,'intersection':typed(inter),'minimum_gap_m':float(vv),'minimum_gap_exact':str(vv),'witness':rat(where)};records.append(record)
   if minimum is None or vv<minimum[0]:minimum=(vv,where,q['source'])
   if vv<0:
    write('source_conflict.json',{'id':diagnostic_id,'field':[str(k) for k in field],'domain':[[rat(p) for p in r] for r in rr],'records':records});fail('source_nonpenetration',{'id':diagnostic_id,'gap_m':float(vv),'source':q['source'],'witness':rat(where)})
 result={'id':diagnostic_id,'candidate_count':len(candidates),'intersections':records,'minimum_gap_m':None if minimum is None else float(minimum[0])}
 filename='source_domain_'+hashlib.sha256(diagnostic_id.encode()).hexdigest()[:20]+'.json';write(filename,result)
 return {'id':diagnostic_id,'candidate_count':len(candidates),'evidence':filename,'intersection_count':len(records),'minimum_gap_m':result['minimum_gap_m']}

def serialize_graph(g,constraints):
 incident=defaultdict(list)
 for ei,(a,b) in enumerate(g['edges']):incident[a].append(ei);incident[b].append(ei)
 return {'kind':'2D_constraint_graph_not_model','constraints':[{'id':c['id'],'rings':[[rat(p) for p in rr] for rr in c['rings']],'metadata':c.get('metadata')} for c in constraints],'nodes':[{'id':i,'exact_xy':rat(p),'binary64_xy':point(p),'float32_xy':np.asarray(point(p),dtype=np.float32).tolist(),'incident_edges':incident[i]} for i,p in enumerate(g['vertices'])],'edges':[{'id':i,'nodes':e,'origins':g['edge_sources'][i]} for i,e in enumerate(g['edges'])],'original_segments':g['original_segments'],'cycles':g['cycles'],'cells':g['cells'],'intersection_events':g['intersection_events'],'original_point_constraints':g['original_point_constraints'],'unbounded_cycles':g['unbounded_cycles'],'stats':g['stats']}

def mapping_check(g,used_nodes,used_edges,selected,domains,foot_domains,partid):
 V=g['vertices'];V32=[Q(np.asarray(point(v),dtype=np.float32)) for v in V];seen={};records=[]
 for i in sorted(used_nodes):
  p=V[i];v=V32[i];err=math.hypot(float(v[0]-p[0]),float(v[1]-p[1]));rec={'id':i,'original':rat(p),'float32_xy':point(v),'position_error_m':err};records.append(rec)
  write('mapping_progress.json',{'part':partid,'nodes_completed':len(records),'last':rec}) if len(records)%200==0 else None
  check(v not in seen,'float32_distinct_node_collapse',{'nodes':[seen.get(v),i],'originals':[rat(V[seen[v]]) if v in seen else None,rat(p)],'float32_xy':point(v)});seen[v]=i
  check(err<=P['position_tolerance_m'],'float32_position_error',rec)
 write('mapping_'+partid+'.json',{'nodes':records,'fixed_representation':'direct IEEE754 binary32, no grid, no alternate choice'})
 es=sorted(used_edges);segments=[LineString([point(V32[a]),point(V32[b])]) for a,b in es];tree=STRtree(segments)
 for ei,(a,b) in enumerate(es):
  check(V32[a]!=V32[b],'float32_edge_collapse',{'edge':[a,b]})
  for ej in tree.query(segments[ei].envelope):
   ej=int(ej)
   if ej<=ei:continue
   c,d=es[ej];common={a,b}&{c,d};hits=intersections(V32[a],V32[b],V32[c],V32[d]);expected={V32[k] for k in common}
   check(set(hits)==expected,'float32_new_edge_intersection',{'edges':[[a,b],[c,d]],'hits':[rat(p) for p in hits],'expected':[rat(p) for p in expected]})
 for c in selected:
  rr=[[V[i] for i in r] for r in c['rings']];mapped=[[V32[i] for i in r] for r in c['rings']]
  for before,after in zip(rr,mapped):check(area(before)*area(after)>0,'float32_cycle_reversal_or_collapse',{'cell':c['id'],'before_area':str(area(before)),'after_area':str(area(after))})
  d=domains[c['owner']]
  for r in mapped:
   for a,b in zip(r,r[1:]+r[:1]):check(segment_covered(a,b,d['rings']),'float32_leaves_source_domain',{'cell':c['id'],'owner':c['owner'],'segment':[rat(a),rat(b)]})
 return V32

def run():
 global CURRENT
 env={'python':sys.version,'executable':sys.executable,'platform':platform.platform(),'machine':platform.machine(),'libraries':{k:importlib.metadata.version(k) for k in ['numpy','shapely','Pillow']},'Blender':'not invoked','threads':1};write('environment.json',env)
 proposal=ref('2026-10-08_0259_shield_local_bridge_proposal_v27/data/updated_proposal_final_v3.json');bridge=ref('2026-10-08_0259_shield_local_bridge_proposal_v27/data/bridge_proposal_v3.json');source=ref('2026-10-08_0135_shield_source_probe_v23/data/source_geometry.json')
 parts=[p for plate in proposal['plates'].values() for p in plate['parts']]
 check(len(parts)==4 and sum(len(p['source_pieces']) for p in parts)==87 and sum(len(p['feet']) for p in parts)==12 and len(bridge['surfaces'])==1840,'frozen_scope_counts',{})
 part_relations=[]
 for i,p in enumerate(parts):
  pg=poly(rings(p['geometry']));check(pg.is_valid,'invalid_approved_part_domain',{'part':p['id'],'geometry':typed(pg)})
  for q in parts[i+1:]:
   hit=pg.intersection(poly(rings(q['geometry'])));part_relations.append({'parts':[p['id'],q['id']],'intersection':typed(hit)});check(hit.area==0,'approved_part_positive_overlap',part_relations[-1])
 write('part_relations.json',part_relations)
 raw=[]
 for obj,d in source.items():
  for i,t in enumerate(d['triangles']):
   xyz=[d['vertices'][j] for j in t['vertex_indices']];xy=[Q(v) for v in xyz];pl=plane3(xyz);geom=Polygon([point(v) for v in xy]) if pl else LineString([point(v) for v in xy]).convex_hull
   raw.append({'source':{'source_object':obj,'triangle_index':i,'polygon_index':t['polygon_index']},'xyz':xyz,'xy':xy,'plane':pl,'geometry':geom})
 check(len(raw)==3863,'raw_source_count',{'count':len(raw)});rawtree=STRtree([q['geometry'] for q in raw]);write('raw_source_inventory.json',[{'source':q['source'],'xyz':q['xyz'],'exact_plane':q['plane'],'projection':typed(q['geometry'])} for q in raw]);audit('full_inventory',{'parts':4,'source_pieces':87,'raw_triangles':len(raw),'raw_projection_types':dict(Counter(q['geometry'].geom_type for q in raw)),'bridge_faces':1840,'feet':[len(p['feet']) for p in parts]})
 # Preserve complete typed intersections BEFORE topology checking; no positive-area threshold filtering.
 all_intersections=[]
 for p in parts:
  pr=rings(p['geometry']);pg=poly(pr)
  for s in p['source_pieces']:all_intersections.append({'part':p['id'],'kind':'source_piece','domain_index':s['domain_index'],'source':s['source'],'intersection':typed(pg.intersection(poly(rings(s['polygon']))))})
  for q in raw:all_intersections.append({'part':p['id'],'kind':'raw_source','source':q['source'],'intersection':typed(pg.intersection(q['geometry']))})
 write('typed_intersections.json',all_intersections);progress('full_typed_intersections_saved',{'count':len(all_intersections)})
 source_checks=[];interface_checks=[];bridge_checks=[];foot_checks=[]
 for p in parts:
  CURRENT=p['id'];progress('build_original_constraint_graph');pr=rings(p['geometry']);pg=poly(pr);domains={};constraints=[{'id':CURRENT+'.outline','rings':pr,'metadata':{'type':'approved_outline'}}];foot_domains=[]
  local=rings({'boundary':bridge['local_boundary'],'holes':[]}) if CURRENT=='B26.inner.1' else None
  for i,s in enumerate(p['source_pieces']):
   did=CURRENT+'.source.%04d'%i;rr=rings(s['polygon']);domains[did]={'rings':rr,'plane':tuple(F(float(x)) for x in s['plane'][:2])+(F(float(s['plane'][2]))+F(1,4),),'kind':'source','source':s['source'],'domain_index':s['domain_index']};constraints.append({'id':did,'rings':rr,'metadata':{'kind':'source','source':s['source'],'domain_index':s['domain_index']}})
  if local:
   constraints.append({'id':CURRENT+'.bridge_boundary','rings':local,'metadata':{'type':'approved_bridge_boundary'}})
   for s in bridge['surfaces']:
    did=CURRENT+'.bridge.%04d'%s['id'];rr=[ring(s['bottom_vertices'])];domains[did]={'rings':rr,'plane':plane3(s['bottom_vertices']),'kind':'bridge','source':{'bridge_face':s['id']}};constraints.append({'id':did,'rings':rr,'metadata':{'kind':'bridge','face':s['id']}})
   for side,curve in bridge['boundary_curves'].items():
    for i,s in enumerate(curve['segments']):constraints.append({'id':CURRENT+'.curve.'+side+'.%04d'%i,'rings':[[Q(s['world_a']),Q(s['world_b'])]],'metadata':{'kind':'bridge_boundary_segment','side':side,'segment':i,'za':s['za'],'zb':s['zb'],'source':s['source']}})
  for i,f in enumerate(p['feet']):
   fid=f['id'];rr=[ring(f['polygon_xy'])];foot_domains.append({'id':fid,'rings':rr,'input':f});constraints.append({'id':fid,'rings':rr,'metadata':{'kind':'whole_foot','source':f['source']}})
  # Highest-source ownership is also partitioned by all intersecting original raw domains.
  # Projected vertical triangles stay explicitly typed and are checked via complete edge extrema.
  raw_here=[]
  pb=pg.bounds;pbx=box(np.nextafter(pb[0],-np.inf),np.nextafter(pb[1],-np.inf),np.nextafter(pb[2],np.inf),np.nextafter(pb[3],np.inf))
  for ri in sorted(int(i) for i in rawtree.query(pbx)):
   q=raw[ri]
   raw_here.append(ri)
   if q['plane'] is not None:constraints.append({'id':CURRENT+'.raw.%04d'%ri,'rings':[q['xy']],'metadata':{'kind':'raw_source_domain','source':q['source']}})
  write('constraints_'+CURRENT+'.json',[{'id':c['id'],'rings':[[rat(v) for v in r] for r in c['rings']],'metadata':c.get('metadata')} for c in constraints])
  g=graph_from_constraints(constraints,P['graph_limits'],check,progress);write('graph_'+CURRENT+'.json',serialize_graph(g,constraints));V=g['vertices'];selected=[];edges=defaultdict(list);node_fields=defaultdict(list);coverage=F(0);owner_counts=Counter()
  for cell in g['cells']:
   if not covers(cell['witness'],pr):continue
   rr=[[V[i] for i in r] for r in cell['rings']];inside_bridge=local is not None and covers(cell['witness'],local)
   owners=[did for did,d in domains.items() if (d['kind']=='bridge')==inside_bridge and covers(cell['witness'],d['rings'])]
   detail={'cell':cell['id'],'exact_area':str(cell['area']),'area_m2':float(cell['area']),'rings':[[rat(v) for v in r] for r in rr],'witness':rat(cell['witness']),'owners':owners,'inside_bridge':inside_bridge}
   for r in rr:
    for a,b in zip(r,r[1:]+r[:1]):check(segment_covered(a,b,pr),'whole_cell_part_domain_violation',dict(detail,segment=[rat(a),rat(b)]))
   check(bool(owners),'uncovered_atomic_cell',detail)
   raw_owners=[ri for ri in raw_here if raw[ri]['plane'] is not None and covers(cell['witness'],[raw[ri]['xy']])]
   check(bool(raw_owners),'original_highest_domain_uncovered',detail)
   highest_owner=max(raw_owners,key=lambda ri:z(raw[ri]['plane'],cell['witness']))
   for r in rr:
    for a,b in zip(r,r[1:]+r[:1]):check(segment_covered(a,b,[raw[highest_owner]['xy']]),'highest_owner_whole_domain_invalid',dict(detail,source=raw[highest_owner]['source'],segment=[rat(a),rat(b)]))
   # Every atomic edge endpoint AND midpoint must remain in each claimed closed domain.
   for did in owners:
    d=domains[did]
    for r in rr:
     for a,b in zip(r,r[1:]+r[:1]):
      for v in [a,b,mul(add(a,b),F(1,2))]:check(covers(v,d['rings']),'whole_cell_source_domain_violation',dict(detail,owner=did,outside_point=rat(v)))
    # Graph includes every domain boundary. No owner boundary may cross a cell interior unnoticed.
    for dr in d['rings']:
     for v in dr:check(not (location_ring(v,rr[0])==1 and all(location_ring(v,h)==-1 for h in rr[1:])),'unresolved_owner_boundary_inside_cell',dict(detail,owner=did,owner_vertex=rat(v)))
    if d['kind']=='source':
     original=next(q for q in raw if all(q['source'][k]==d['source'][k] for k in ['source_object','triangle_index','polygon_index']))
     for r in rr:
      for a,b in zip(r,r[1:]+r[:1]):check(segment_covered(a,b,[original['xy']]),'approved_piece_outside_original_source_triangle',dict(detail,owner=did,source=original['source'],segment=[rat(a),rat(b)]))
   for r in rr:
    for v in r:
     zz=[z(domains[did]['plane'],v) for did in owners];check(float(max(zz)-min(zz))<=P['position_tolerance_m'],'overlapping_incompatible_source_fields',dict(detail,spread_m=float(max(zz)-min(zz))))
   cell['owner']=sorted(owners)[0];cell['all_valid_owners']=owners;cell['raw_highest_owner']=highest_owner;cell['raw_owners']=raw_owners;selected.append(cell);coverage+=cell['area'];owner_counts[cell['owner']]+=1
   field=domains[cell['owner']]['plane']
   for r in cell['rings']:
    for a,b in zip(r,r[1:]+r[:1]):edges[tuple(sorted((a,b)))].append(cell['id']);node_fields[a].append({'cell':cell['id'],'owner':cell['owner'],'z':z(field,V[a])})
  expected=abs(area(pr[0]))-sum(abs(area(h)) for h in pr[1:]);check(coverage==expected,'exact_part_coverage_mismatch',{'expected':str(expected),'actual':str(coverage),'difference_m2':float(coverage-expected)})
  write('owned_graph_'+CURRENT+'.json',{'cells':selected,'edge_adjacency':[{'nodes':list(e),'cells':cc} for e,cc in edges.items()],'node_fields':node_fields,'exact_coverage':str(coverage),'owner_counts':dict(owner_counts)})
  for e,cc in edges.items():check(len(cc)<=2,'nonmanifold_numeric_adjacency',{'edge':e,'cells':cc})
  for node,fields in node_fields.items():
   spread=max(f['z'] for f in fields)-min(f['z'] for f in fields);check(float(spread)<=P['position_tolerance_m'],'shared_interface_field_disagreement',{'node':node,'point':rat(V[node]),'spread_m':float(spread),'fields':fields})
  audit('whole_original_domain_'+CURRENT,{'exact_area':str(coverage),'cells':len(selected),'source_owners':dict(owner_counts)})
  progress('float32_common_mapping');V32=mapping_check(g,set(node_fields),set(edges),selected,domains,foot_domains,CURRENT)
  # No averaging: a shared node uses first stable valid cell only AFTER all full-domain owners agreed.
  mapped_z={n:F(float(np.float32(float(fields[0]['z'])))) for n,fields in node_fields.items()}
  for n,fields in node_fields.items():
   for f in fields:
    delta=float(mapped_z[n]-f['z']);xyerr=sum(float(V32[n][j]-V[n][j])**2 for j in [0,1]);check(math.sqrt(xyerr+delta*delta)<=P['position_tolerance_m'],'float32_3D_position_error',{'node':n,'owner':f['owner'],'error_m':math.sqrt(xyerr+delta*delta)})
  write('mapped_heights_'+CURRENT+'.json',{'nodes':[{'id':n,'bottom_z':float(v),'top_z':float(np.float32(float(v)+3.0))} for n,v in mapped_z.items()]})
  for n,v in mapped_z.items():check(abs(float(F(float(np.float32(float(v)+3.0)))-v)-3.0)<=P['position_tolerance_m'],'mapped_nominal_thickness',{'node':n})
  progress('complete_source_and_highest_relationships')
  for ci,c in enumerate(selected):
   rr=[[V[i] for i in r] for r in c['rings']];d=domains[c['owner']];source_checks.append(source_extrema(rr,d['plane'],raw,rawtree,CURRENT+'/'+c['id']))
   actual_highest=raw[c['raw_highest_owner']]['plane'];source_checks.append(source_extrema(rr,actual_highest,raw,rawtree,CURRENT+'/'+c['id']+'/raw_highest_complete_proof'))
   highest_gaps=[z(d['plane'],v)-z(actual_highest,v) for r in rr for v in r];c['gap_to_highest_range_m']=[float(min(highest_gaps)),float(max(highest_gaps))]
   if d['kind']=='source':
    # The chosen source must be the highest layer; clearance alone does not establish this.
    highest=(d['plane'][0],d['plane'][1],d['plane'][2]-F(1,4));source_checks.append(source_extrema(rr,highest,raw,rawtree,CURRENT+'/'+c['id']+'/highest'))
   # Conservative bound for ANY interior interpolation of the rounded graph heights.
   # This is numeric feasibility only, not a produced tessellation or a mesh claim.
   mapped_rr=[[V32[i] for i in r] for r in c['rings']];deviation=max(abs(mapped_z[n]-z(d['plane'],V32[n])) for r in c['rings'] for n in r);lower=(d['plane'][0],d['plane'][1],d['plane'][2]-deviation)
   source_checks.append(source_extrema(mapped_rr,lower,raw,rawtree,CURRENT+'/'+c['id']+'/float32_conservative_lower'))
   check(len(source_checks)<=P['max_source_records_in_memory'],'source_evidence_resource_cap',{'records':len(source_checks)})
   if ci%20==0:write('source_checks_partial.json',source_checks);progress('complete_source_and_highest_relationships',{'cells_checked':ci})
  for f in foot_domains:
   ff=f['input'];fp=tuple(F(float(v)) for v in ff['plane']);sole=(fp[0],fp[1],fp[2]+F(1,200));fr=f['rings'];sg=next(q for q in raw if q['source']=={k:ff['source'][k] for k in ['source_object','triangle_index','polygon_index']})
   for r in fr:
    for v in r:check(covers(v,[sg['xy']]),'whole_foot_source_coverage',{'foot':f['id'],'outside':rat(v)})
   check(pg.covers(poly(fr)),'whole_foot_part_coverage',{'foot':f['id'],'outside':typed(poly(fr).difference(pg))});fc=source_extrema(fr,sole,raw,rawtree,f['id']);hc=source_extrema(fr,fp,raw,rawtree,f['id']+'/highest')
   check(F(1,200)<=F(str(P['bearing_gap_max_m'])),'whole_foot_bearing_gap',{'foot':f['id'],'gap':.005})
   split_ring=[]
   for a,b in zip(fr[0],fr[0][1:]+fr[0][:1]):
    on=sorted((n for n in node_fields if between(V[n],a,b)),key=lambda n:(V[n][0]-a[0])*(b[0]-a[0])+(V[n][1]-a[1])*(b[1]-a[1]));check(len(on)>=2,'missing_whole_foot_constraint_nodes',{'foot':f['id']});split_ring.extend(on[:-1])
   mapped_fr=[[V32[n] for n in split_ring]];deviation=max(abs(F(float(np.float32(float(z(sole,V[n])))))-z(sole,V32[n])) for n in split_ring);mapped_lower=(sole[0],sole[1],sole[2]-deviation)
   for r in mapped_fr:
    for a,b in zip(r,r[1:]+r[:1]):check(segment_covered(a,b,[sg['xy']]),'float32_whole_foot_source_domain',{'foot':f['id'],'segment':[rat(a),rat(b)]})
   fc32=source_extrema(mapped_fr,mapped_lower,raw,rawtree,f['id']+'/float32_conservative_lower');check(float(F(1,200)+deviation)<=P['bearing_gap_max_m'],'float32_whole_foot_bearing_gap',{'foot':f['id'],'maximum_gap_bound_m':float(F(1,200)+deviation)})
   # All cell/foot intersections must use the same complete upper-interface affine field.
   for c in selected:
    rr=[[V[i] for i in r] for r in c['rings']];hit=poly(rr).intersection(poly(fr))
    if hit.is_empty:continue
    dd=domains[c['owner']]['plane'];coords=[]
    def gather(q):
     if hasattr(q,'geoms'):
      for a in q.geoms:gather(a)
     elif q.geom_type=='Polygon':
      coords.extend(q.exterior.coords)
      for h in q.interiors:coords.extend(h.coords)
     else:coords.extend(q.coords)
    gather(hit)
    maxerr=max(abs(float(z(dd,Q(v))-z(fp,Q(v))-F(1,4))) for v in coords);check(maxerr<=P['position_tolerance_m'],'whole_foot_upper_interface',{'foot':f['id'],'cell':c['id'],'max_error_m':maxerr,'intersection':typed(hit)})
   foot_checks.append({'id':f['id'],'gap_to_assigned_highest_m':.005,'sole':fc,'highest':hc,'float32_lower_check':fc32,'float32_max_bearing_bound_m':float(F(1,200)+deviation),'whole_polygon':typed(poly(fr))})
  if local:
   for side,curve in bridge['boundary_curves'].items():
    for si,s in enumerate(curve['segments']):
     a,b=Q(s['world_a']),Q(s['world_b']);relevant=[];intervals=[]
     for c in selected:
      for r in c['rings']:
       for u,v in zip(r,r[1:]+r[:1]):
        hits=intersections(a,b,V[u],V[v])
        if len(hits)==2:
         ts=[(h[0]-a[0])/(b[0]-a[0]) if b[0]!=a[0] else (h[1]-a[1])/(b[1]-a[1]) for h in hits];intervals.append(sorted(ts))
        for h in hits:
         t=(h[0]-a[0])/(b[0]-a[0]) if b[0]!=a[0] else (h[1]-a[1])/(b[1]-a[1]);wanted=F(float(s['za']))+t*(F(float(s['zb']))-F(float(s['za'])));actual=z(domains[c['owner']]['plane'],h);check(abs(float(actual-wanted))<=P['position_tolerance_m'],'complete_bridge_boundary_height',{'side':side,'segment':si,'cell':c['id'],'point':rat(h),'error_m':float(actual-wanted)});relevant.append(h)
     end=F(0)
     for lo,hi in sorted(intervals):
      check(lo<=end,'bridge_boundary_interval_gap',{'side':side,'segment':si,'gap_parameter':[str(end),str(lo)]});end=max(end,hi)
     check(end==1 and a in relevant and b in relevant,'bridge_boundary_unrepresented_interval',{'side':side,'segment':si,'covered_parameter_end':str(end)});bridge_checks.append({'side':side,'segment':si,'complete_intervals':intervals,'checked_points':[rat(v) for v in sorted(set(relevant))]})
     for n in node_fields:
      if not between(V[n],a,b):continue
      t=(V[n][0]-a[0])/(b[0]-a[0]) if b[0]!=a[0] else (V[n][1]-a[1])/(b[1]-a[1]);wanted=F(float(s['za']))+t*(F(float(s['zb']))-F(float(s['za'])));error=math.sqrt(sum(float(V32[n][j]-V[n][j])**2 for j in [0,1])+float(mapped_z[n]-wanted)**2);check(error<=P['position_tolerance_m'],'float32_complete_bridge_curve_position',{'side':side,'segment':si,'node':n,'error_m':error})
   used={domains[c['owner']]['source']['bridge_face'] for c in selected if domains[c['owner']]['kind']=='bridge'};check(len(used)==1840,'full_bridge_surface_coverage',{'used_faces':len(used)})
  STATE['complete_parts'].append(CURRENT);write('source_checks.json',source_checks);write('foot_checks.json',foot_checks);write('bridge_checks.json',bridge_checks);progress('part_completed')
 check(len(STATE['complete_parts'])==4 and len(foot_checks)==12,'whole_scope_complete',{'parts':STATE['complete_parts'],'feet':len(foot_checks)})
 STATE['status']='numeric_pass_pending_independent_C';STATE['model_budget']=0;write('state.json',STATE)
try:
 run()
except BaseException as e:
 if STATE['first_failure'] is None:STATE['first_failure']={'code':'unexpected_execution_exception','phase':PHASE,'part':CURRENT,'detail':repr(e)};write('first_failure.json',STATE['first_failure'])
 STATE['status']='failed_stopped_no_retry';STATE['exception']=repr(e);STATE['traceback']=traceback.format_exc();write('state.json',STATE);print(STATE['traceback'],file=sys.stderr);sys.exit(1)
finally:
 write('checks.json',CHECKS)
 try:
  from draw_evidence import draw_saved
  draw_saved()
 except Exception as e:write('diagram_failure.json',{'exception':repr(e),'does_not_change_numeric_result':True})
