import bpy,json
from pathlib import Path
r=Path(__file__).resolve().parent.parent
names=set(o.name for o in bpy.context.scene.objects);need=['hub.lower.floor','hub.main.floor.S','hub.upper.floor.S','hub.stair.lower.A.treads','hub.stair.lower.B.treads','hub.stair.main.A.treads','hub.stair.main.B.treads','lift.platform','lift.platform.pivot','lift_access_main.0.floor','lift_access_upper.0.floor','lift_access_lower.0.floor']
result={'passed':all(n in names for n in need) and bpy.data.objects['lift.platform'].parent.name=='lift.platform.pivot','objects':len(names),'required':need,'scope':'independent module reopen and hierarchy; full-scene route geometry verified separately'};(r/'data/hub_reopen.json').write_text(json.dumps(result,indent=2));print(result);assert result['passed']
