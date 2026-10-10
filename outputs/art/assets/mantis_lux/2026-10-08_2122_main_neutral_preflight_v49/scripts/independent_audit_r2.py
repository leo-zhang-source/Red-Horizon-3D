"""Independent result arithmetic/topology audit, no import of production kernel."""
import json,time
from collections import Counter,defaultdict
from fractions import Fraction as Q
def check_deadline(deadline,clock=time.monotonic):
    if clock()>deadline:raise TimeoutError("Independent audit/worker270second deadline exceeded")
def audit(root,run,scope,result,deadline,clock=time.monotonic):
    check_deadline(deadline,clock)
    read=lambda p:json.loads(p.read_text())
    a=read(root/scope['actual_path'])['candidate'];r=read(root/scope['reference_path'])['current'];checks=[]
    check_deadline(deadline,clock)
    for report in result['coordinate_checks']:
        check_deadline(deadline,clock)
        d=read(run/'data'/report['file']);n=d['object'];maximum=Q(0)
        assert a[n]['triangles']==r[n]['triangles'] and len(a[n]['vertices'])==len(r[n]['vertices'])
        for row in d['rows']:
            check_deadline(deadline,clock)
            i=row['vertex'];original=r[n]['vertices'][i];target=a[n]['vertices'][i]
            delta=[Q(target[k])-Q(original[k])-Q(scope['translation'][k]) for k in range(3)]
            assert list(map(Q,row['difference_exact']))==delta
            maximum=max(maximum,*map(abs,delta));assert row['within_representation_bound']==(max(map(abs,delta))<=Q(1,10000))
        assert maximum==Q(d['maximum_exact']);checks.append({'kind':'independent_coordinate_differences','object':n,'vertices':len(d['rows'])})
    for row in result['mesh_checks']:
        check_deadline(deadline,clock)
        if row.get('status')!='applicable_closed_oriented_components':continue
        mesh=(a if row['dataset']=='candidate' else r)[row['object']];T=mesh['triangles'];edges=Counter();directed=Counter()
        for t in T:
            check_deadline(deadline,clock)
            for i in range(3):
                u,v=t[i],t[(i+1)%3];edges[tuple(sorted((u,v)))]+=1;directed[(u,v)]+=1
        assert all(v==2 for v in edges.values()) and all(directed[(u,v)]==directed[(v,u)] for u,v in directed)
        assert row['edge_count']==len(edges) and row['visited_pairs']==len(T)*(len(T)-1)//2
        assert row['visited_pairs']==row['aabb_separated']+row['narrow_pairs']
        assert row['narrow_pairs']==row['disjoint']+row['legal_shared_edge']+row['legal_shared_vertex']
        # Independent global determinant integration; production integrates each component relative to a local origin.
        volume6=Q(0)
        for t in T:
            check_deadline(deadline,clock)
            p,q,s=[[Q(x) for x in mesh['vertices'][i]] for i in t]
            volume6+=p[0]*(q[1]*s[2]-q[2]*s[1])-p[1]*(q[0]*s[2]-q[2]*s[0])+p[2]*(q[0]*s[1]-q[1]*s[0])
        assert volume6==sum(Q(x['oriented_volume6']) for x in row['components'])
        checks.append({'kind':'independent_edges_volume_and_coverage_ledger','object':row['object'],'dataset':row['dataset']})
    check_deadline(deadline,clock)
    return {'status':'limited_independent_arithmetic_checks_passed','checks':checks,'self_intersection_geometry_independently_recomputed':False,'failure_witness_independently_recomputed':False,'scope':'Coordinate differences and completed-mesh edges/oriented-volume/coverage ledger only; C must independently assess geometric solver and any first failure'}
