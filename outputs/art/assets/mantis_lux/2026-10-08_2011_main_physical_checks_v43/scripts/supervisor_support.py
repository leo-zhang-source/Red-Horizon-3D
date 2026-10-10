"""Bounded process supervision helpers; pure parser/hash and explicit own-group cleanup."""
import hashlib,os,signal,subprocess

def parse_ps(text):
 rows=[]
 for line in text.splitlines():
  if not line.strip():continue
  fields=line.split()
  if len(fields)!=3:raise ValueError('ps row must have exactly3fields: '+repr(line))
  pid,pgid,rss=map(int,fields)
  if pid<=0 or pgid<0 or rss<0:raise ValueError('invalid ps pid/pgid/RSS')
  rows.append((pid,pgid,rss))
 return rows

def stop_owned_group(proc,killpg=os.killpg):
 if proc is None or proc.poll() is not None:return []
 actions=[]
 try:killpg(proc.pid,signal.SIGTERM);actions.append('TERM')
 except ProcessLookupError:actions.append('already_exited_before_TERM')
 try:proc.wait(timeout=3)
 except subprocess.TimeoutExpired:
  try:killpg(proc.pid,signal.SIGKILL);actions.append('KILL')
  except ProcessLookupError:actions.append('already_exited_before_KILL')
  proc.wait()
 return actions

def hash_inputs(root,entries):
 rows=[]
 for q in entries:
  p=root/q['path'];h=hashlib.sha256();error=None;actual=None
  try:
   with p.open('rb') as f:
    for c in iter(lambda:f.read(1024*1024),b''):h.update(c)
   actual=h.hexdigest()
  except OSError as e:error=repr(e)
  rows.append({'path':q['path'],'expected_sha256':q['sha256'],'actual_sha256':actual,'same':actual==q['sha256'],'error':error})
 return {'entries':rows,'count':len(rows),'mismatches':[q['path'] for q in rows if not q['same']]}
