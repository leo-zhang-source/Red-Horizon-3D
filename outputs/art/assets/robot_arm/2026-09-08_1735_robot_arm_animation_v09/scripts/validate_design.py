import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from robot_common import *
from animation_design import *
results=[]
# Validate prospective motion on actual original rigid meshes, before keyframe authoring.
for name,count in NAMES.items():
 if 'Full' in name:continue
 for f in range(1,count+1):
  a=apply_design(name,f);r=checked(a[:4]);r['clip']=name;r['frame']=f
  # checked only sets Y joint angles; yaw, roll and jaws stay at design values.
  results.append(r)
fails=[r for r in results if not r['pass']]
(B/'data/design_collision_check.json').write_text(json.dumps(results,indent=2));print('DESIGN_FAILURES',len(fails),[(r['clip'],r['frame'],r['aircraft_intersections'],r['new_self_intersections']) for r in fails][:40],flush=True)
assert not fails
