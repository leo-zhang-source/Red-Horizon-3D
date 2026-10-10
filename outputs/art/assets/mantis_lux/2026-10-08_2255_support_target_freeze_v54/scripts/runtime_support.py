"""Bounded IO, hashing, resource parsing and final gates. No production entry/import side effects."""
import os,sys,json,time,hashlib,subprocess,signal,stat
from pathlib import Path
from fractions import Fraction
from math_core import Stop

def size_tree(root,cap_files=4096):
 total=0;rows=[]
 for p in root.rglob('*'):
  if p.is_symlink():raise Stop('RESOURCE_STOP',{'evidence':'symlink not allowed','path':str(p)})
  if p.is_file():
   if len(rows)>=cap_files:raise Stop('RESOURCE_STOP',{'evidence_files':len(rows)})
   size=p.stat().st_size;rows.append((p,size));total+=size
 return total,rows

def inspect_tree(root,limits,allow_reserve=False):
 total,rows=size_tree(root,limits['evidence_files'])
 cap=limits['evidence_total_bytes']-(0 if allow_reserve else limits['metadata_reserve_bytes'])
 if total>cap:raise Stop('RESOURCE_STOP',{'evidence_total':total,'cap':cap})
 for p,n in rows:
  if n>limits['file_bytes']:raise Stop('RESOURCE_STOP',{'evidence_file':str(p),'bytes':n,'cap':limits['file_bytes']})
 return total,len(rows)

def prebound(value,cap,nodes=20000):
 count=0;size=0;stack=[value]
 while stack:
  count+=1
  if count>nodes:raise Stop('RESOURCE_STOP',{'record_nodes':count})
  v=stack.pop()
  if isinstance(v,Fraction):size+=(v.numerator.bit_length()+v.denominator.bit_length())*30103//100000+16
  elif isinstance(v,str):size+=len(v.encode('utf-8'))*6+4
  elif isinstance(v,(int,float,bool)) or v is None:size+=64
  elif isinstance(v,dict):stack.extend(v.keys());stack.extend(v.values());size+=len(v)*4+2
  elif isinstance(v,(list,tuple)):stack.extend(v);size+=len(v)*2+2
  else:raise Stop('EXECUTION_FAULT',{'record_type':type(v).__name__})
  if size>cap:raise Stop('RESOURCE_STOP',{'record_estimated_bytes':size,'cap':cap})
 return size

def encode(v,cap):
 prebound(v,cap)
 b=(json.dumps(v,ensure_ascii=False,separators=(',',':'),default=lambda x:str(x) if isinstance(x,Fraction) else None)+'\n').encode('utf-8')
 if len(b)>cap:raise Stop('RESOURCE_STOP',{'record_bytes':len(b),'cap':cap})
 return b

def write_exclusive(path,value,limits,root,reserve=False):
 b=encode(value,limits['record_bytes']);total,_=inspect_tree(root,limits,reserve)
 cap=limits['evidence_total_bytes']-(0 if reserve else limits['metadata_reserve_bytes'])
 if total+len(b)>cap:raise Stop('RESOURCE_STOP',{'record_reservation':len(b),'available':cap-total,'attempted_not_committed':True})
 with path.open('xb',buffering=0) as f:
  n=f.write(b)
  if n!=len(b):raise Stop('EXECUTION_FAULT',{'short_write':str(path),'attempted':len(b),'committed':n})
  os.fsync(f.fileno())
 return hashlib.sha256(b).hexdigest()

class Journal:
 def __init__(self,root,out,limits):
  self.root=root;self.out=out;self.limits=limits;self.file=None;self.files=[];self.records=0;self.bytes=0;self.start_bytes=inspect_tree(root,limits)[0];self.file_bytes=0;self.attempts=0
 def emit(self,value):
  self.attempts+=1
  if self.records>=self.limits['records']:raise Stop('RESOURCE_STOP',{'records_attempted':self.attempts,'records_committed':self.records})
  data=encode(value,self.limits['record_bytes'])
  if self.start_bytes+self.bytes+len(data)>self.limits['evidence_total_bytes']-self.limits['metadata_reserve_bytes']:raise Stop('RESOURCE_STOP',{'evidence_attempt_bytes':len(data),'committed_bytes':self.bytes})
  if self.file is None or self.file_bytes+len(data)>self.limits['shard_bytes']:
   self.close_current()
   if len(self.files)>=self.limits['max_shards']:raise Stop('RESOURCE_STOP',{'shards':len(self.files)})
   path=self.out/f'proof_{len(self.files):03d}.jsonl';self.file=path.open('xb',buffering=0);self.files.append(path);self.file_bytes=0
  n=self.file.write(data)
  if n!=len(data):raise Stop('EXECUTION_FAULT',{'partial_record_write':str(self.files[-1]),'attempted':len(data),'committed':n})
  self.bytes+=n;self.file_bytes+=n;self.records+=1
 def close_current(self):
  if self.file is not None:os.fsync(self.file.fileno());self.file.close();self.file=None
 def close(self):self.close_current()

def hash_file(path,check=lambda:None,max_bytes=None):
 h=hashlib.sha256();count=0
 with path.open('rb') as f:
  while True:
   check();b=f.read(1024*1024)
   if not b:break
   count+=len(b)
   if max_bytes is not None and count>max_bytes:raise Stop('RESOURCE_STOP',{'hash_input_bytes':count,'path':str(path)})
   h.update(b)
 check();return h.hexdigest()

def hash_bindings(root,refs,check=lambda:None):
 rows=[]
 for x in refs:
  p=Path(x['path']);p=p if p.is_absolute() else root/p
  actual=hash_file(p,check);row={'path':x['path'],'expected':x['sha256'],'actual':actual,'same':actual==x['sha256']};rows.append(row)
  if not row['same']:raise Stop('INPUT_CHANGED',row)
 return rows

def load_bound_json(root,entry,cap,check=lambda:None):
 p=root/entry['path'];n=p.stat().st_size
 if n>cap:raise Stop('RESOURCE_STOP',{'input_JSON_bytes':n,'cap':cap})
 check();raw=p.read_bytes();check()
 if hashlib.sha256(raw).hexdigest()!=entry['sha256']:raise Stop('INPUT_CHANGED',{'path':entry['path'],'during_worker_read':True})
 value=json.loads(raw);del raw;check();return value

def parse_ps(s):
 out={}
 for line in s.splitlines():
  if not line.strip():continue
  x=line.split()
  if len(x)!=4:raise Stop('OBSERVATION_FAILURE',{'ps_row':'field count'})
  pid,ppid,pgid,rss=map(int,x)
  if pid<=0 or ppid<0 or pgid<0 or rss<0 or pid in out:raise Stop('OBSERVATION_FAILURE',{'ps_row':'invalid value or duplicate PID'})
  out[pid]=(ppid,pgid,rss*1024)
 return out

def tree_sample(text,parent,worker=None,worker_live=False):
 rows=parse_ps(text)
 if parent not in rows:raise Stop('OBSERVATION_FAILURE',{'supervisor':'not observed'})
 owned={parent};changed=True
 while changed:
  changed=False
  for pid,(ppid,pgid,rss) in rows.items():
   if ppid in owned and pid not in owned:owned.add(pid);changed=True
 if worker is not None:
  group={pid for pid,r in rows.items() if r[1]==worker};owned|=group
  if worker_live and worker not in rows:raise Stop('OBSERVATION_FAILURE',{'worker':'live but not observed'})
  if worker in rows and rows[worker][1]!=worker:raise Stop('OBSERVATION_FAILURE',{'worker':'process group changed'})
  # Any known worker descendant must remain in the unique owned group.
  descendants={worker};changed=True
  while changed:
   changed=False
   for pid,(ppid,pgid,rss) in rows.items():
    if ppid in descendants and pid not in descendants:descendants.add(pid);changed=True
  if any(pid in rows and rows[pid][1]!=worker for pid in descendants):raise Stop('OBSERVATION_FAILURE',{'worker':'descendant escaped group'})
 return {'rss_bytes':sum(rows[pid][2] for pid in owned),'pids':sorted(owned),'worker_group_pids':sorted(pid for pid in owned if worker is not None and rows[pid][1]==worker)}

def cleanup(proc):
 if proc is None:return []
 actions=[]
 # Only the session/group created for this registered worker, never broad PID/name kills.
 for sig,seconds in [(signal.SIGTERM,1.0),(signal.SIGKILL,1.0)]:
  try:os.killpg(proc.pid,sig);actions.append(sig.name)
  except ProcessLookupError:actions.append('group_absent');break
  try:proc.wait(timeout=seconds)
  except subprocess.TimeoutExpired:continue
  # Check for orphans remaining in the group even when leader has exited.
  try:os.killpg(proc.pid,0)
  except ProcessLookupError:break
  if sig==signal.SIGKILL:raise Stop('CLEANUP_FAILURE',{'group':proc.pid,'actions':actions})
 if proc.poll() is None:raise Stop('CLEANUP_FAILURE',{'worker':'still live after bounded cleanup'})
 return actions

def final_gate(worker,exit_code,inputs_ok,resource_ok,elapsed,limit,closed_hashes_ok):
 return bool(worker and worker.get('status')=='QUALIFIED_TARGET_FROZEN' and worker.get('all_stages_complete') is True and worker.get('within_worker_deadline') is True and exit_code==0 and inputs_ok and resource_ok and elapsed<=limit and closed_hashes_ok)
