import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from snapshot import object_record
bpy.ops.wm.open_mainfile(filepath=str(RUN/'models/propulsion_assembly_v05.blend'));bpy.context.view_layer.update();expected=json.loads((RUN/'data/module_expected.json').read_text());actual={o.name:object_record(o) for o in bpy.data.objects if o.name.startswith('next.')}
bad=[n for n,r in expected.items() if actual.get(n)!=r];r={'passed':actual==expected,'expected_objects':len(expected),'actual_objects':len(actual),'bad':bad,'scope':'Exact evaluated geometry / world transforms / parents / materials / properties after standalone reopen'};(RUN/'data/module_check.json').write_text(json.dumps(r,indent=2));print(json.dumps(r));assert r['passed']
