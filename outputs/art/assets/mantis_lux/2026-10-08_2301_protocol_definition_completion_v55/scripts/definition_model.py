"""EP1.1 literal definition model. No production imports, geometry, or file IO."""
import json,hashlib,math
from fractions import Fraction
class Reject(ValueError):pass
def need(ok,reason):
 if not ok:raise Reject(reason)
def canonical(v):return json.dumps(v,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def digest(v):return hashlib.sha256(canonical(v)).hexdigest()

def legacy_projection(x,active=None):
 if active is None:active=set()
 if x is None or type(x) in (bool,str):return x
 if type(x) is int:need(abs(x).bit_length()<=2048,'integer_bits');return x
 if type(x) is float:need(math.isfinite(x),'nonfinite');return x
 if type(x) is Fraction:
  need(max(abs(x.numerator).bit_length(),x.denominator.bit_length())<=2048,'fraction_bits')
  return [str(x.numerator),str(x.denominator)]
 need(type(x) in (list,tuple,set,dict),'old_unsupported_type')
 need(id(x) not in active,'cycle');active.add(id(x))
 try:
  if type(x) in (list,tuple,set):
   try:items=sorted(x) if type(x) is set else x
   except TypeError:raise Reject('old_set_unsortable')
   return [legacy_projection(v,active) for v in items]
  out={}
  for k,v in x.items():
   need(k is None or type(k) in (str,int,float,bool),'old_unsupported_key')
   if type(k) is float:need(math.isfinite(k),'nonfinite_key')
   # Exact primitive key projection in registered CPython JSON semantics.
   name=next(iter(json.loads(json.dumps({k:0},allow_nan=False))))
   need(name not in out,'projected_key_collision')
   out[name]=legacy_projection(v,active)
  return out
 finally:active.remove(id(x))

def typed(v):
 if v is None:return ['null']
 if type(v) is bool:return ['bool',v]
 if type(v) is int:need(abs(v).bit_length()<=2048,'integer_bits');return ['int',str(v)]
 if type(v) is float:need(math.isfinite(v),'nonfinite');return ['f64',v.hex()]
 if type(v) is str:return ['str',v]
 if type(v) is list:return ['list',[typed(x) for x in v]]
 if type(v) is dict:
  need(all(type(k) is str for k in v),'projected_keys_required')
  return ['dict',[[k,typed(v[k])] for k in sorted(v)]]
 raise Reject('not_legacy_json_value')
def untyped(t):
 need(type(t) is list and len(t) in (1,2),'tag_shape')
 tag=t[0]
 if tag=='null':need(len(t)==1,'null_shape');return None
 need(len(t)==2,'tag_payload_missing');v=t[1]
 if tag=='bool':need(type(v) is bool,'bool_shape');return v
 if tag=='int':
  need(type(v) is str,'int_shape')
  try:n=int(v)
  except ValueError:raise Reject('int_syntax')
  need(str(n)==v and abs(n).bit_length()<=2048,'int_canonical');return n
 if tag=='f64':
  need(type(v) is str,'float_shape')
  try:n=float.fromhex(v)
  except ValueError:raise Reject('float_syntax')
  need(math.isfinite(n) and n.hex()==v,'float_canonical');return n
 if tag=='str':need(type(v) is str,'string_shape');return v
 if tag=='list':need(type(v) is list,'list_shape');return [untyped(x) for x in v]
 if tag=='dict':
  need(type(v) is list,'dict_shape');out={};last=None
  for item in v:
   need(type(item) is list and len(item)==2 and type(item[0]) is str,'dict_item')
   k,value=item;need(last is None or last<k,'dict_key_order_or_duplicate');last=k;out[k]=untyped(value)
  return out
 raise Reject('unknown_tag')
def equal(a,b):return canonical(typed(a))==canonical(typed(b))

UNSIGNED=('seq','scope','meta','previous','payload')
def row(unsigned):
 need(set(unsigned)==set(UNSIGNED),'unsigned_exact_five')
 need(type(unsigned['seq']) is int and unsigned['seq']>=1,'sequence_type')
 for name in ('scope','meta','previous'):
  value=unsigned[name];need(type(value) is str and len(value)==64 and all(c in '0123456789abcdef' for c in value),'hash_reference_shape')
 need(type(untyped(unsigned['payload'])) is dict,'payload_object')
 return dict(unsigned,sha256=digest(unsigned))
def verify_row(r):
 need(set(r)==set(UNSIGNED)|{'sha256'},'row_exact_six')
 need(row({k:r[k] for k in UNSIGNED})==r,'row_hash_mismatch');return True

def verify_graph(nodes,roots,observed):
 """Small literal DAG: recipes independently derive expected values from primitive roots."""
 done=dict(roots);active=set()
 def visit(k):
  if k in done:return done[k]
  need(k in nodes,'missing_upstream_rule');need(k not in active,'cyclic_upstream');active.add(k)
  deps,recipe=nodes[k];values=[visit(d) for d in deps];expected=recipe(*values)
  need(k in observed and equal(observed[k],expected),'upstream_not_complete')
  done[k]=expected;active.remove(k);return expected
 for k in nodes:visit(k)
 return done

def expected_scopes(facts):
 """Literal analogy to six call rules; facts are validated independently, not catalog-derived."""
 s=facts['segments'];p=facts['patches'];faces=facts['faces'];sources=facts['sources'];maps=facts['maps'];jobs=facts['role_jobs']
 out={
 'PA':[dict(key=['PA'],left=s,right=s,self=True)],
 'HP':[dict(key=['HP'],left=p,right=p,self=True)],
 'KS':[dict(key=['KS'],left=list(range(len(faces))),right=list(range(len(faces))),self=True)],
 'KO':[dict(key=['KO'],left=list(range(len(faces))),right=sources,self=False)],
 'FP':[], 'RP':[]}
 for f in faces:
  if f['role'] in ('side','foot_side'):continue
  local=[m for m in maps if m['face']==f['id']];ids=list(range(len(local)))
  out['FP'].append(dict(key=['FP',f['id']],left=ids,right=ids,self=True))
 for j in jobs:
  ids=list(range(j['pieces']));out['RP'].append(dict(key=['RP']+j['key'],left=ids,right=ids,self=True))
 return out
def verify_catalog(expected,actual):
 need(set(expected)==set(actual),'entire_table_omission')
 for table,items in expected.items():
  need(len(actual[table])==len(items),'entire_scope_omission_or_extra')
  for a,b in zip(items,actual[table]):need(equal(a,b),'scope_root_context_order')
 return True
def verify_stages(required,observed):
 need(len(required)==len(set(required)) and len(observed)==len(set(observed)),'duplicate_stage')
 need(set(required)==set(observed),'missing_or_extra_stage')

def stream(expected,events):
 position=0;active=None;closed=0
 for action,key in events:
  if action=='begin':
   need(active is None,'scope_interleave');need(position<len(expected) and key==expected[position],'scope_order_or_reopen')
   active=key
  elif action=='row':need(active is not None and key==active,'row_orphan_or_wrong_scope')
  elif action=='end':
   need(active is not None and key==active,'bad_scope_end');active=None;position+=1;closed+=1
  else:raise Reject('unknown_event')
 need(active is None and closed==len(expected),'missing_scope_or_end')
 return True

def resolve(namespace,owner,key,declarations):
 matches=[d for d in declarations if d['namespace']==namespace and equal(d['owner'],owner) and equal(d['key'],key)]
 need(len(matches)==1,'reference_cardinality');return matches[0]
def shape(values,kind):
 if kind=='one':need(type(values) in (int,str),'one_scalar');return [values]
 if kind=='nullable':return [] if values is None else shape(values,'one')
 if kind=='must_null':need(values is None,'must_null');return []
 need(type(values) is list,'list_required')
 if kind=='empty':need(values==[],'must_empty');return []
 limits={'+':(1,None),'*':(0,None),'two':(2,2),'three':(3,3),'one_list':(1,1)}
 need(kind in limits,'unknown_shape');lo,hi=limits[kind]
 need(len(values)>=lo and (hi is None or len(values)<=hi),'wrong_shape_cardinality')
 need(all(type(v) in (int,str) for v in values),'reference_element_type');return values
def index_reserve(current,additional,table_limit,total_current,total_limit):
 need(additional>=0 and current+additional<=table_limit,'index_table_capacity')
 need(total_current+additional<=total_limit,'index_total_capacity')
 return current+additional,total_current+additional

class Marker:
 def __init__(self,exists=False,history=False):self.state='spent' if exists or history else 'precheck';self.used=exists or history
 def op(self,operation):
  if self.state=='precheck':
   if operation in ('stream_hash','control_identity'):return
   if operation=='create_exclusive':self.state='created';self.used=True;return
   raise Reject('production_before_durable_marker')
  if self.state=='created':
   if operation=='fsync_file_and_directory':self.state='durable';return
   raise Reject('marker_not_durable_spent')
  if self.state=='durable':
   if operation in ('parse_geometry','construct','solve','stream_hash'):return
   raise Reject('duplicate_or_invalid_operation')
  raise Reject('spent_no_restart')
