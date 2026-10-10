"""P-directed output-only fixture tests and fullAST mathematical identity audit."""
from pathlib import Path
import sys,json,ast,struct,copy,hashlib
sys.dont_write_bytecode=True
import numpy as np
from strict_json_schema import native,encode_json
RUN=Path(__file__).resolve().parents[1];mapping=json.loads((RUN/'data/schema2_copy_map.json').read_text());tests=[]
def ck(n,ok):tests.append({'test':n,'passed':bool(ok)});assert ok,n
value={'boolean':[np.bool_(True),np.bool_(False),True,False],'nested':{'f64':np.float64(1.2345678901234567),'f32':np.float32(.125),'i64':np.int64(2**63-1),'u64':np.uint64(2**64-1),'i32':np.int32(-7)},'sequence':(np.float64(-0.0),None,'text')};encoded=encode_json(value);decoded=json.loads(encoded)
ck('nested NumPy bool native types',all(type(x) is bool for x in decoded['boolean']))
ck('nested signed and unsigned64 integers exactly preserved',decoded['nested']['i64']==2**63-1 and decoded['nested']['u64']==2**64-1)
ck('float64 all bits preserved',struct.pack('d',decoded['nested']['f64'])==struct.pack('d',float(value['nested']['f64'])))
ck('float32 exact represented value retained',decoded['nested']['f32']==value['nested']['f32'].item())
ck('negative zero sign preserved',struct.pack('d',decoded['sequence'][0])==struct.pack('d',-0.0))
ck('predicate values not changed',native(np.float64(1)>0) is True and native(np.float64(-1)>0) is False)
for name,unsupported in [('ndarray',np.array([1,2])),('set',{1,2}),('complex',complex(1,2)),('numpy_complex',np.complex128(1+2j)),('arbitrary',object()),('unsupported_dict_key',{(1,2):3})]:
 try:encode_json({'nested':unsupported})
 except TypeError:ck(name+' rejected',True)
 else:ck(name+' rejected',False)
# Every comparison, arithmetic expression, threshold, and branch remains exactly
# equal after removing only serializer import/call name and approved output names.
class Normalize(ast.NodeTransformer):
 def visit_ImportFrom(self,n):return None if n.module=='strict_json_schema' else self.generic_visit(n)
 def visit_Call(self,n):
  self.generic_visit(n)
  if isinstance(n.func,ast.Name) and n.func.id=='encode_json':n.func=ast.Attribute(value=ast.Name(id='json',ctx=ast.Load()),attr='dumps',ctx=ast.Load())
  return n
 def visit_Constant(self,n):
  if isinstance(n.value,str):
   for output in mapping['outputs']:n.value=n.value.replace(output+'_schema2.json',output+'.json')
  return n
rows=[]
for name in mapping['scripts']:
 original=RUN/'scripts'/(name+'.py');repaired=RUN/'scripts'/(name+'_schema2.py');a=ast.parse(original.read_text());b=Normalize().visit(ast.parse(repaired.read_text()));equal=ast.dump(a,include_attributes=False)==ast.dump(b,include_attributes=False);ck(name+' full normalized AST unchanged',equal);row={'original':original.name,'repaired':repaired.name,'normalized_full_AST_equal':equal,'original_sha256':hashlib.sha256(original.read_bytes()).hexdigest(),'repaired_sha256':hashlib.sha256(repaired.read_bytes()).hexdigest()};rows.append(row)
 ast.parse(repaired.read_text())
ck('all9 remaining stages audited',len(rows)==9)
sup=(RUN/'scripts/run_actual_checks_schema2.py').read_text();ast.parse(sup);ck('supervisor does not rerun passed self stage',"'check_self_intersections.py'" not in sup and "data/self_intersections.json" in sup)
ck('exclusive new supervisor marker and results','actual_check_sequence_started_schema2.json' in sup and 'actual_check_sequence_schema2.json' in sup)
(RUN/'data/schema2_static_audit.json').write_text(json.dumps({'scope':'only synthetic output types and static AST, no actual geometry computation','runtime_numpy_version':np.__version__,'tests':tests,'stage_audits':rows,'all_passed':True},indent=2));print('OUTPUT_SCHEMA_CONTROLS_AND_AST',len(tests),'PASS','NumPy',np.__version__)
