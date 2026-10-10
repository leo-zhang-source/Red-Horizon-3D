"""C independent exhaustive triangle AABB broad phase and geometric intersection audit."""
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np
from shapely.geometry import Polygon

RUN = Path(__file__).resolve().parent.parent
data = json.loads((RUN / "data/actual_scene.json").read_text())
TARGET = "B16.core.contact.carrier.06"
targets = (TARGET,)
neighbors = sorted(data["neighbors"])


def prep(g):
    v = np.asarray(g["vertices"], dtype=float)
    all_ids = np.asarray([t["vertices"] for t in g["triangles"]], dtype=int)
    all_xyz = v[all_ids]
    all_normals = np.cross(all_xyz[:,1]-all_xyz[:,0], all_xyz[:,2]-all_xyz[:,0])
    all_lengths = np.linalg.norm(all_normals, axis=1)
    keep = np.flatnonzero(all_lengths > 1e-8)
    ids = all_ids[keep]
    xyz = all_xyz[keep]
    raw_normals = np.cross(xyz[:,1]-xyz[:,0], xyz[:,2]-xyz[:,0])
    length = np.linalg.norm(raw_normals, axis=1)
    assert len(keep)>0
    return {"v":v,"ids":ids,"xyz":xyz,"normals":raw_normals/length[:,None],"lo":xyz.min(axis=1),"hi":xyz.max(axis=1),
            "original_indices":keep,"degenerate_indices":np.flatnonzero(all_lengths<=1e-8).tolist(),"original_triangle_count":len(all_ids)}


def segment_hit(a,b,t,eps=1e-7):
    direction=b-a
    e1=t[1]-t[0]
    e2=t[2]-t[0]
    h=np.cross(direction,e2)
    det=float(e1@h)
    if abs(det)<1e-10:
        return None
    s=a-t[0]
    u=float(s@h)/det
    if not -eps<=u<=1+eps:
        return None
    q=np.cross(s,e1)
    w=float(direction@q)/det
    if w < -eps or u+w > 1+eps:
        return None
    d=float(e2@q)/det
    if not -eps<=d<=1+eps:
        return None
    return a+d*direction


def point_on_shared(p,shared):
    for v in shared:
        if np.linalg.norm(p-v)<1e-5:
            return True
    if len(shared)>=2:
        for i in range(len(shared)):
            for j in range(i+1,len(shared)):
                a,b=shared[i],shared[j]
                d=b-a
                den=float(d@d)
                if den==0:
                    continue
                u=float((p-a)@d)/den
                if -1e-6<=u<=1+1e-6 and np.linalg.norm(p-(a+u*d))<1e-5:
                    return True
    return False


def plane_pair(pa,pb,na,nb):
    return np.linalg.norm(np.cross(na,nb))<1e-6 and np.max(np.abs((pb-pa[0])@na))<1e-5


def intersects(pa,pb,na,nb,shared):
    if plane_pair(pa,pb,na,nb):
        drop=int(np.argmax(np.abs(na)))
        keep=[k for k in range(3) if k!=drop]
        poly_a=Polygon(pa[:,keep]);poly_b=Polygon(pb[:,keep])
        return poly_a.intersection(poly_b).area>1e-8, "coplanar"
    for edges, face in ((pa,pb),(pb,pa)):
        for i in range(3):
            p=segment_hit(edges[i],edges[(i+1)%3],face)
            if p is not None and not point_on_shared(p,shared):
                return True,"noncoplanar"
    return False,"noncoplanar"


def audit(A,B,selfpair=False):
    count_a,count_b=len(A["ids"]),len(B["ids"])
    total=count_a*(count_a-1)//2 if selfpair else count_a*count_b
    stats=Counter()
    hits=[]
    for i in range(count_a):
        box=(A["lo"][i]<=B["hi"]+1e-7).all(axis=1)&(B["lo"]<=A["hi"][i]+1e-7).all(axis=1)
        for j in np.flatnonzero(box):
            if selfpair and j<=i:
                continue
            stats["aabb_candidates"]+=1
            shared_ids=set(map(int,A["ids"][i]))&set(map(int,B["ids"][j])) if selfpair else set()
            shared=[A["v"][k] for k in shared_ids]
            hit,kind=intersects(A["xyz"][i],B["xyz"][j],A["normals"][i],B["normals"][j],shared)
            stats[kind+"_tested"]+=1
            if hit:
                stats["unexpected"]+=1
                sig_a=tuple(sorted(tuple(p) for p in A["xyz"][i]))
                sig_b=tuple(sorted(tuple(p) for p in B["xyz"][j]))
                hits.append({"a":int(A["original_indices"][i]),"b":int(B["original_indices"][j]),"kind":kind,"signature":(sig_a,sig_b,kind)})
    return {"all_pairs":total,**stats,"hits":hits}


prepared_source={n:prep(data["source_targets"][n]["evaluated"]) for n in targets}
prepared_candidate={n:prep(data["candidate_targets"][n]["evaluated"]) for n in targets}
prepared_neighbors={n:prep(data["neighbors"][n]) for n in neighbors}
results={}
for name in targets:
    source=audit(prepared_source[name],prepared_source[name],True)
    candidate=audit(prepared_candidate[name],prepared_candidate[name],True)
    results[name+" self"]={"source":source,"candidate":candidate}
for i,name in enumerate(targets):
    other=targets[i+1] if i+1<len(targets) else None
    for neighbor in neighbors+([other] if other else []):
        old_b=prepared_neighbors[neighbor] if neighbor in prepared_neighbors else prepared_source[neighbor]
        new_b=prepared_neighbors[neighbor] if neighbor in prepared_neighbors else prepared_candidate[neighbor]
        source=audit(prepared_source[name],old_b)
        candidate=audit(prepared_candidate[name],new_b)
        results[name+" / "+neighbor]={"source":source,"candidate":candidate}

summary={}
checks={}
checks["all_candidate_triangles_nondegenerate"] = not prepared_candidate[TARGET]["degenerate_indices"]
for key,pair in results.items():
    source,candidate=pair["source"],pair["candidate"]
    source_sigs={h["signature"] for h in source["hits"]}
    fresh=[h for h in candidate["hits"] if h["signature"] not in source_sigs]
    summary[key]={"source_all_pairs":source["all_pairs"],"candidate_all_pairs":candidate["all_pairs"],
                  "source_aabb":source.get("aabb_candidates",0),"candidate_aabb":candidate.get("aabb_candidates",0),
                  "source_unexpected":len(source["hits"]),"candidate_unexpected":len(candidate["hits"]),
                  "new_signature_hits":len(fresh),"new_examples":[{k:v for k,v in h.items() if k!="signature"} for h in fresh[:8]],
                  "candidate_examples":[{k:v for k,v in h.items() if k!="signature"} for h in candidate["hits"][:8]]}
    if key == TARGET+" self":
        checks[key+" zero"] = len(candidate["hits"])==0
    else:
        checks[key+" no new"] = len(fresh)==0

result={"checks":checks,"passed":all(checks.values()),"pairs":summary,
        "candidate_degenerate_triangle_ids":prepared_candidate[TARGET]["degenerate_indices"],
        "method":"Independent C32 predicates on P38 target/self and all actual-AABB-neighbor evaluated triangle pairs; AABB then coplanar polygon area or segment/triangle intersection; self shared geometry only exempt when hit lies on real common point/edge; source signature comparison for preexisting neighbor contacts. Degenerate triangles are separately reported and excluded from pair normals; their presence fails the overall check."}
(RUN/"data/pair_audit.json").write_text(json.dumps(result,indent=2)+"\n")
print(json.dumps({"passed":result["passed"],"checks":checks,"counts":{k:[v["candidate_aabb"],v["candidate_unexpected"],v["new_signature_hits"]] for k,v in summary.items()}}))
raise SystemExit(0 if result["passed"] else 1)
