from strict_json_schema import encode_json
"""Exact rational source-domain coverage and boundaries of actual seat and foundation."""
from actual_adapter import *
from exact_source_math import *
import collections,time
T=time.monotonic();sources=source_records(D['source_deck']);results=[];failures=[]
for name,contact in [('B14.laser.fitted_plinth',True),('B14.laser.foundation',False)]:
 d=F['current'][name];vs=[point(v) for v in d['vertices']];bottom=[];edge_counts=collections.Counter();area_total=Q(0)
 for idx,ids in enumerate(d['triangles']):
  t=[vs[j] for j in ids];p=[v[:2] for v in t]
  if signed(p)>=0:continue
  pl=plane(t)
  if pl is None:continue
  p=ccw(p);bottom.append((idx,ids,p,pl));area_total+=signed(p)
  for a,b in zip(ids,ids[1:]+ids[:1]):edge_counts[tuple(sorted((a,b)))]+=1
 missing=[];negative=[];gmin=None;triangle_rows=[];domain_cache={}
 for idx,ids,p,low in bottom:
  pb=bounds(p);remaining=[p];domains=[];pairs=0;minimum=None
  for source in sources:
   if not overlap(pb,source['box']):continue
   upper=source['plane'];qpoly=source['poly']
   if upper is None:
    # Full 3D triangle with zero XY area: upper fibre lies on one of its edges.
    for a,b in zip(source['t'],source['t'][1:]+source['t'][:1]):
     seg=interval(a[:2],b[:2],p)
     if seg is None:continue
     for u in seg:
      xy=tuple(a[k]+u*(b[k]-a[k]) for k in range(2));z=a[2]+u*(b[2]-a[2]);gap=value(low,xy)-z
      minimum=gap if minimum is None else min(minimum,gap)
      if contact and gap<Q('0.0079'):failures.append({'kind':'nominal gap lower bound on zero-projection source','triangle':idx,'source':source['id'],'gap_exact':str(gap)})
      if gap<0:negative.append({'lower_triangle':idx,'source':source['id'],'gap_exact':str(gap),'kind':'zero-projection source edge'})
    continue
   inter=clip(p,qpoly)
   if not inter:continue
   pairs+=1;diff=tuple(a-b for a,b in zip(low,upper));gaps=[value(diff,v) for v in inter];minimum=min(gaps) if minimum is None else min(minimum,min(gaps))
   if contact and min(gaps)<Q('0.0079'):failures.append({'kind':'nominal seat gap lower bound','triangle':idx,'source':source['id'],'actual_gap_exact':str(min(gaps))})
   if min(gaps)<0:negative.append({'lower_triangle':idx,'source':source['id'],'gap_exact':str(min(gaps)),'kind':'nonzero-projection full intersection'})
   # For seat contact, coverage by some real source with gap<=.0081 and all-source
   # nonpenetration imply the highest source has gap in[0,.0081], with nominal lower .0079 checked separately everywhere.
   domain=qpoly
   if contact:domain=linear_clip(domain,(diff[0],diff[1],diff[2]-Q('0.0081')),positive=False)
   if signed(domain)==0:continue
   domain=ccw(domain);domains.append(domain);remaining=[piece for residual in remaining for piece in difference(residual,domain)]
  if remaining:
   missing.append({'lower_triangle':idx,'uncovered_area_exact':str(sum(signed(q) for q in remaining)),'pieces':[[[str(x) for x in v] for v in q] for q in remaining]})
  if minimum is not None:gmin=minimum if gmin is None else min(gmin,minimum)
  domain_cache[idx]=domains;triangle_rows.append({'lower_triangle':idx,'source_pairs':pairs,'minimum_gap_exact':str(minimum),'uncovered_positive_area_pieces':len(remaining)})
 # Explicit every actual boundary edge, exact closed interval union0..1. No
 # representative point, area tolerance, line rounding or small-piece deletion.
 boundary_rows=[];boundary_fail=[]
 for (a,b),count in edge_counts.items():
  if count!=1:continue
  pa,pb=vs[a][:2],vs[b][:2];incident=[row for row in bottom if a in row[1] and b in row[1]];assert len(incident)==1;idx=incident[0][0];intervals=[]
  for domain in domain_cache[idx]:
   it=interval(pa,pb,domain)
   if it is not None:intervals.append(it)
  ok=covers_unit(intervals);r={'edge':[a,b],'incident_lower_triangle':idx,'covered_unit_interval':ok,'intervals_exact':[[str(x),str(y)] for x,y in sorted(intervals)]};boundary_rows.append(r)
  if not ok:boundary_fail.append(r)
 thickness=None;fixed_stack=None
 if contact:
  tops=[]
  for tids in d['triangles']:
   t=[vs[j] for j in tids];tp=[v[:2] for v in t]
   if signed(tp)>0:tops.append((ccw(tp),plane(t)))
  max_thickness=Q(0);min_thickness=None;upper_missing=[]
  for idx,ids,p,low in bottom:
   remaining=[p]
   for tp,up in tops:
    if not overlap(bounds(p),bounds(tp)):continue
    cut=clip(p,tp)
    if not cut:continue
    vals=[value(up,v)-value(low,v) for v in cut];max_thickness=max(max_thickness,max(vals));min_thickness=min(vals) if min_thickness is None else min(min_thickness,min(vals));remaining=[piece for rem in remaining for piece in difference(rem,tp)]
   if remaining:upper_missing.append(idx)
  thickness={'maximum_exact':str(max_thickness),'minimum_exact':str(min_thickness),'upper_coverage_missing':upper_missing,'reference_maximum':21.12379276045118,'representation_difference':float(max_thickness)-21.12379276045118}
  if upper_missing or min_thickness is None or min_thickness<=0 or max_thickness>Q('22.142') or abs(float(max_thickness)-21.12379276045118)>1e-4:failures.append('seat actual full vertical thickness')
  fd=F['current']['B14.laser.foundation'];fv=[point(v) for v in fd['vertices']];f_bottom=[];f_top=max(v[2] for v in fv);contact_polys=[]
  for ids in fd['triangles']:
   t=[fv[j] for j in ids];fp=[v[:2] for v in t]
   if signed(fp)<0:f_bottom.append((ccw(fp),plane(t)))
  for tp,up in tops:
   for fp,fpplane in f_bottom:
    if up!=fpplane or not overlap(bounds(tp),bounds(fp)):continue
    cut=clip(tp,fp)
    if signed(cut)>0:contact_polys.append(cut)
  combined=Q(0)
  for idx,ids,p,low in bottom:
   for cp in contact_polys:
    if not overlap(bounds(p),bounds(cp)):continue
    cut=clip(p,cp)
    if cut:combined=max(combined,max(f_top-value(low,v) for v in cut))
  fixed_stack={'actual_direct_contact_area_exact':str(sum(signed(p) for p in contact_polys)),'continuous_solid_stack_max_exact':str(max(max_thickness,combined)),'combined_reference':23.62379276045118,'comparison_B24_fixed_frozen':24.141567230224666,'air_counted_as_solid':False}
  if not contact_polys or abs(float(combined)-23.62379276045118)>1e-4:failures.append('actual continuous fixed stack')
 r={'object':name,'thickness':thickness,'fixed_stack':fixed_stack,'physical_contact_gap_bound_m':.02 if contact else None,'nominal_gap_representation_interval_m':[.0079,.0081] if contact else None,'footprint_projected_area_exact':str(area_total),'actual_lower_triangles':len(bottom),'actual_boundary_edges':len(boundary_rows),'minimum_all_source_gap_exact':str(gmin),'uncovered_positive_area':missing,'penetrations':negative,'boundary_failures':boundary_fail,'triangle_records':triangle_rows,'boundary_records':boundary_rows,'passed':not missing and not negative and not boundary_fail,'scope':'Seat exact contact coverage' if contact else 'Foundation full footprint actual source below; cantilever air is permitted, no whole-ring direct contact claim'};results.append(r)
 if not r['passed']:failures.append(name)
 print(name,'triangles',len(bottom),'boundary',len(boundary_rows),'missing',len(missing),'negative',len(negative),'boundary_fail',len(boundary_fail),flush=True)
 if failures:break
out={'method':'Fraction.from_float exact binary inputs; complete convex difference against every source domain, exact halfspace gap cuts, explicit exact union of boundary-edge parameter intervals; no positive-area/near-point deletion, no rounded line merging or representative highest source selection','source_triangle_count':len(sources),'zero_projected_source_count':sum(s['plane'] is None for s in sources),'results':results,'failures':failures,'seconds':time.monotonic()-T,'limits':['Actual save/reopen and protected geometry identity established separately','Foundation existence of lower source differs from direct-contact fraction; allowed upper moving-frame free span checked separately','This proof concerns fixed feet/source only, not full external motion or stress']};(RUN/'data/exact_source_coverage.json').write_text(encode_json(out,indent=2));print('seconds',out['seconds']);assert not failures,'Exact actual source/boundary coverage failed; no toleranced missing-area pass'
