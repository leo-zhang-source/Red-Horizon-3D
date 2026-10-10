import sys,time,json,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
args=sys.argv[sys.argv.index('--')+1:];folder=RUN/'renders/preview'/args[0];folder.mkdir(parents=True,exist_ok=True);times={};sc=bpy.context.scene
# A section is created only for inspection, never saved back into the model.
exterior=['hull_upper','hull_lower','hull_armor','weapons','laser','interior_roofs']
for view in args[1:]:
 for c in bpy.data.collections:c.hide_render=False
 for o in bpy.data.objects:o.hide_render=False
 if view not in ['exterior','stairs_eye','engineering']:
  for name in exterior+['map_roofs','structure_roof','pressure_walls','deck_structure_main','deck_structure_upper']:
   if name in bpy.data.collections:bpy.data.collections[name].hide_render=True
 if view in ['architecture','section','atrium','core_access']:
  # Open near-side atrium walls so the three levels and stair interfaces are legible.
  for o in bpy.data.objects:
   if o.name.startswith('hub.') and ('.wall.S' in o.name or '.wall.W' in o.name):o.hide_render=True
 if view in ['atrium','core_access']:
  for name in ['flight','mechanisms','airlock','systems','structure_base','deck_structure_lower']:
   if name in bpy.data.collections:bpy.data.collections[name].hide_render=True
 if view in ['lower','main','upper']:
  z={'lower':-34,'main':-18,'upper':-2}[view]
  for name in ['flight','mechanisms','airlock','structure_base','deck_structure_lower','systems','core','core_access','stairs']:
   if name in bpy.data.collections:bpy.data.collections[name].hide_render=True
  for o in bpy.data.objects:
   mod=o.get('module','')
   if 'deck_z' in o and o['deck_z']!=z:o.hide_render=True
   if mod.startswith('hub_') and mod!='hub_'+view:o.hide_render=True
   if mod=='map_links' and o.type=='MESH':
    # Retain only corridors whose center lies around the requested floor.
    if not z-2<=o.location.z<=z+7:o.hide_render=True
   if o.type=='FONT' and abs(o.location.z-z)>.3:o.hide_render=True
   if mod=='reference':o.hide_render=True
 if view=='section':
  for name in ['flight','mechanisms','airlock']:
   if name in bpy.data.collections:bpy.data.collections[name].hide_render=True
 # Interior cameras keep all geometry intact, confirming actual slab holes and headroom.
 sc.cycles.samples=12 if view in ['stairs_eye','engineering'] else 16
 t=time.monotonic();render(bpy.data.objects['V03_'+view],folder/(view+'.png'));times[view]={'seconds':time.monotonic()-t,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'samples':sc.cycles.samples}
 (folder/'times.json').write_text(json.dumps(times,indent=2));print('REVIEW_IMAGE_READY',view,flush=True)
