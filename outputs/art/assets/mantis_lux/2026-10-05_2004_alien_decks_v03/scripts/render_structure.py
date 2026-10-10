import sys,time,json,resource
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent));from common import *
from shell_geometry import cut_surface
folder=RUN/'renders/preview/structure';folder.mkdir(parents=True,exist_ok=True);times={}
for view in ['assembly','core_stair','utilities']:
 bpy.ops.wm.open_mainfile(filepath=str(RUN/'workfiles/mantis_v03_candidate.blend'))
 sc=bpy.context.scene
 if view=='assembly':
  for name in ['hull_upper','hull_armor','weapons','laser','interior_roofs','map_roofs','structure_roof']:coll(name).hide_render=True
  # Retain the continuous plates, exposing lower decks progressively on the near side.
  ob=bpy.data.objects['structure.deck.upper'];cut_surface(ob,(-600,-400,-10),(100,-220,2));cut_surface(ob,(-600,-230,-10),(-350,100,2))
  ob=bpy.data.objects['structure.deck.main'];cut_surface(ob,(-600,-400,-24),(-350,100,-16))
  for o in bpy.data.objects:
   if o.get('module')=='pressure_walls' and any(s in o.name for s in ['pressure.south','pressure.west','pressure.chamfer','structure.rib.post']):o.hide_render=True
   if o.name.startswith('hub.') and ('.wall.S' in o.name or '.wall.W' in o.name):o.hide_render=True
  cam=camera('ASSEMBLY_REVIEW',(-950,-1000,580),(-225,-165,-15),990)
 elif view=='core_stair':
  # This camera is actually inside the intact core chamber, no hidden geometry.
  cam=camera('CORE_STAIR_REVIEW',(-44,-18,1),(-77,-41,-7),None,24)
  d=bpy.data.lights.new('Core stair fill','AREA');d.energy=9000;d.size=20;o=bpy.data.objects.new('Core stair fill',d);coll('presentation').objects.link(o);o.location=(-68,-36,8)
 else:
  for c in bpy.data.collections:
   if c.name not in ['systems','structure_base','presentation']:c.hide_render=True
  bpy.data.objects['structure.pressure_belly'].hide_render=True
  cam=camera('UTILITIES_REVIEW',(-1050,-1150,470),(-230,-300,-42),980)
 sc.cycles.samples=12;start=time.monotonic();render(cam,folder/(view+'.png'));times[view]={'seconds':time.monotonic()-start,'peak_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss};(folder/'times.json').write_text(json.dumps(times,indent=2));print('STRUCTURE_VIEW_READY',view,flush=True)
