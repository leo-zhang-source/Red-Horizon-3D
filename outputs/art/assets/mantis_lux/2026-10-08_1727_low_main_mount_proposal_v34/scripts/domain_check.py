from pathlib import Path
import json,sys,math
sys.dont_write_bytecode=True
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0201_main_seat_repair_v24/scripts'));import deck_math as M
P=json.loads((RUN/'data/proposed_parameters.json').read_text());planes=P['fixed_seat']['upper_planes'];out=[];ev=lambda p,v:p[0]*v[0]+p[1]*v[1]+p[2]
for s in P['fixed_seat']['load_domain']['cells']:
 floor=s['source_plane'].copy();floor[2]+=.5;values=list(planes.values())+[floor];cells=[s['polygon']]
 for i,a in enumerate(values):
  for b in values[i+1:]:
   line=[u-v for u,v in zip(a,b)];n=[]
   for c in cells:
    vals=[ev(line,v) for v in c]
    if min(vals)<-1e-7 and max(vals)>1e-7:n.extend(q for sign in [1,-1] if(q:=M.cut(c,line,sign)))
    else:n.append(c)
   cells=n
 for c in cells:
  center=[sum(v[k] for v in c)/len(c) for k in [0,1]];key=min(planes,key=lambda k:ev(planes[k],center));upper=planes[key]
  if ev(floor,center)>ev(upper,center):key='source_following_edge';upper=floor
  lower=s['source_plane'].copy();lower[2]+=.008
  out.append({'polygon':c,'source_triangle':s['source_triangle'],'bottom_plane':lower,'top_plane':upper,'top_label':key,'area':M.area(c),'thickness_extrema':[min(ev(upper,v)-ev(lower,v) for v in c),max(ev(upper,v)-ev(lower,v) for v in c)]})
poly=lambda r:[[r*math.cos(i*math.tau/64),-789+r*math.sin(i*math.tau/64)] for i in range(64)]
contacts=[];noncontacts=[];foundation=poly(36);hole=poly(14)
for c in out:
 patch=M.clip(c['polygon'],foundation)
 if not patch:continue
 inner=M.clip(patch,hole);area=M.area(patch)-(M.area(inner) if inner else 0)
 if area<1e-7:continue
 gap=[80.5-ev(c['top_plane'],p) for p in patch]
 row={'area':area,'gap_range':[min(gap),max(gap)],'polygon':patch,'subtract_hole':hole,'source_triangle':c['source_triangle']}
 (contacts if max(abs(v) for v in gap)<1e-6 else noncontacts).append(row)
ringdomain=M.analyze('entire foundation circle within original source',foundation)
area=sum(c['area'] for c in out);contact=sum(c['area'] for c in contacts);total=P['interfaces']['foundation_whole_annulus_area'];maxthick=max(c['thickness_extrema'][1] for c in out)
summary={'area':area,'missing_source_area':P['fixed_seat']['load_domain']['missing_area_m2'],'cells':len(out),'thickness_range':[min(c['thickness_extrema'][0] for c in out),maxthick],'ceiling':22.142,'thickness_pass':maxthick<=22.142,'full_source_under_foundation':{'area':ringdomain['area_m2'],'missing':ringdomain['missing_area_m2'],'height_range':ringdomain['source_z_range'],'minimum_base_to_source_gap':80.5-ringdomain['source_z_range'][1]},'seat_foundation_contact_area':contact,'whole_foundation_annulus':total,'contact_fraction':contact/total,'unsupported_annular_fraction':1-contact/total,'noncontact_gap_range':[min(c['gap_range'][0] for c in noncontacts),max(c['gap_range'][1] for c in noncontacts)],'support_is_partial':'single connected complete annular solid transfers rear sector to actual front plateau; no hidden narrow posts; engineering stress not claimed','limits':['analytical double-precision domain before actual mesh/float32','annular mechanical credibility and visual openness need A/P/C assessment; no whole-area contact claim']}
(RUN/'data/seat_exact_domains.json').write_text(json.dumps({'summary':summary,'cells':out,'contact_cells':contacts,'noncontact_cells':noncontacts,'full_foundation_domain':ringdomain},indent=2));print(json.dumps(summary,indent=2));assert abs(area-P['fixed_seat']['load_domain']['area_m2'])<.002 and maxthick<=22.142 and contact/total>=.55 and ringdomain['missing_area_m2']<1e-6
