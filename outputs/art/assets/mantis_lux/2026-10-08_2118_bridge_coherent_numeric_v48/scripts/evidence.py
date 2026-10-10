"""Bounded evidence writer and single-run failure state. JSONL tables are streaming."""
from pathlib import Path
from fractions import Fraction
from collections import Counter
import json,hashlib,time,os

class Halt(Exception):
 def __init__(self,category,code,witness):self.category=category;self.code=code;self.witness=witness;super().__init__(code)

def encode(x):
 if isinstance(x,Fraction):return [str(x.numerator),str(x.denominator)]
 if isinstance(x,tuple):return list(x)
 if isinstance(x,set):return sorted(x)
 raise TypeError(type(x).__name__)
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()

class Evidence:
 def __init__(self,root,limits):
  self.root=Path(root);self.limits=limits;self.started=time.monotonic();self.counts=Counter();self.streams={};self.bytes=0;self.blocks={};self.phase='initialization';self.completed=[];self.last_progress=0;self.input_bindings=[]
 def check(self,ok,category,code,witness=None):
  if not ok:raise Halt(category,code,witness)
 def tick(self):
  self.check(time.monotonic()-self.started<self.limits['worker_seconds'],'RESOURCE_STOP','worker_wall_limit',{'phase':self.phase})
 def ensure(self,category,n=1):
  self.tick();limit=self.limits['pair_limit'] if category.startswith('pair_') else self.limits.get(category,self.limits['events'])
  self.check(self.counts[category]+n<=limit,'RESOURCE_STOP','capacity_'+category,{'before':self.counts[category],'pending_allocation':n,'limit':limit})
 def reserve(self,category,n=1):
  self.tick();limit=self.limits['pair_limit'] if category.startswith('pair_') else self.limits.get(category,self.limits['events'])
  self.check(self.counts[category]+n<=limit,'RESOURCE_STOP','capacity_'+category,{'before':self.counts[category],'requested':n,'limit':limit})
  self.counts[category]+=n
 def rational_check(self,x):
  if isinstance(x,Fraction):self.check(max(x.numerator.bit_length(),x.denominator.bit_length())<=self.limits['fraction_bits'],'RESOURCE_STOP','rational_bit_limit',{'numerator_bits':x.numerator.bit_length(),'denominator_bits':x.denominator.bit_length()})
  elif isinstance(x,dict):
   for v in x.values():self.rational_check(v)
  elif isinstance(x,(tuple,list,set)):
   for v in x:self.rational_check(v)
 def emit(self,table,record):
  self.reserve(('pair_output_' if 'pair' in table else 'records_')+table)
  record=dict(record)
  if self.input_bindings:
   primary=next((r for r in self.input_bindings if r['path'].endswith('source_geometry.json')),self.input_bindings[0]) if table in ('original_sources','source_sheet_connectivity') else self.input_bindings[0]
   record.setdefault('id',table+'.%09d'%self.counts[('pair_output_' if 'pair' in table else 'records_')+table]);record.setdefault('input_path',primary['path']);record.setdefault('input_sha256',primary['sha256']);record.setdefault('json_pointer','');record.setdefault('derived_from',record.get('reference_ids',record.get('source_ids',record.get('id'))));record.setdefault('status','numeric_evidence_pending_independent_review');record['authoritative_inputs']=self.input_bindings
  self.rational_check(record)
  chunks=[];size=1
  for chunk in json.JSONEncoder(default=encode,allow_nan=False,separators=(',',':')).iterencode(record):
   addition=len(chunk.encode());self.check(size+addition<=4*1024**2,'RESOURCE_STOP','single_record_limit',{'table':table,'bytes_before':size,'next_chunk_bytes':addition});chunks.append(chunk);size+=addition
  line=''.join(chunks)+'\n'
  if table not in self.streams:
   p=self.root/'data/evidence'/f'{table}.jsonl';self.streams[table]=p.open('x');self.blocks[table]={'path':str(p.relative_to(self.root)),'bytes':0,'records':0}
  b=self.blocks[table]
  self.check(b['bytes']+size<=self.limits['file_bytes'] and self.bytes+size<=self.limits['total_bytes']-4*1024**2,'RESOURCE_STOP','evidence_size_limit',{'table':table,'file_bytes':b['bytes'],'total_bytes':self.bytes})
  self.streams[table].write(line);self.streams[table].flush();b['bytes']+=size;b['records']+=1;self.bytes+=size
 def progress(self,phase):
  self.phase=phase;self.tick()
  if time.monotonic()-self.last_progress>2:
   self.save('progress.json',{'phase':phase,'elapsed_seconds':time.monotonic()-self.started,'counters':self.counts,'completed':self.completed});self.last_progress=time.monotonic()
 def save(self,name,value):
  p=self.root/'data'/name;s=json.dumps(value,default=encode,indent=2,allow_nan=False)+'\n'
  if len(s.encode())>4*1024**2:raise Halt('RESOURCE_STOP','metadata_file_limit',{'name':name})
  tmp=p.with_suffix('.writing');tmp.write_text(s);os.replace(tmp,p)
 def close(self):
  for f in self.streams.values():f.close()
  for b in self.blocks.values():b['sha256']=sha(self.root/b['path'])
