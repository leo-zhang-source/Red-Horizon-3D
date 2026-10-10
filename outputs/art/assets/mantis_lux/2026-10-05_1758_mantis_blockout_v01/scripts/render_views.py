import sys,time,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import *
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
views=args or ['hero','top','rear','cutaway','entry','hangar','walk','core','intel']
lookup={'hero':'01_EXTERIOR','top':'02_TOP','rear':'03_REAR','cutaway':'04_MISSION','entry':'05_ENTRY','hangar':'06_HANGAR','walk':'07_WALK','core':'08_CORE','intel':'09_INTEL'}
upper=['hull_upper','hull_armor','weapons','interior_roofs','walk_roofs']
stats={}
output=RUN/'renders/preview/p2';output.mkdir(exist_ok=True)
for v in views:
 for c in bpy.data.collections:c.hide_render=False
 for c in ['construction']:
  if c in bpy.data.collections:bpy.data.collections[c].hide_render=True
 if v in ['cutaway','walk']:
  for c in upper:bpy.data.collections[c].hide_render=True
 if v=='walk':
  for c in ['mechanisms','hull_lower']:bpy.data.collections[c].hide_render=True
  for o in bpy.data.collections['flight'].objects:o.hide_render=o.name not in ['flight.landing_floor','landing.pad_ring']
  # Keep the interior reactor rings in this view.
  bpy.data.collections['mechanisms'].hide_render=False
  for o in bpy.data.collections['mechanisms'].objects:o.hide_render=not o.name.startswith('core.')
 for o in bpy.data.objects:
  if o.get('module')=='presentation' and o.type not in ['CAMERA','LIGHT']:o.hide_render=v in ['hero','top','rear','entry','hangar','core']
 if v in ['hangar','core','intel']:
  # Interior still uses physical roofs; add broad practical fill without pretending engine lighting is implemented.
  for name,loc,power,size in [('interior_fill',(270,-150,60),180000,110),('core_fill',(0,-45,60),55000,50),('intel_fill',(140,-10,-6.5),1500,10)]:
   if name not in bpy.data.objects:
    d=bpy.data.lights.new(name,'AREA');d.energy=power;d.shape='DISK';d.size=size;o=bpy.data.objects.new(name,d);bpy.context.scene.collection.objects.link(o);o.location=loc
 else:
  for name in ['interior_fill','core_fill','intel_fill']:
   if name in bpy.data.objects:bpy.data.objects[name].hide_render=True
 for name in ['interior_fill','core_fill','intel_fill']:
  if name in bpy.data.objects:bpy.data.objects[name].hide_render=v not in ['hangar','core','intel']
 start=time.monotonic();render(bpy.data.objects['CAM_'+lookup[v]],output/(lookup[v].lower()+'.png'));stats[v]={'seconds':time.monotonic()-start,'resolution':[1500,1100],'samples':24}
 for o in bpy.data.collections['mechanisms'].objects:o.hide_render=False
 for o in bpy.data.collections['flight'].objects:o.hide_render=False
(RUN/('data/render_stats_'+'_'.join(views)+'.json')).write_text(json.dumps(stats,indent=2))
