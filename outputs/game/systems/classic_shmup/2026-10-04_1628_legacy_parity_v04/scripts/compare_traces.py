from pathlib import Path
import json,math
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
RUN=Path(__file__).resolve().parent.parent
old=json.loads((RUN/'temp/trace_golden.json').read_text());new=json.loads((RUN/'temp/trace_ported.json').read_text());diff=[];values=0;maxerr=0

def walk(a,b,path):
 global values,maxerr
 if type(a)!=type(b):diff.append([path,a,b]);return
 if isinstance(a,dict):
  if a.keys()!=b.keys():diff.append([path,'keys',list(a),list(b)])
  for k in a.keys()&b.keys():walk(a[k],b[k],path+'/'+str(k))
 elif isinstance(a,list):
  if len(a)!=len(b):diff.append([path,'length',len(a),len(b)])
  for i,(x,y) in enumerate(zip(a,b)):walk(x,y,path+'/'+str(i))
 else:
  values+=1
  if isinstance(a,(float,int)) and not isinstance(a,bool):
   maxerr=max(maxerr,abs(a-b))
   if abs(a-b)>0.001:diff.append([path,a,b])
  elif a!=b:diff.append([path,a,b])
walk(old,new,'trace')
r={'samples':len(old),'scalar_values':values,'max_absolute_error':maxerr,'difference_count':len(diff),'first_differences':diff[:35]}
(RUN/'data/replay_comparison.json').write_text(json.dumps(r,ensure_ascii=False,indent=2));print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(bool(diff))
