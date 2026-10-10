import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent));from model_utils import *
I=json.loads((RUN/'data/inputs.json').read_text());bpy.ops.wm.open_mainfile(filepath=str(ROOT/I['candidate']['path']));a=snapshot();bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/core_contact_a1.blend'));b=snapshot()
def diff(x,y,p=''):
 out=[]
 if type(x)!=type(y):return [(p,'types',str(type(x)),str(type(y)))]
 if isinstance(x,dict):
  for k in x.keys()|y.keys():
   if k not in x or k not in y:out.append((p+'/'+k,'missing',k in x,k in y))
   else:out+=diff(x[k],y[k],p+'/'+k)
 elif isinstance(x,(list,tuple)):
  if len(x)!=len(y):out.append((p,'lengths',len(x),len(y)))
  for j,(xx,yy) in enumerate(zip(x,y)):out+=diff(xx,yy,p+'/'+str(j))
 elif x!=y:out.append((p,x,y))
 return out
result={'materials':diff(a['materials'],b['materials']),'worlds':diff(a['worlds'],b['worlds'])};(RUN/'data/material_difference_a1.json').write_text(json.dumps(result,indent=2));print(json.dumps(result))
