"""Software fixtures only. No frozen production geometry is read or constructed."""
from pathlib import Path
import ast,json,builtins
from collections import Counter
from exact_math import *
from planar import arrange,strict_ears
from coherent_bridge import CoherentBridge,normal,same_plane
from check_coherent import BridgeChecker
from evidence import Halt,Evidence
from represent import Representation

R=Path(__file__).resolve().parents[1]
class FixtureEvidence:
 def __init__(self):self.counts=Counter();self.records=[];self.completed=[];self.phase='synthetic'
 def check(self,ok,category,code,witness=None):
  if not ok:raise Halt(category,code,witness)
 def reserve(self,category,n=1):
  self.counts[category]+=n
  assert self.counts[category]<=200000
 def progress(self,phase):self.phase=phase
 def tick(self):pass
 def emit(self,table,record):self.records.append((table,record))

results=[]
def test(name,fn):
 fn();results.append({'id':name,'status':'passed','source':'synthetic_literal_only'})
def eq(a,b):assert a==b,(a,b)
def halted(code,fn):
 try:fn()
 except Halt as ex:eq(ex.code,code)
 else:raise AssertionError('expected '+code)

def make_bridge(skew=False):
 L=[(0,0),(4,0),(5 if skew else 4,2),(0,2)];R0=[(0,0),(4,0),(4,2),(0,2)];surfaces=[]
 for i,indices in enumerate([(0,1,2),(0,2,3)]):surfaces.append({'id':i,'local_tw':[R0[k] for k in indices],'bottom_vertices':[list(L[k])+[0] for k in indices],'bottom_plane':[0,0,0]})
 def seg(a,b,aa,bb,z0=0,z1=0):return {'a':a,'b':b,'world_a':aa,'world_b':bb,'za':z0,'zb':z1}
 curves={'left':{'length':4,'segments':[seg(0,2,L[0],(2,0)),seg(2,4,(2,0),L[1],Q(1,100000000),0)]},'right':{'length':4,'segments':[seg(0,4,L[3],L[2])]},'start':{'length':2,'segments':[seg(0,2,L[0],L[3])]},'end':{'length':2,'segments':[seg(0,2,L[1],L[2])]}}
 return {'surfaces':surfaces,'local_boundary':L+[L[0]],'boundary_curves':curves}

# Imports above load source code only. During actual fixture calculations all file
# opening is forbidden, preventing accidental invocation of a real input loader.
old_open=builtins.open
old_path_open=Path.open
def no_open(*args,**kwargs):raise AssertionError('fixture file access forbidden')
builtins.open=no_open;Path.open=no_open
try:
 test('exact_binary64_rational',lambda:eq(Q(0.1),Q(3602879701896397,36028797018963968)))
 test('tiny_positive_cross',lambda:eq(cross((Q(1),Q(0)),(Q(1),Q(1,10**30))),Q(1,10**30)))
 test('segment_cross_exact',lambda:eq(intersections((Q(0),Q(0)),(Q(2),Q(2)),(Q(0),Q(2)),(Q(2),Q(0))),[(Q(1),Q(1))]))
 test('segment_overlap_endpoints',lambda:eq(intersections((Q(0),Q(0)),(Q(3),Q(0)),(Q(1),Q(0)),(Q(2),Q(0))),[(Q(1),Q(0)),(Q(2),Q(0))]))
 test('rational_bit_capacity',lambda:halted('rational_bit_limit',lambda:Q(1,1<<2048)))
 test('rational_operation_capacity',lambda:halted('rational_bit_limit',lambda:Q(1<<1100)*Q(1<<1100)))
 outer=[vec(p) for p in [(0,0),(4,0),(4,4),(0,4)]]
 def ear_rect():
  E=FixtureEvidence();out=strict_ears(outer,[],{p:Q(0) for p in outer},set(),E);eq(len(out),2);eq(out[0],[outer[3],outer[0],outer[1]]);eq(sum(area(t) for t in out),Q(16))
 test('unique_ear_numeric_key',ear_rect)
 def ear_hole():
  hole=[vec(p) for p in [(1,1),(1,2),(2,2),(2,1)]];E=FixtureEvidence();out=strict_ears(outer,[hole],{p:Q(0) for p in outer+hole},set(),E);eq(sum(area(t) for t in out),Q(15));eq(len(out),8)
 test('canonical_hole_bridge_and_weak_ears',ear_hole)
 def collinear_height():
  pp=[vec(p) for p in [(0,0),(2,0),(4,0),(4,4),(0,4)]];E=FixtureEvidence();out=strict_ears(pp,[],{p:(Q(1) if p==(2,0) else Q(0)) for p in pp},set(),E);eq(any((Q(2),Q(0)) in t for t in out),True)
 test('nonlinear_collinear_height_retained',collinear_height)
 def dcel():
  E=FixtureEvidence();segments=[('r'+str(i),a,b) for i,(a,b) in enumerate(edges(outer))]+[('d',outer[0],outer[2])];atoms,nodes,es=arrange(outer,segments,[('mid',(Q(2),Q(2)))],E);eq(len(atoms),2);eq((Q(2),Q(2)) in nodes,True);eq(sum(area(a['outer']) for a in atoms),Q(16))
 test('DCEL_T_and_shared_node',dcel)
 def full_bridge(skew):
  E=FixtureEvidence();B=CoherentBridge(make_bridge(skew),E,expected_surface_count=2);B.construct();BridgeChecker(B,E).preflight();eq(B.P((Q(4),Q(2))),vec((5 if skew else 4,2)));eq(B.W((Q(2),Q(1))),Q(0));eq(len(B.completions),0);eq(len(B.side_segments),5);eq(B.side_segments[1]['raw']['za'],Q(1,100000000));eq(len(set(B.region_of_patch.values())),1)
 test('synthetic_complete_flat_bridge_double_Z',lambda:full_bridge(False))
 test('synthetic_nonparallelogram_two_chart_inverse',lambda:full_bridge(True))
 def finite_bridge():
  E=FixtureEvidence();B=CoherentBridge(make_bridge(False),E,expected_surface_count=2);B.construct();refs={};common=B.install_references(refs);part={'id':'B26.inner.1','geometry':{'boundary':B.L+[B.L[0]],'holes':[]},'feet':[]};cells=[]
  for patch,ref in zip(B.patches,common):cells.append({'id':'c'+str(patch['id']),'part_id':part['id'],'poly':patch['xy'],'references':[ref['id']],'field':patch['W'],'highest_field':(Q(0),Q(0),Q(-1,4)),'highest_ids':['synthetic.source'],'foot_id':None,'inside_bridge':True,'candidate_region':patch['candidate_region']})
  R0=Representation(E,refs,{},'synthetic_spec',B);regions=R0.add_part(part,cells,B.original);R0.finalize_vertices();R0.mapping(regions);R0.internal_mapping();C0=BridgeChecker(B,E,R0,[part]);C0.edge_classification();C0.auxiliary_curves();C0.original_references();C0.completions();C0.side_roles();C0.thickness();eq(C0.role_counts['original_bridge_lower']>0,True);eq(C0.role_counts['bridge_vertical_band']>0,True)
 test('synthetic_finite_bridge_full_XYZ_sides_thickness',finite_bridge)
 def event_cap():
  E0=Evidence(R,{'worker_seconds':100,'pair_limit':2,'events':2});E0.reserve('events',2);halted('capacity_events',lambda:E0.reserve('events'))
 test('allocation_reservation_stops_at_cap',event_cap)
 def vertex_cap():
  E0=Evidence(R,{'worker_seconds':100,'pair_limit':10,'events':10,'finite_vertices':1});rep=Representation(E0,{}, {},'synthetic');rep.nominate(('p','lower',(Q(0),Q(0))),(Q(0),Q(0),Q(0)),'r');halted('capacity_finite_vertices',lambda:rep.nominate(('p','lower',(Q(1),Q(0))),(Q(1),Q(0),Q(0)),'r'));eq(len(rep.proposals),1)
 test('finite_vertex_cap_before_dictionary_insertion',vertex_cap)

 def tiny_Q():
  b=make_bridge(False);b['surfaces'][0]['bottom_vertices'][1][0]=Q(4)-Q(1,10**12);E=FixtureEvidence();B=CoherentBridge(b,E,expected_surface_count=2);B.construct();eq(bool(B.completions),True);eq(all(area(q['domain'])>0 for q in B.completions),True)
 test('synthetic_tiny_world_Q_not_culled',tiny_Q)
 def fold_nodes():
  b=make_bridge(False)
  for surface in b['surfaces']:
   for uv,xyz in zip(surface['local_tw'],surface['bottom_vertices']):
    if uv==(4,2):xyz[2]=1
  E=FixtureEvidence();B=CoherentBridge(b,E,expected_surface_count=2);B.construct();eq(any(r['original_class']=='protected_fold' for r in B.edge_records),True);eq((Q(0),Q(0)) in B.h_protected,True);BridgeChecker(B,E).preflight()
 test('original_fold_nodes_protected_and_independently_derived',fold_nodes)
 test('normal_parallel',lambda:eq(same_plane((Q(0),Q(0),Q(1)),(Q(0),Q(0),Q(2))),True))
 test('normal_opposite_not_same',lambda:eq(same_plane((Q(0),Q(0),Q(1)),(Q(0),Q(0),Q(-1))),False))
 test('normal_true_fold',lambda:eq(same_plane((Q(0),Q(0),Q(1)),(Q(1),Q(0),Q(1))),False))
 test('convex_subtract_tiny_positive',lambda:eq(sum(area(p) for p in convex_subtract([vec(p) for p in [(0,0),(1,0),(1,1),(0,1)]],[vec(p) for p in [(0,0),(1,0),(1,Q(1)-Q(1,10**20)),(0,Q(1)-Q(1,10**20))]])),Q(1,10**20)))
 test('triangle_distance_above',lambda:eq(triangle_distance([vec(p) for p in [(0,0,0),(1,0,0),(0,1,0)]],[vec(p) for p in [(0,0,1),(1,0,1),(0,1,1)]])[0],Q(1)))
 test('3D_vertical_intersection',lambda:eq(bool(triangle_intersection([vec(p) for p in [(0,0,0),(2,0,0),(0,2,0)]],[vec(p) for p in [(1,0,-1),(1,0,1),(1,1,0)]])),True))
 test('conservative_norm_bound',lambda:eq(upper_sqrt(Q(2))**2>=2,True))
 test('float_storage_not_nominal_exact',lambda:eq(Q(b32(Q(1000)+Q(1,1000000)))==Q(1000),True))
finally:
 builtins.open=old_open;Path.open=old_path_open
for p in sorted((R/'scripts').glob('*.py')):ast.parse(p.read_text(),filename=str(p))
results.append({'id':'all_local_python_AST_parse','status':'passed','source':'code_only'})
(R/'data/static_controls.json').write_text(json.dumps({'status':'passed','count':len(results),'production_geometry_executions':0,'production_inputs_read':0,'file_access_during_fixtures':'forbidden','results':results},indent=2)+'\n')
print(json.dumps({'status':'passed','synthetic_controls':len(results),'production_geometry_executions':0,'production_inputs_read':0}))
