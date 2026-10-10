"""Generic finite observer and literal harness support; does not read project geometry."""
import os,time,json,threading,subprocess,signal,selectors
from pathlib import Path
import runtime_support as U
from math_core import Stop
class Observer:
 def __init__(self,root,limits,tree_root,start,log):
  self.root=root;self.limits=limits;self.tree_root=tree_root;self.start=start;self.log=log
  self.worker=None;self.failure=None;self.done=threading.Event();self.ready=threading.Event();self.thread=None
  self.peak=0;self.samples=0;self.last=None;self.max_gap=0;self.log_bytes=0;self.final_sample=None
 def sample(self,record=True):
  before=time.monotonic()
  if self.last is not None:
   gap=before-self.last;self.max_gap=max(self.max_gap,gap)
   if gap>self.limits['max_observation_gap_seconds']:raise Stop('OBSERVATION_FAILURE',{'observation_gap':gap})
  else:
   gap=before-self.start;self.max_gap=max(self.max_gap,gap)
   if gap>self.limits['max_observation_gap_seconds']:raise Stop('OBSERVATION_FAILURE',{'startup_observation_gap':gap})
  self.last=before
  proc=self.worker;live=proc is not None and proc.poll() is None
  data=bounded_ps()
  live=proc is not None and proc.poll() is None
  row=U.tree_sample(data.decode('ascii'),self.tree_root,proc.pid if proc else None,live)
  # The journal is the tree root, thus journal+supervisor+worker+observer child all count.
  row['elapsed']=time.monotonic()-self.start;row['sample']=self.samples;self.samples+=1;self.peak=max(self.peak,row['rss_bytes'])
  if row['elapsed']>self.limits['supervisor_seconds']:raise Stop('RESOURCE_STOP',{'supervisor_elapsed':row['elapsed']})
  if row['rss_bytes']>self.limits['early_rss_bytes']:raise Stop('RESOURCE_STOP',{'tree_RSS':row['rss_bytes'],'early_cap':self.limits['early_rss_bytes'],'hard_cap':self.limits['hard_rss_bytes']})
  total,count=U.inspect_tree(self.root,self.limits,True);row.update(evidence_bytes=total,evidence_files=count)
  if time.monotonic()-before>self.limits['max_observation_gap_seconds']:raise Stop('OBSERVATION_FAILURE',{'sample_duration':time.monotonic()-before})
  if not record:self.final_sample=row;return row
  raw=(json.dumps(row,separators=(',',':'))+'\n').encode()
  if self.log_bytes+len(raw)>self.limits['observer_log_bytes']:raise Stop('RESOURCE_STOP',{'observer_log_bytes':self.log_bytes+len(raw)})
  if total+len(raw)>self.limits['evidence_total_bytes']:raise Stop('RESOURCE_STOP',{'observer_log_reservation':len(raw)})
  with self.log.open('ab',buffering=0) as f:
   n=f.write(raw)
   if n!=len(raw):raise Stop('EVIDENCE_WRITE_FAILURE',{'observer':'short write'})
  self.log_bytes+=len(raw);self.final_sample=row;return row
 def loop(self):
  try:
   while not self.done.is_set():
    self.sample();self.ready.set();self.done.wait(self.limits['sample_interval_seconds'])
  except BaseException as e:
   self.failure={'kind':e.kind,'detail':e.detail} if isinstance(e,Stop) else {'kind':'OBSERVATION_FAILURE','detail':repr(e)}
   self.ready.set()
   if self.worker is not None:
    try:os.killpg(self.worker.pid,signal.SIGTERM)
    except ProcessLookupError:pass
 def start_thread(self):
  self.thread=threading.Thread(target=self.loop,name='bounded_tree_observer',daemon=True);self.thread.start()
  if not self.ready.wait(.6):raise Stop('OBSERVATION_FAILURE',{'observer':'no first sample'})
  self.check()
 def check(self):
  if self.failure:raise Stop(self.failure['kind'],self.failure['detail'])
  if time.monotonic()-self.start>self.limits['supervisor_seconds']:raise Stop('RESOURCE_STOP',{'clock':'supervisor deadline'})
 def stop(self):
  self.done.set()
  if self.thread:
   self.thread.join(.7)
   if self.thread.is_alive():raise Stop('OBSERVATION_FAILURE',{'observer':'failed bounded join'})
  self.check()

def bounded_ps():
 start=time.monotonic();p=subprocess.Popen(['/bin/ps','-axo','pid=,ppid=,pgid=,rss='],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
 sel=selectors.DefaultSelector();sel.register(p.stdout,selectors.EVENT_READ);chunks=[];size=0
 try:
  while sel.get_map():
   if time.monotonic()-start>.5:raise Stop('OBSERVATION_FAILURE',{'ps':'timeout'})
   for key,mask in sel.select(.01):
    data=os.read(key.fd,4096)
    if not data:sel.unregister(key.fileobj);continue
    if size+len(data)>4*1024*1024:raise Stop('OBSERVATION_FAILURE',{'ps':'output bound'})
    chunks.append(data);size+=len(data)
  if p.wait(timeout=.1)!=0:raise Stop('OBSERVATION_FAILURE',{'ps':'nonzero exit'})
  return b''.join(chunks)
 finally:
  sel.close();p.stdout.close()
  if p.poll() is None:p.kill();p.wait(timeout=.2)
