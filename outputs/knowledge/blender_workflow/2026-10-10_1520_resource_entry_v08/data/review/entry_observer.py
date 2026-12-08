"""P51 one independent observer process; its intervals use its own clock only."""
from pathlib import Path
import json, os, subprocess, sys, time
c=json.loads(Path(sys.argv[1]).read_text());root=Path(c['markers']);base=Path(c['base']);stop=Path(c['stop']);prior=set(c['prior']);known=set();samples=[];error=None;previous=None;began=time.monotonic()
try:
 while not stop.exists():
  tick=time.monotonic()
  for marker in root.rglob('*.ready.json'):
   try:
    mk=json.loads(marker.read_text())
    if mk['leader'] not in prior:known.add(mk['leader'])
   except (OSError,ValueError,KeyError):pass
  qstart=time.monotonic();r=subprocess.run(['/bin/ps','-axo','pid=,ppid=,pgid=,stat=,rss='],capture_output=True,text=True,check=True,timeout=.20);rows=[]
  for line in r.stdout.splitlines():
   pid,ppid,pgid,stat,rss=line.split();rows.append({'pid':int(pid),'ppid':int(ppid),'pgid':int(pgid),'stat':stat,'rss_kib':int(rss)})
  qt=time.monotonic()-qstart;work=[x for x in rows if x['pgid'] in known];gap=None if previous is None else tick-previous
  sample={'time':tick,'query_s':qt,'gap_s':gap,'work':work,'rss_kib':sum(x['rss_kib'] for x in work),'ledger':json.loads((base/'ledger.json').read_text())};samples.append(sample)
  if qt>.20:raise AssertionError('whole independent query exceeded.20')
  if gap is not None and gap>.10:raise AssertionError('observer gap exceeded.10')
  if len(work)>6 or sample['rss_kib']>512*1024:raise AssertionError('workload count/RSS exceeded')
  previous=tick;time.sleep(max(0,.04-(time.monotonic()-tick)))
except BaseException as e:error=repr(e)
out={'pid':os.getpid(),'samples':samples,'error':error,'elapsed_s':time.monotonic()-began,'clock':'observer process monotonic; never subtracted from coordinator or workload clocks'};Path(c['result']).write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({'pid':os.getpid(),'error':error,'samples':len(samples)}));raise SystemExit(1 if error else 0)
