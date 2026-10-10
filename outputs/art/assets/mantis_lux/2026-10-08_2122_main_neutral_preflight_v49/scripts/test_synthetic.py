"""Synthetic only. No production geometry, hashes, assets or Blender imported."""
import sys,json
sys.dont_write_bytecode=True
from fractions import Fraction as F
from exact_preflight import qualify,Budget,Stop,intersections,contact_class,point
tetra=[[0,0,0],[1,0,0],[0,1,0],[0,0,1]]
faces=[[0,2,1],[0,1,3],[0,3,2],[1,2,3]]
results=[]
def check(name,fn):fn();results.append(name)
def success(v,t,components=1):
    r=qualify(v,t,Budget(),{});assert r['component_count']==components and r['visited_pairs']==r['possible_pairs'];return r
def failure(v,t,reason):
    try:qualify(v,t,Budget(),{})
    except Stop as e:assert e.reason==reason,(reason,e.reason);return
    raise AssertionError('Expected '+reason)
check('closed_tetra',lambda:success(tetra,faces))
check('orientation_reversed_still_closed',lambda:success(tetra,[x[::-1] for x in faces]))
check('open_boundary',lambda:failure(tetra,faces[:-1],'boundary_edge'))
check('duplicate_triangle',lambda:failure(tetra,faces+[faces[0][::-1]],'duplicate_triangle'))
check('degenerate',lambda:failure(tetra,[[0,0,1]],'degenerate_triangle'))
check('inconsistent_winding',lambda:failure(tetra,[faces[0][::-1]]+faces[1:],'inconsistent_edge_orientation'))
check('disjoint_components',lambda:success(tetra+[[x+3,y+3,z+3] for x,y,z in tetra],faces+[[x+4 for x in t] for t in faces],2))
pinch=tetra+[[-1,0,0],[0,-1,0],[0,0,-1]];maps={0:0,1:4,2:5,3:6}
check('vertex_link_pinch',lambda:failure(pinch,faces+[[maps[x] for x in t] for t in faces],'nonmanifold_vertex_link'))
def tri(a):return [tuple(F(x) for x in p) for p in a]
A=tri([[0,0,0],[2,0,0],[0,2,0]])
def relation(a,b,shared,expected):
    x=intersections(a,b);assert contact_class(x,shared)==expected,(x,expected);assert set(x)==set(intersections(b,a))
check('coplanar_common_edge',lambda:relation(A,tri([[2,0,0],[0,0,0],[1,-1,0]]),[A[0],A[1]],'legal_shared_edge'))
check('coplanar_common_vertex',lambda:relation(A,tri([[0,0,0],[-1,0,0],[0,-1,0]]),[A[0]],'legal_shared_vertex'))
check('coplanar_area_overlap',lambda:relation(A,tri([[0,0,0],[2,0,0],[1,1,0]]),[A[0],A[1]],'illegal_or_unclassified_contact'))
check('noncoplanar_crossing',lambda:relation(A,tri([[F(1,2),F(1,2),-1],[F(1,2),F(1,2),1],[1,F(1,2),0]]),[],'illegal_or_unclassified_contact'))
check('noncoplanar_edge',lambda:relation(A,tri([[0,0,0],[2,0,0],[1,0,1]]),[A[0],A[1]],'legal_shared_edge'))
check('tiny_positive_gap',lambda:relation(A,[(x,y,F(1,2**80)) for x,y,z in A],[],'disjoint'))
check('unindexed_coincident_vertex_not_welded',lambda:relation(A,tri([[0,0,0],[-1,0,0],[0,-1,0]]),[],'illegal_or_unclassified_contact'))
b=Budget(cells=1)
try:b.cell(2);raise AssertionError('cell cap absent')
except Stop as e:assert e.reason=='cell_budget';results.append('strict_cell_budget')
b=Budget(narrow=1);b.pair()
try:b.pair();raise AssertionError('pair cap absent')
except Stop as e:assert e.reason=='narrow_budget';results.append('strict_narrow_budget')
print(json.dumps({'passed':len(results),'fixtures':results,'production_geometry_runs':0,'Blender_runs':0},indent=2))
