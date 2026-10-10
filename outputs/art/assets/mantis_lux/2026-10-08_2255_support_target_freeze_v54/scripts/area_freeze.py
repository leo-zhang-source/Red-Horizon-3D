"""Exact XY area and fixed-order alternating-binomial enclosure, supplied mathematical domains only."""
from fractions import Fraction as Q
import math_core as M

def sqrt_polynomials():
 # On t in[0,1], u=9t²(1-t)² in[0,9/16]. The magnitude ratio of consecutive
 # binomial terms is ((n-.5)/(n+1))*u<1. Even partial48 <=sqrt(1+u)<=odd49.
 g=[Q(0),Q(0),Q(9),Q(-18),Q(9)];power=[Q(1)];s=[Q(1)];coefficient=Q(1);lower=None
 for n in range(1,50):
  power=M.pmul(power,g);coefficient=M.q(coefficient*Q(3-2*n,2*n));s=M.padd(s,M.pscale(power,coefficient))
  if n==48:lower=s[:]
 return lower,s

def primitive(p,extra=0):return [Q(0)]*(extra+1)+[M.q(v/Q(k+extra+1)) for k,v in enumerate(p)]
def exact_width(poly,y):
 lines=[]
 for a,b in zip(poly,poly[1:]+poly[:1]):
  if min(a[1],b[1])<y<max(a[1],b[1]):
   slope=M.q((b[0]-a[0])/(b[1]-a[1]));intercept=M.q(a[0]-slope*a[1]);lines.append((slope,intercept))
 lines=list(set(lines))
 if not lines:return Q(0),Q(0)
 if len(lines)!=2:raise M.Stop('UNPROVED',{'area':'convex slice does not have two crossing edges','y':y,'lines':lines})
 left,right=sorted(lines,key=lambda f:f[0]*y+f[1]);return M.q(right[0]-left[0]),M.q(right[1]-left[1])

def freeze(D,denominator,emit,abs_width=Q(1,10**6),relative_width=Q(1,10**9)):
 areaD=sum(M.area(p) for p in D)
 if areaD<=0 or denominator<=0:raise M.Stop('UNPROVED',{'area':'nonpositive declared target/domain'})
 events=sorted({v[1] for p in D for v in p}|{Q(-781),Q(-773)})
 if len(events)>M.B.limits['area_bands']+1:raise M.Stop('RESOURCE_STOP',{'area_bands':len(events)-1})
 lo_poly,hi_poly=sqrt_polynomials();prims=[primitive(lo_poly),primitive(lo_poly,1),primitive(hi_poly),primitive(hi_poly,1)];cache={}
 def values(t):
  if t not in cache:
   if len(cache)>=M.B.limits['integral_cache_points']:raise M.Stop('RESOURCE_STOP',{'integral_cache_points':len(cache)})
   cache[t]=[M.peval(p,t) for p in prims]
  return cache[t]
 lower=Q(0);upper=Q(0);xycheck=Q(0)
 for y0,y1 in zip(events,events[1:]):
  M.B.tick('area_slabs');mid=(y0+y1)/2;wa=Q(0);wb=Q(0)
  for p in D:
   a,b=exact_width(p,mid);wa=M.q(wa+a);wb=M.q(wb+b)
  if wa*y0+wb<0 or wa*y1+wb<0:raise M.Stop('UNPROVED',{'area':'negative cross-sectional width'})
  xy=M.q(wa*(y1*y1-y0*y0)/2+wb*(y1-y0));xycheck=M.q(xycheck+xy)
  if y1<=-781 or y0>=-773:sl=su=xy;proof='b_prime_zero'
  else:
   if not -781<=y0<y1<=-773:raise M.Stop('EXECUTION_FAULT',{'area':'unsplit b band'})
   t0=(y0+781)/8;t1=(y1+781)/8;v0=values(t0);v1=values(t1);wc=wb-781*wa;wt=8*wa
   sl=M.q(8*(wc*(v1[0]-v0[0])+wt*(v1[1]-v0[1])))
   su=M.q(8*(wc*(v1[2]-v0[2])+wt*(v1[3]-v0[3])))
   proof='global_alternating_binomial_orders_48_49; nonnegative exact width'
  if sl>su or sl<0:raise M.Stop('UNPROVED',{'area':'invalid integral enclosure'})
  lower=M.q(lower+sl);upper=M.q(upper+su)
  emit({'type':'area_slab','y':[y0,y1],'width_affine':[wa,wb],'XY_area':xy,'Aplan_lower':sl,'Aplan_upper':su,'proof':proof})
 if xycheck!=areaD:raise M.Stop('UNPROVED',{'area':'slice area differs from exact domain area','slice':xycheck,'domain':areaD})
 width=M.q(upper-lower);centre=M.q((upper+lower)/2)
 if width>abs_width or width>centre*relative_width:raise M.Stop('UNPROVED',{'area':'registered fixed order did not certify requested width','width':width,'absolute_cap':abs_width,'relative_cap':relative_width,'centre':centre})
 if areaD/denominator<Q('0.55'):raise M.Stop('COUNTEREXAMPLE',{'area':'declared D footprint fraction below55%','fraction':areaD/denominator})
 result={'area_D_exact':areaD,'area_D_interval':[areaD,areaD],'full_annulus_XY_denominator_exact':denominator,'denominator_interval':[denominator,denominator],'D_fraction_exact':areaD/denominator,'Aplan_lower':lower,'Aplan_upper':upper,'Aplan_centre':centre,'Aplan_absolute_error':width/2,'enclosure_width':width,'fixed_orders':[48,49],'relative_width_cap':relative_width,'absolute_width_cap':abs_width,'physical_tolerance_consumed':Q(0),'acceptance_relative_area_tolerance':Q('.01'),'acceptance_XY_fraction_min':Q('.55'),'contact_set_policy':'actual location/missing/extra contact independently compared with fixed D; not scalar area only'}
 emit({'type':'area_certificate',**result,'sqrt_lower_polynomial':lo_poly,'sqrt_upper_polynomial':hi_poly,'pointwise_remainder_domain':[Q(0),Q(9,16)]})
 return result
