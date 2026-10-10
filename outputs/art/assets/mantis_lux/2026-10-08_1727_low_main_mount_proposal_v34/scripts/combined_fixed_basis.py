import sys,json,math
sys.dont_write_bytecode=True
import numpy as np
from proposal_geometry import *
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
F=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text());bottom=[]
for t in mesh_tri(F['current']['B14.laser.fitted_plinth']):
 a,b,c=np.array(t);n=np.cross(b-a,c-a)
 if n[2]>=-1e-8:continue
 poly=[v[:2] for v in t]
 if M.signed(poly)<0:poly.reverse()
 bottom.append((poly,M.plane(t),[min(v[0] for v in poly),min(v[1] for v in poly),max(v[0] for v in poly),max(v[1] for v in poly)]))
f=F['current']['B14.laser.foundation'];topz=max(v[2] for v in f['vertices']);combined=0;count=0
for t in mesh_tri(f):
 if not all(abs(p[2]-topz)<1e-6 for p in t):continue
 poly=[v[:2] for v in t]
 if M.signed(poly)<0:poly.reverse()
 box=[min(v[0] for v in poly),min(v[1] for v in poly),max(v[0] for v in poly),max(v[1] for v in poly)]
 for p,pl,b in bottom:
  if box[2]<b[0] or b[2]<box[0] or box[3]<b[1] or b[3]<box[1]:continue
  clip=M.clip(poly,p)
  if clip:count+=1;combined=max(combined,max(topz-evalp(pl,q) for q in clip))
new=json.loads((RUN/'data/interface_preflight.json').read_text());old=json.loads((RUN/'data/baseline_facet_check.json').read_text());out={'comparison_bound_applies_to':'fitted_plinth only, matching actual22.141567 B24 baseline and P15 explicit same-basis comparison','B24_fitted_plinth_max':old['full_piecewise_linear_vertical_thickness_range'][1],'B34_fitted_plinth_max':S['summary']['thickness_range'][1],'B24_connected_plinth_plus_foundation_max':combined,'B34_connected_plinth_plus_foundation_max':new['new_connected_seat_plus_foundation_vertical_max'],'B24_actual_overlay_pairs':count,'interpretation':'No fixed-solid contribution hidden: the existing separate foundation adds to connected stack. Both combined values exceed22.142, and B34 combined remains lower than B24. Do not compare a combined future stack to a plinth-only historical number silently; design/height comparison here uses identical object/domain basis.'}
(RUN/'data/combined_fixed_basis.json').write_text(json.dumps(out,indent=2));print(json.dumps(out,indent=2))
