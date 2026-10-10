"""Exact rational neutral mesh qualification. Pure functions; no files or Blender."""
from fractions import Fraction as F
from collections import defaultdict
import math,time
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,s):return tuple(x*s for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def normal(t):return cross(sub(t[1],t[0]),sub(t[2],t[0]))
def rational(x):
    if isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x):raise ValueError('Nonfinite/non-numeric coordinate')
    return F(x)
def point(v):
    if len(v)!=3:raise ValueError('Point must have 3 coordinates')
    return tuple(rational(x) for x in v)
def unique(seq):return list(dict.fromkeys(seq))
def inside(p,t):
    n=normal(t)
    return dot(n,sub(p,t[0]))==0 and all(dot(cross(sub(t[(i+1)%3],t[i]),sub(p,t[i])),n)>=0 for i in range(3))
def intersections(a,b):
    """Vertices of exact convex triangle intersection, including point/line contact."""
    na,nb=normal(a),normal(b)
    if na==(0,0,0) or nb==(0,0,0):raise ValueError('Degenerate triangle')
    da=[dot(nb,sub(p,b[0])) for p in a];db=[dot(na,sub(p,a[0])) for p in b]
    if all(x>0 for x in da) or all(x<0 for x in da) or all(x>0 for x in db) or all(x<0 for x in db):return []
    if all(x==0 for x in da):
        poly=list(a)
        for i in range(3):
            edge=sub(b[(i+1)%3],b[i]);old=poly;poly=[]
            if not old:break
            for j,p in enumerate(old):
                q=old[(j+1)%len(old)];dp=dot(cross(edge,sub(p,b[i])),nb);dq=dot(cross(edge,sub(q,b[i])),nb)
                if dp>=0:poly.append(p)
                if (dp<0<dq) or (dq<0<dp):poly.append(add(p,mul(sub(q,p),dp/(dp-dq))))
            poly=unique(poly)
        return poly
    points=[]
    for tri,other,ds in [(a,b,da),(b,a,db)]:
        for i,p in enumerate(tri):
            q=tri[(i+1)%3];dp,dq=ds[i],ds[(i+1)%3]
            if dp==0 and inside(p,other):points.append(p)
            if dp*dq<0:
                v=add(p,mul(sub(q,p),dp/(dp-dq)))
                if inside(v,other):points.append(v)
    return unique(points)
def on_segment(p,a,b):
    return cross(sub(p,a),sub(b,a))==(0,0,0) and all(min(a[i],b[i])<=p[i]<=max(a[i],b[i]) for i in range(3))
def contact_class(points,shared):
    if not points:return 'disjoint'
    if len(shared)==1 and all(p==shared[0] for p in points):return 'legal_shared_vertex'
    if len(shared)==2 and all(on_segment(p,*shared) for p in points):return 'legal_shared_edge'
    return 'illegal_or_unclassified_contact'
class Stop(Exception):
    def __init__(self,reason,evidence):self.reason=reason;self.evidence=evidence;super().__init__(reason)
class Budget:
    def __init__(self,seconds=270,cells=100000,narrow=2000000):
        self.start=time.monotonic();self.seconds=seconds;self.cell_limit=cells;self.narrow_limit=narrow;self.cells=0;self.narrow=0
    def check(self):
        if time.monotonic()-self.start>self.seconds:raise Stop('worker_time_budget',{'seconds':time.monotonic()-self.start})
    def cell(self,n):
        self.cells+=n
        if self.cells>self.cell_limit:raise Stop('cell_budget',{'requested_total':self.cells,'limit':self.cell_limit})
        self.check()
    def pair(self):
        self.narrow+=1
        if self.narrow>self.narrow_limit:raise Stop('narrow_budget',{'requested_total':self.narrow,'limit':self.narrow_limit})
        self.check()
def qualify(vertices,triangles,budget,row):
    """Stops at first failed gate; never repairs, welds, or advances past a failure."""
    V=[point(v) for v in vertices];T=[tuple(t) for t in triangles]
    row.update(vertex_count=len(V),triangle_count=len(T),gate='schema',completed_gates=[])
    if not V or not T:raise Stop('empty_mesh',row)
    for i,t in enumerate(T):
        if len(t)!=3 or any(type(x)!=int or not 0<=x<len(V) for x in t):raise Stop('bad_triangle_indices',{'triangle':i,'indices':t})
    row['completed_gates'].append('schema');row['gate']='degenerate_duplicate'
    seen_index={};seen_geometry={};edges=defaultdict(list);incident=defaultdict(list)
    for i,t in enumerate(T):
        budget.check();coords=tuple(V[x] for x in t)
        if normal(coords)==(0,0,0):raise Stop('degenerate_triangle',{'triangle':i,'indices':t,'coordinates':coords})
        ki=tuple(sorted(t));kg=tuple(sorted(coords))
        if ki in seen_index or kg in seen_geometry:raise Stop('duplicate_triangle',{'triangle':i,'prior':seen_index.get(ki,seen_geometry.get(kg)),'indices':t})
        seen_index[ki]=i;seen_geometry[kg]=i
        for k,a in enumerate(t):
            b=t[(k+1)%3];edges[tuple(sorted((a,b)))].append((i,a,b));incident[a].append(i)
    row.update(degenerate_count=0,duplicate_face_count=0,exact_duplicate_coordinate_count=len(V)-len(set(V)))
    row['completed_gates'].append('degenerate_duplicate');row['gate']='edge_incidence_orientation'
    boundary=[(e,h) for e,h in edges.items() if len(h)==1];nonmanifold=[(e,h) for e,h in edges.items() if len(h)>2]
    inconsistent=[(e,h) for e,h in edges.items() if len(h)==2 and h[0][1:]==h[1][1:]]
    row.update(edge_count=len(edges),boundary_edge_count=len(boundary),nonmanifold_edge_count=len(nonmanifold),inconsistent_orientation_edge_count=len(inconsistent))
    if boundary or nonmanifold or inconsistent:
        category='boundary_edge' if boundary else 'nonmanifold_edge' if nonmanifold else 'inconsistent_edge_orientation'
        e,h=(boundary or nonmanifold or inconsistent)[0]
        raise Stop(category,{'edge':e,'incidence':h,'counts':{k:row[k] for k in ('boundary_edge_count','nonmanifold_edge_count','inconsistent_orientation_edge_count')},'note':'Original indices retained. Exact coincident split vertices are not welded or silently accepted.'})
    row['completed_gates'].append('edge_incidence_orientation');row['gate']='vertex_links_components'
    for v,faces in incident.items():
        link=defaultdict(list)
        for ti in faces:
            a,b=[x for x in T[ti] if x!=v];link[a].append(b);link[b].append(a)
        seen=set();todo=[next(iter(link))]
        while todo:
            x=todo.pop()
            if x in seen:continue
            seen.add(x);todo.extend(y for y in link[x] if y not in seen)
        if len(seen)!=len(link) or any(len(n)!=2 for n in link.values()):raise Stop('nonmanifold_vertex_link',{'vertex':v,'link':dict(link)})
    unused=sorted(set(range(len(V)))-set(incident))
    if unused:raise Stop('unused_vertices',{'count':len(unused),'first':unused[0]})
    adj=[set() for _ in T]
    for h in edges.values():a,b=h[0][0],h[1][0];adj[a].add(b);adj[b].add(a)
    components=[];unseen=set(range(len(T)))
    while unseen:
        todo=[min(unseen)];faces=[]
        while todo:
            x=todo.pop()
            if x not in unseen:continue
            unseen.remove(x);faces.append(x);todo.extend(sorted(adj[x],reverse=True))
        origin=V[T[faces[0]][0]]
        volume6=sum(dot(sub(V[T[i][0]],origin),cross(sub(V[T[i][1]],origin),sub(V[T[i][2]],origin))) for i in faces)
        if volume6==0:raise Stop('zero_oriented_component_volume',{'first_triangle':min(faces),'face_count':len(faces)})
        components.append({'first_triangle':min(faces),'face_count':len(faces),'oriented_volume6':str(volume6),'orientation':'positive' if volume6>0 else 'negative'})
    row.update(components=components,component_count=len(components),unused_vertices=0)
    row['completed_gates'].append('vertex_links_components');row['gate']='complete_self_intersection'
    tri=[tuple(V[k] for k in t) for t in T];boxes=[[(min(p[k] for p in t),max(p[k] for p in t)) for k in range(3)] for t in tri]
    row.update(possible_pairs=len(T)*(len(T)-1)//2,visited_pairs=0,aabb_separated=0,narrow_pairs=0,disjoint=0,legal_shared_edge=0,legal_shared_vertex=0)
    for i in range(len(T)):
        budget.check()
        for j in range(i+1,len(T)):
            row['visited_pairs']+=1
            if any(boxes[i][k][1]<boxes[j][k][0] or boxes[j][k][1]<boxes[i][k][0] for k in range(3)):
                row['aabb_separated']+=1;continue
            budget.pair();row['narrow_pairs']+=1
            points=intersections(tri[i],tri[j]);budget.cell(len(points))
            shared_ids=sorted(set(T[i])&set(T[j]));shared=[V[k] for k in shared_ids];category=contact_class(points,shared)
            if category=='illegal_or_unclassified_contact':
                raise Stop(category,{'triangle_pair':[i,j],'shared_indices':shared_ids,'intersection_vertices':points,'triangles':[tri[i],tri[j]],'note':'No tolerance and no coordinate welding; contact outside indexed common face must be investigated.'})
            row[category]+=1
    row['completed_gates'].append('complete_self_intersection');row['gate']='complete';row['status']='applicable_closed_oriented_components'
    row['limits']='Per-component bounded surface qualification only; mutual containment and material solid semantics not checked'
    return row
