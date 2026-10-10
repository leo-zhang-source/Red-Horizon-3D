import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
for o in list(bpy.data.objects):
 keep=o.name.startswith(('hub.','lift_access_')) or o.get('module')=='lift' or o.name in ['V03_atrium','V03_stairs_eye','V03 light atrium','Key','Rim']
 if not keep:bpy.data.objects.remove(o,do_unlink=True)
bpy.context.scene.camera=bpy.data.objects['V03_atrium'];save(RUN/'models/vertical_hub_v03.blend');print('INDEPENDENT_HUB_SAVED',len(bpy.data.objects))
