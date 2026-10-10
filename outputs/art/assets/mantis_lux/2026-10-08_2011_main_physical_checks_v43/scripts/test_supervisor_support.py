"""Pure synthetic process-table and fake-process cleanup tests; no real worker."""
from pathlib import Path
import json,sys,subprocess,signal
sys.dont_write_bytecode=True
from supervisor_support import parse_ps,stop_owned_group
RUN=Path(__file__).resolve().parents[1];tests=[]
def ck(n,v):assert v,n;tests.append(n)
ck('valid table including blanks',parse_ps(' 10 10 42\n\n20 10 21\n')==[(10,10,42),(20,10,21)])
for i,text in enumerate(['10','10 10','10 10 42 0','a 10 42','10 10 -2','0 0 5']):
 try:parse_ps(text)
 except ValueError:tests.append('reject malformed row '+str(i))
 else:raise AssertionError(text)
class Fake:
 pid=123456
 def __init__(self,hard):self.hard=hard;self.done=False;self.waits=0
 def poll(self):return 0 if self.done else None
 def wait(self,timeout=None):
  self.waits+=1
  if self.hard and self.waits==1:raise subprocess.TimeoutExpired('fake',3)
  self.done=True;return 0
for hard in [False,True]:
 calls=[];p=Fake(hard);actions=stop_owned_group(p,killpg=lambda pid,sig:calls.append((pid,sig)))
 ck('own group cleanup '+str(hard),actions==(['TERM','KILL'] if hard else ['TERM']) and calls==([(123456,signal.SIGTERM),(123456,signal.SIGKILL)] if hard else [(123456,signal.SIGTERM)]))
ck('no process cleanup',stop_owned_group(None)==[])
(RUN/'data/supervisor_fixture_controls.json').write_text(json.dumps({'tests':tests,'real_processes_launched':0},indent=2));print('SUPERVISOR_STATIC_FIXTURES',len(tests),'PASS')
