"""P-approved preparation: local source coverage only, no loadable model or Blender."""
import sys,json,time
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).parent))
from envelope_partition_exact import *
RUN=Path(__file__).resolve().parent.parent;T=time.monotonic();p=json.loads((RUN/'data/parameters.json').read_text());raw=json.loads((RUN/'data/reference_target.json').read_text())['raw_vertices'];source=json.loads((RUN/'data/source_shell_geometry.json').read_text());profiles=profile_rows(raw,p['profile_u'])
try:
 cells,metrics=partition(source,profiles,T+80);heights={};anchor_min=None
 for cell in cells:
  for v in cell['polygon']:
   key=(v[0],v[1]);heights.setdefault(key,[]).append(plane(cell['owner']['vertices'],v))
 jumps=[{'xy':[float(x) for x in k],'span':float(max(z)-min(z)),'min':float(min(z)),'max':float(max(z))} for k,z in heights.items() if max(z)-min(z)>1e-5];jumps.sort(key=lambda x:x['span'],reverse=True)
 report={'status':'local_source_partition_prepared_not_model_pass','metrics':metrics,'shared_corner_height_spreads':jumps[:20],'max_corner_spread':max([x['span'] for x in jumps]+[0]),'seconds':time.monotonic()-T,'model_created':False,'complete_shared_edge_noding':'not yet executed'}
except Exception as e:report={'status':'local_source_partition_diagnostic_failed','error':repr(e),'seconds':time.monotonic()-T,'model_created':False}
out=RUN/'data/envelope_preparation_exact.json';assert not out.exists();out.write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n');print(json.dumps(report,ensure_ascii=False))
