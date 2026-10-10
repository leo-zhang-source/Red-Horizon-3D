from strict_json_schema import encode_json
"""Every exact original source triangle retained; conservative interval affine exclusion."""
from actual_adapter import *
from exact_source_math import source_records,Q
import numpy as np,time
T=time.monotonic();G=proposed(F);records=[];eps=np.finfo(float).eps
for s in source_records(D['source_deck']):
 exact=s['plane'] if s['plane'] is not None else (Q(0),Q(0),max(p[2] for p in s['t']))
 abc=[float(x) for x in exact];assert all(math.isfinite(x) for x in abc)
 coefficient_error=sum(abs(exact[k]-Q.from_float(abc[k]))*(10000 if k<2 else 1) for k in range(3))
 arithmetic=64*eps*(1+10000*(abs(abc[0])+abs(abc[1]))+abs(abc[2]));rounding=math.nextafter(float(coefficient_error)+arithmetic,math.inf)
 records.append((s['id'],abc,rounding,np.array([float(s['box'][0]),float(s['box'][1])]),np.array([float(s['box'][2]),float(s['box'][3])]),s['plane'] is None))
rows=[];unknown=[];resolved_by_frame=[];fixed=['B14.laser.fitted_plinth','B14.laser.foundation','B14.laser.bearing','B14.laser.bearing_inlay']
for n,t in G.items():
 if n in fixed[:2]:continue # complete actual lower/source/boundary proof is separately mandatory
 opt=n in pitch_ids;v=np.asarray(t).reshape(-1,3);rp=float(np.linalg.norm(v-np.array(P['roots']['pitch']),axis=1).max()) if opt else 0;ry=rp+37 if opt else float(np.linalg.norm(v[:,:2]-[0,-789],axis=1).max());static=n in fixed
 for ya in ([0] if static else range(-25,25,5)):
  yb=ya if static else ya+5
  for pa in ([i*2.5 for i in range(8)] if opt else [0]):
   pb=pa+2.5 if opt else 0;err=(0 if static else ry*math.radians(5)**2/8+rp*math.radians(pb-pa)**2/8)+.0001
   corners=np.stack([np.asarray(transform(t,y,p,opt)) for y,p in [(ya,pa),(yb,pa),(ya,pb),(yb,pb)]],axis=1).reshape(len(t),12,3);assert np.abs(corners).max()+err<10000
   lo=corners[:,:,:2].min(axis=1)-err;hi=corners[:,:,:2].max(axis=1)+err;count=0;bad=0;mingap=None
   for source,abc,rounding,sl,sh,vertical in records:
    ids=np.where(np.all(lo<=sh,axis=1)&np.all(sl<=hi,axis=1))[0]
    if not len(ids):continue
    a,b,c=abc;q=corners[ids];lower=(q[:,:,2]-a*q[:,:,0]-b*q[:,:,1]-c).min(axis=1)-err*(1+abs(a)+abs(b))-rounding;count+=len(ids);mm=float(lower.min());mingap=mm if mingap is None else min(mingap,mm);ix=ids[lower<=0];bad+=len(ix)
    if len(ix):
     row={'part':n,'yaw':[ya,yb],'pitch':[pa,pb],'source':source,'zero_projection_source':vertical,'triangle_indices':[int(i) for i in ix],'conservative_lower_bound':mm}
     (resolved_by_frame if n=='B21.laser.support.yaw_bridge' else unknown).append(row)
   rows.append({'part':n,'yaw':[ya,yb],'pitch':[pa,pb],'pairs':count,'nonpositive_conservative_pairs':bad,'minimum_bound':mingap,'interval_error_m':err})
 print(n,'rows',len(rows),'unknown',len(unknown),flush=True)
frame=json.loads((RUN/'data/frame_source_exact_schema2.json').read_text());feet=json.loads((RUN/'data/exact_source_coverage_schema2.json').read_text());assert frame['passed'] and not feet['failures']
out={'source_triangles_retained':len(records),'zero_projection_source_triangles':sum(r[-1] for r in records),'source_coefficient_and_arithmetic_max_error_bound':max(r[2] for r in records),'interval_records':rows,'unresolved':unknown,'frame_conservative_flags_discharged_by_exact_full_domain':resolved_by_frame,'method':'Exact Fraction plane derived from every actual original source triangle; float affine evaluation subtracts explicit coefficient conversion+arithmetic bound. No source triangle/positive-area region dropped. Complete corner-hull interval enlarged by Rtheta²/8+.0001, L1 coefficient norm supplies conservative plane deviation. Zero XY area sources bounded by actual triangle maxZ; nonpositive bounds remain unresolved unless exact frame-domain proof applies.','scope_distinctions':['Fixed seat contact/full lower-foot source coverage and boundary intervals: exact_source_coverage_schema2.json','Foundation footprint source existence and real contact/cantilever accounting: separate exact coverage and actual contact areas','Upper moving frame A-approved free span outside source is allowed; frame_source_exact certifies all existing source within conservative whole-motion rectangle'],'seconds':time.monotonic()-T};(RUN/'data/source_motion_conservative_schema2.json').write_text(encode_json(out,indent=2));print('records',len(rows),'unknown',len(unknown),'frame_flags',len(resolved_by_frame),'seconds',out['seconds']);assert len(rows)==1092 and not unknown,'Full actual-source interval exclusion unresolved'
