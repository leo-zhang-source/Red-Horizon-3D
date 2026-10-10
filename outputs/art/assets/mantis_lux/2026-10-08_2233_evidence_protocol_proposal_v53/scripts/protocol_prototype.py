"""B53 isolated protocol prototype. No geometry imports, file discovery, or worker."""
import hashlib, json, math
from fractions import Fraction

CONSTANTS = ('authoritative_inputs','input_path','input_sha256','json_pointer','status')
RECORD = 4194304

class Reject(ValueError): pass
def require(ok, code):
    if not ok: raise Reject(code)
def canonical(x): return json.dumps(x,ensure_ascii=True,sort_keys=True,separators=(',',':'),allow_nan=False).encode('ascii')
def sha(x): return hashlib.sha256(x).hexdigest()

def typed(value, budget=RECORD):
    """Small synthetic inputs only. Production must use the iterative preflight in SPEC."""
    used = [0]
    def charge(n):
        used[0] += n; require(used[0] <= budget, 'typed_value_capacity')
    def visit(x):
        charge(1)
        if x is None or type(x) is bool: return x
        if type(x) is int:
            require(abs(x).bit_length() <= 2048,'integer_bits'); charge(len(str(x))); return x
        if isinstance(x,Fraction):
            require(max(abs(x.numerator).bit_length(),x.denominator.bit_length()) <= 2048,'fraction_bits')
            charge(len(str(x.numerator))+len(str(x.denominator))+16)
            return {'$q':[str(x.numerator),str(x.denominator)]}
        if type(x) is float:
            require(math.isfinite(x),'nonfinite'); return {'$f64':x.hex()}
        if type(x) is str:
            require(len(x) <= budget,'string_char_capacity')
            charge(len(canonical(x))); return x
        if isinstance(x,(tuple,list)):
            require(len(x) <= budget//2,'array_length_capacity'); charge(len(x))
            return [visit(y) for y in x]
        if type(x) is dict:
            require(all(type(k) is str and not k.startswith('$') for k in x),'reserved_or_invalid_key')
            charge(len(x)*4)
            return {k:visit(v) for k,v in x.items()}
        raise Reject('unsupported_type')
    result = visit(value)
    require(len(canonical(result)) <= budget,'typed_wire_capacity')
    return result

def untyped(x):
    if isinstance(x,list): return [untyped(v) for v in x]
    if isinstance(x,dict):
        if set(x)=={'$q'}: return Fraction(int(x['$q'][0]),int(x['$q'][1]))
        if set(x)=={'$f64'}: return float.fromhex(x['$f64'])
        return {k:untyped(v) for k,v in x.items()}
    return x

def descriptor(table, constants, registration_sha, schema_sha):
    require(set(constants)==set(CONSTANTS),'constant_keys')
    d={'version':1,'logical_table':table,'binding':typed(constants),
       'registration_sha256':registration_sha,'schema_sha256':schema_sha}
    return d,sha(canonical(d))

def envelope(seq, scope, record, desc, previous):
    d, dh = desc
    require(seq >= 1,'sequence')
    for key in CONSTANTS:
        require(key in record and typed(record[key])==d['binding'][key],'nonconstant_binding')
    body={k:v for k,v in record.items() if k not in CONSTANTS}
    require('id' in body,'legacy_id_missing')
    unsigned={'seq':seq,'scope':scope,'meta':dh,'previous':previous,'payload':typed(body)}
    row=dict(unsigned,sha256=sha(canonical(unsigned)))
    raw=canonical(row)+b'\n'; require(len(raw)<=RECORD,'record_bytes')
    return raw

def expand(raw,desc,seq,previous):
    require(raw.endswith(b'\n'),'truncated_row')
    def unique(pairs):
        d={}
        for k,v in pairs: require(k not in d,'duplicate_json_key'); d[k]=v
        return d
    row=json.loads(raw,object_pairs_hook=unique)
    require(canonical(row)+b'\n'==raw,'noncanonical_row')
    require(set(row)=={'seq','scope','meta','previous','payload','sha256'},'row_keys')
    unsigned={k:v for k,v in row.items() if k!='sha256'}
    require(row['sha256']==sha(canonical(unsigned)),'row_digest')
    require(row['meta']==desc[1]==sha(canonical(desc[0])),'descriptor_digest')
    require(row['seq']==seq and row['previous']==previous,'sequence_chain')
    require(not set(row['payload']).intersection(CONSTANTS),'binding_override')
    return row,untyped(dict(row['payload'],**desc[0]['binding']))

class Ledger:
    """No IO: preallocation ledger; actual writes must report success independently."""
    def __init__(self,table_limit,total_limit,reserve,record_limit,row_limit):
        self.table_limit=table_limit; self.total_limit=total_limit; self.reserve=reserve
        self.record_limit=record_limit; self.row_limit=row_limit
        self.total=reserve; self.tables={}; self.pending=None; self.attempts=0; self.failed=False
    def open_table(self,name,metadata_max):
        require(not self.failed and self.pending is None,'ledger_stopped')
        require(name not in self.tables,'duplicate_logical_table')
        require(metadata_max<=self.table_limit,'metadata_table_capacity')
        require(self.total+metadata_max<=self.total_limit,'metadata_total_capacity')
        self.tables[name]=dict(reserved=metadata_max,committed_bytes=0,committed_rows=0)
        self.total+=metadata_max
    def preallocate(self,name,upper_bound):
        require(not self.failed and self.pending is None,'ledger_stopped')
        self.attempts+=1
        t=self.tables[name]
        try:
            require(t['committed_rows']+1<=self.row_limit,'row_count_capacity')
            require(0<upper_bound<=self.record_limit,'single_record_capacity')
            require(t['reserved']+upper_bound<=self.table_limit,'logical_table_capacity')
            require(self.total+upper_bound<=self.total_limit,'total_capacity')
        except Reject: self.failed=True; raise
        t['reserved']+=upper_bound; self.total+=upper_bound
        self.pending=(name,upper_bound)
    def commit(self,actual_bytes,write_complete=True):
        require(self.pending is not None,'no_reservation')
        name,amount=self.pending
        if not write_complete or not 0<actual_bytes<=amount:
            self.failed=True; raise Reject('partial_or_over_budget_write')
        t=self.tables[name]; t['committed_bytes']+=actual_bytes; t['committed_rows']+=1
        # Release only exact excess after a successful complete write; failure never refunds.
        t['reserved']-=amount-actual_bytes; self.total-=amount-actual_bytes
        self.pending=None
    def complete(self): return not self.failed and self.pending is None

def validate_toy_tree(records,root_left,root_right,self_pairs=True,complete=True):
    """Full product tree integrity; toy witnesses only, NEVER production predicates."""
    seen={}; frontier={'p':(root_left,root_right)}
    for r in records:
        key=r['id']; require(key not in seen,'duplicate_tree_id'); require(key in frontier,'orphan_or_order')
        left,right=frontier.pop(key); require(r['left']==left and r['right']==right,'wrong_left_right')
        seen[key]=r; kind=r['kind']
        if kind in ('split_left','split_right'):
            expected='split_left' if len(left)>=len(right) else 'split_right'
            require(kind==expected and max(len(left),len(right))>1,'wrong_split_kind')
            require(r['children']==[key+'0',key+'1'],'missing_or_wrong_children')
            if kind=='split_left':
                m=len(left)//2; children=[(left[:m],right),(left[m:],right)]
            else:
                m=len(right)//2; children=[(left,right[:m]),(left,right[m:])]
            require(all(a and b for a,b in children),'empty_child')
            frontier.update(zip(r['children'],children))
        elif kind=='self_diagonal_or_reversed':
            require(self_pairs and len(left)==len(right)==1 and left[0]>=right[0],'wrong_self_class')
        elif kind=='excluded':
            require(not(self_pairs and len(left)==len(right)==1 and left[0]>=right[0]),'wrong_excluded_class')
            require(r['witness']=={'toy_max_left':max(left),'toy_min_right':min(right)} and max(left)<min(right),'bad_exclusion_witness')
        elif kind=='tested':
            require(len(left)==len(right)==1 and (not self_pairs or left[0]<right[0]),'wrong_tested_class')
            require(r['witness']=={'toy_sum':left[0]+right[0]},'bad_tested_witness')
        else: raise Reject('unknown_class')
    if complete: require(not frontier,'incomplete_tree')
    return sorted(frontier)

def state_gate(registration,authorization,marker,receipt,observation,coordination=None):
    """Coordinator cache deliberately ignored; deny every ambiguous execution state."""
    if marker is None:
        return 'unissued_or_missing_marker_not_restart_authority'
    if marker.get('registration')!=registration or marker.get('authorization')!=authorization:
        return 'conflict_spent_no_restart'
    if not receipt or not observation: return 'incomplete_spent_no_restart'
    required=('task','registration','authorization','marker_sha','input_sha','scripts_sha','runtime_sha','invocation')
    if any(receipt.get(k) is None or receipt.get(k)!=observation.get(k) for k in required):
        return 'conflict_spent_no_restart'
    if receipt['registration']!=registration or receipt['authorization']!=authorization:
        return 'conflict_spent_no_restart'
    if receipt['marker_sha']!=sha(canonical(marker)):
        return 'conflict_spent_no_restart'
    if any(marker.get(k)!=receipt.get(k) for k in required if k!='marker_sha'):
        return 'conflict_spent_no_restart'
    obs_required={'hashes_valid','same_process_clock','exit_code','all_stages','first_failure',
                  'monitor_error','descendants_alive','inputs_unchanged',
                  'worker_lifetime','supervisor_lifetime','overall_lifetime'}
    if not obs_required<=set(observation): return 'incomplete_spent_no_restart'
    if not (receipt.get('prepared') and receipt.get('hashes_valid') and observation.get('hashes_valid')
            and observation.get('same_process_clock') and observation.get('exit_code')==0
            and observation.get('all_stages') and not observation.get('first_failure')
            and not observation.get('monitor_error') and not observation.get('descendants_alive')
            and observation.get('inputs_unchanged')): return 'failed_spent_no_restart'
    for key,cap in [('worker_lifetime',1680),('supervisor_lifetime',1740),('overall_lifetime',1800)]:
        value=observation.get(key)
        if type(value) not in (int,float) or not math.isfinite(value) or not 0<=value<=cap:
            return 'deadline_spent_no_restart'
    return 'complete_pending_C_spent_no_restart'

def clock_delta(start,end):
    require(start['domain']==end['domain'] and start['pid']==end['pid'],'cross_process_clock')
    value=end['value']-start['value']
    require(math.isfinite(value) and value>=0,'invalid_clock_delta')
    return value
