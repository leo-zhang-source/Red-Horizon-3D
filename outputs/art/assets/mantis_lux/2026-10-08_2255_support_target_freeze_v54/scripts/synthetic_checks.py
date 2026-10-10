"""Independent literal fixtures ONLY. No project geometry read; no production entry imports."""
import sys,os,json,ast,time,hashlib,subprocess
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.dont_write_bytecode=True
from fractions import Fraction as Q
import math_core as M
import source_proof as S
import area_freeze as A
import runtime_support as U
from execution_support import bounded_ps
RUN=Path(__file__).resolve().parents[1];OUT=Path(sys.argv[1]);OUT.mkdir(exist_ok=True)
checks=[]
def ok(name,value=True):
 assert value,name
 checks.append(name)
def fails(name,fn,kind):
 try:fn()
 except M.Stop as e:assert e.kind==kind,(name,e.kind,e.detail);checks.append(name);return e
 raise AssertionError(name+' failed to reject')
limits=json.loads((RUN/'data/parameters.json').read_text());mathlimits=limits['math_limits'];M.set_budget(M.Budget(dict(mathlimits,fraction_bits=16384),time.monotonic,time.monotonic()+120))
# Exact coefficients, hand-derived extrema and roots. No real hull coordinates.
for name,p in [('positive',[1]),('zero',[0]),('endpoint_zero',[0,1]),('double_zero',[Q(1,4),-1,1]),('double_with_endpoint',[0,Q(1,4),-1,1]),('boundary_both',[0,1,-1])]:
 M.nonnegative(list(map(Q,p)));ok('sign_'+name)
for name,p in [('negative_constant',[-1]),('negative_middle',[Q(3,16),-1,1]),('negative_endpoint',[1,-2]),('negative_with_zeros',[0,-1,1]),('small_negative',[Q(-1,2**120)])]:
 e=fails('sign_'+name,lambda p=p:M.nonnegative(list(map(Q,p))),'COUNTEREXAMPLE');ok('negative_witness_'+name,M.peval(list(map(Q,p)),e.detail['t'])<0)
p=M.pmul([Q(-1,4),1],[Q(-3,4),1]);ok('polynomial_product',p==[Q(3,16),-1,1]);ok('division',M.exactdiv(p,[Q(-1,4),1])==[Q(-3,4),1])
square=M.ccw([(0,0),(4,0),(4,4),(0,4)]);half=M.clip_line(square,(1,0,-2));ok('clip_area',M.area(half)==8);ok('difference_union',sum(map(M.area,M.difference(square,half)))+M.area(half)==16);ok('closed_boundary_interval',M.segment_interval((-1,0),(5,0),square)==(Q(1,6),Q(5,6)));ok('point_boundary',S.inside((Q(0),Q(0)),square));ok('no_float_area',isinstance(M.area([(0,0),(1,0),(0,1)]),Q))
# A square annulus with known area 12, eight original downward bottom triangles.
o=[(-2,-2),(2,-2),(2,2),(-2,2)];i=[(-1,-1),(1,-1),(1,1),(-1,1)];vs=[(Q(x),Q(y),Q('80.5')) for x,y in o+i];ts=[]
for k in range(4):
 n=(k+1)%4
 for t in [[k,n,4+n],[k,4+n,4+k]]:ts.append(list(reversed(t)))
ann,outer,inner,den=S.annulus({'vertices':vs,'triangles':ts},lambda x:None,4);ok('annulus_exact_area',den==12);ok('annulus_loops',len(outer)==len(inner)==4)
fails('annulus_missing_triangle',lambda:S.annulus({'vertices':vs,'triangles':ts[:-1]},lambda x:None,4),'UNPROVED')
# Full envelope: overlapping planes, small interior higher triangle, vertical fibre.
def src(name,t):return S.records({name:{'vertices':t,'triangles':[[0,1,2]]}})[0]
r=M.ccw([(0,0),(2,0),(2,2),(0,2)])
a=src('baseA',[(0,0,60),(2,0,60),(2,2,60)]);b=src('baseB',[(0,0,60),(2,2,60),(0,2,60)]);high=src('high',[(Q(1,2),Q(1,2),61),(Q(3,2),Q(1,2),61),(1,Q(3,2),61)])
cells,rel=S.build_envelope([a,b,high],r,lambda x:None);ok('envelope_union',sum(M.area(c['poly']) for c in cells)==4);ok('highest_interior',any(c['owner']['id'][0]=='high' for c in cells));S.qualify_cells(cells,r,[r],[r],lambda x:None);ok('positive_qualifications');S.all_closed(cells,rel,r,r,[r],[r],lambda x:None);ok('closed_qualifications')
fails('missing_source',lambda:S.qualify_cells([{'poly':r,'owner':None}],r,[r],[r],lambda x:None),'UNPROVED')
v=src('vertical',[(1,0,60),(1,2,60),(1,1,90)]);pieces,pts=S.fibre_pieces((Q(0),Q(1)),(Q(2),Q(1)),[a,b,v]);ok('vertical_max_point',max(z for t,z,n in pts)==90)
fails('vertical_overcap',lambda:S.closed_segment((Q(0),Q(1)),(Q(2),Q(1)),[a,b,v],r,[r],[r],lambda x:None,0),'COUNTEREXAMPLE')
fails('shell_vertical_rear',lambda:S.shell_check([v],[r],lambda x:None),'COUNTEREXAMPLE')
# Integral fixtures: constant slope zero area exactly; curved band rigorous enclosure.
flat=[M.ccw([(0,0),(2,0),(2,3),(0,3)])];res=A.freeze(flat,Q(6),lambda x:None);ok('flat_exact_area',res['area_D_exact']==res['Aplan_lower']==res['Aplan_upper']==6)
curve=[M.ccw([(0,-781),(1,-781),(1,-773),(0,-773)])];res=A.freeze(curve,Q(8),lambda x:None);ok('curved_lower_ge_XY',res['Aplan_lower']>8);ok('curved_global_upper',res['Aplan_upper']<10);ok('strict_width',0<res['enclosure_width']<=Q(1,10**6));lo,hi=A.sqrt_polynomials()
for t in [Q(0),Q(1,4),Q(1,2),Q(3,4),Q(1)]:
 u=9*t*t*(1-t)*(1-t);lv=M.peval(lo,t);hv=M.peval(hi,t);ok('sqrt_rational_square_'+str(t),0<lv<=hv and lv*lv<=1+u<=hv*hv)
fails('area_fraction_independent',lambda:A.freeze(flat,Q(20),lambda x:None),'COUNTEREXAMPLE')
# Resource and seal failures independently falsify success.
valid={'status':'QUALIFIED_TARGET_FROZEN','all_stages_complete':True,'within_worker_deadline':True}
ok('valid_gate',U.final_gate(valid,0,True,True,1,2,True))
for name,arguments in [('nonzero',(valid,2,True,True,1,2,True)),('hash_changed',(valid,0,False,True,1,2,True)),('resource',(valid,0,True,False,1,2,True)),('late_close',(valid,0,True,True,3,2,True)),('proof_hash',(valid,0,True,True,1,2,False))]:ok('reject_'+name,not U.final_gate(*arguments))
limits_io=dict(limits['limits'],evidence_total_bytes=100000,metadata_reserve_bytes=4096,file_bytes=10000,record_bytes=1024,shard_bytes=1000,max_shards=2,records=2)
fails('oversized_record',lambda:U.encode({'x':'a'*2000},1024),'RESOURCE_STOP')
qdir=OUT/'io';qdir.mkdir();j=U.Journal(qdir,qdir,limits_io);j.emit({'a':1});j.emit({'a':2});fails('record_attempt_not_committed',lambda:j.emit({'a':3}),'RESOURCE_STOP');ok('attempt_counts',j.attempts==3 and j.records==2);j.close()
u=U.tree_sample('10 1 10 100\n11 10 11 200\n12 11 11 300\n13 1 11 400\n',10,11,True);ok('whole_tree_orphans',u['rss_bytes']==1000*1024 and u['pids']==[10,11,12,13])
fails('ps_unobserved',lambda:U.tree_sample('11 1 11 1',10),'OBSERVATION_FAILURE');fails('escaped_group',lambda:U.tree_sample('10 1 10 1\n11 10 11 1\n12 11 12 1',10,11,True),'OBSERVATION_FAILURE');fails('ps_duplicate',lambda:U.parse_ps('10 1 10 1\n10 1 10 1'),'OBSERVATION_FAILURE')
actual=U.tree_sample(bounded_ps().decode('ascii'),os.getpid());ok('native_ps_observes_self',os.getpid() in actual['pids'])
old=M.B;M.set_budget(M.Budget({'fraction_bits':8,'ops':1}));fails('bit_budget',lambda:M.q(Q(1,2**10)),'RESOURCE_STOP');M.B.tick();fails('counter_before_increment',lambda:M.B.tick(),'RESOURCE_STOP');ok('committed_counter',M.B.counts['ops']==1);M.set_budget(M.Budget({},lambda:2,1));fails('deadline',lambda:M.B.tick(),'RESOURCE_STOP');M.set_budget(old)
# Lower-bound boundary-owner extension: true complete S is high on the boundary,
# but a rational interior witness must be produced rather than reporting false boundary S.
badbase=src('lowbase',[(0,0,50),(2,0,50),(1,2,50)])
edgehigh=src('boundary_vertical',[(0,0,50),(2,0,50),(1,0,70)])
poly=M.ccw([(Q(1,2),0),(Q(3,2),0),(1,1)])
e=M.Stop('COUNTEREXAMPLE',{'condition':'lower_thickness','xy':(Q(1),Q(0)),'qualifying_polygon':poly})
e=S.qualify_negative_witness(e,[badbase,edgehigh]);ok('lower_witness_uses_complete_source',e.kind=='COUNTEREXAMPLE' and e.detail['actual_counterexample_xy'][1]>0 and e.detail['actual_highest_S']==50)
# Degenerate point source with no positive-area projection must still raise S.
point=src('point',[(1,1,90),(1,1,91),(1,1,89)]);ok('point_fibre_highest',S.highest_at_point((Q(1),Q(1)),[a,b,point])[0]==91)
# Input mutation, atomic exclusive marker, finite file and reserve gates.
hfile=OUT/'literal_input.txt';hfile.write_text('literal');binding={'path':str(hfile),'sha256':hashlib.sha256(b'literal').hexdigest()};U.hash_bindings(OUT,[binding]);ok('literal_hash_before')
hfile.write_text('changed');fails('literal_hash_after_reject',lambda:U.hash_bindings(OUT,[binding]),'INPUT_CHANGED')
mark=qdir/'marker.json';U.write_exclusive(mark,{'consumed':True},limits_io,qdir)
try:U.write_exclusive(mark,{'consumed':False},limits_io,qdir)
except FileExistsError:ok('marker_exclusive_existing_consumed')
else:raise AssertionError('marker overwritten')
mark.write_bytes(b'{')
try:U.write_exclusive(mark,{'consumed':False},limits_io,qdir)
except FileExistsError:ok('marker_corrupt_still_consumed')
else:raise AssertionError('corrupt marker overwritten')
fails('output_file_bound',lambda:U.inspect_tree(qdir,dict(limits_io,file_bytes=1)),'RESOURCE_STOP')
fails('metadata_reserve_in_total',lambda:U.inspect_tree(qdir,dict(limits_io,evidence_total_bytes=4100)),'RESOURCE_STOP')
from execution_support import Observer
obs=Observer(OUT,limits_io,os.getpid(),time.monotonic()-300,OUT/'unused_resource.log')
# Restore runtime keys because IO fixture limits above retain the registered clock values.
fails('supervisor_same_clock_deadline',obs.check,'RESOURCE_STOP')

# Syntax only: production modules are read as text, never imported or executed.
for f in sorted((RUN/'scripts').glob('*.py')):ast.parse(f.read_text(),filename=str(f));ok('syntax_'+f.name)
code_refs=[{'path':str(f.relative_to(RUN)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()} for f in sorted((RUN/'scripts').glob('*.py'))]
result={'code_refs':code_refs,'scope':'literal-only; production entry never imported/executed; no actual geometry read','passed':len(checks),'checks':checks,'math_counts':M.B.counts,'production_numeric':0}
(OUT/'checks.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':len(checks),'scope':result['scope']}))

# Runtime fingerprint only: safe imports, no production entry. -I -S disables user/site imports.
import secrets,traceback,selectors,threading,sysconfig,platform,importlib.util
runtime_files={Path(sys.executable).resolve(),Path('/bin/ps')}
modules=[]
for name,module in sorted(sys.modules.items()):
 f=getattr(module,'__file__',None)
 if f and Path(f).is_file():
  path=Path(f).resolve();runtime_files.add(path);modules.append({'module':name,'file':str(path)})
  cached=getattr(module,'__cached__',None)
  if cached and Path(cached).is_file():runtime_files.add(Path(cached).resolve())
for f in [Path(sysconfig.get_config_var('LIBDIR') or '')/(sysconfig.get_config_var('LDLIBRARY') or 'nonexistent'),Path('/System/Library/CoreServices/SystemVersion.plist')]:
 if f.is_file():runtime_files.add(f.resolve())
refs=[{'path':str(p),'sha256':U.hash_file(p)} for p in sorted(runtime_files) if not p.is_relative_to(RUN)]
runtime={'executable':str(Path(sys.executable).resolve()),'version':sys.version,'flags':str(sys.flags),'platform':platform.platform(),'uname':list(platform.uname()),'module_files':modules,'runtime_inputs':refs,'OS_dependency_limit':'Apple dyld shared-cache system libraries are identified by OS build/SystemVersion plist rather than copied or independently hashed; no claim to bytewise bind the whole OS','production_import_policy':'-I -S -B; script directory inserted explicitly; pure stdlib and five registered local modules only'}
(OUT/'runtime.json').write_text(json.dumps(runtime,indent=2)+'\n')
print(json.dumps({'runtime_files':len(refs),'isolated':sys.flags.isolated,'no_site':sys.flags.no_site}))
