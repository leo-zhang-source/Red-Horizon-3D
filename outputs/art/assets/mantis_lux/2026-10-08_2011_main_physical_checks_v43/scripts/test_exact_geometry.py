"""Algorithm fixtures only, no candidate/data adapter imports."""
from pathlib import Path
import json,sys
sys.dont_write_bytecode=True
from exact_triangles import triangle_relation
from exact_interfaces import horizontal,contact
from exact_source_math import Q
RUN=Path(__file__).resolve().parents[1];tests=[]
def ck(n,ok):tests.append({'test':n,'passed':bool(ok)});assert ok,n
A=[[0,0,0],[2,0,0],[0,2,0]]
for n,b,want in [('transverse crossing',[[.5,.5,-1],[.5,.5,1],[1.5,.5,0]],'contact_or_crossing'),('parallel separated',[[0,0,1],[2,0,1],[0,2,1]],'separated'),('coplanar overlap',[[.2,.2,0],[.8,.2,0],[.2,.8,0]],'contact_or_crossing'),('coplanar disjoint',[[3,3,0],[4,3,0],[3,4,0]],'separated'),('point touch',[[2,0,0],[3,0,1],[3,1,1]],'contact_or_crossing'),('tiny positive separation',[[0,0,2**-80],[2,0,2**-80],[0,2,2**-80]],'separated'),('degenerate unknown',[[0,0,0],[1,0,0],[2,0,0]],'unknown_degenerate')]:ck(n,triangle_relation(A,b)['status']==want)
up={'vertices':[[0,0,0],[1,0,0],[1,1,0],[0,1,0]],'triangles':[[0,1,2],[0,2,3]]};down={'vertices':up['vertices'],'triangles':[[0,2,1],[0,3,2]]}
ck('exact full unit contact',contact(horizontal(up,0,True),horizontal(down,0,False))==1)
shift={'vertices':[[x,y,z+2**-80] for x,y,z in down['vertices']],'triangles':down['triangles']}
ck('positive Z gap never turned into contact',not horizontal(shift,0,False))
ck('wrong face orientation rejected',not horizontal(up,0,False))
thin={'vertices':[[0,0,0],[2**-80,0,0],[2**-80,1,0],[0,1,0]],'triangles':down['triangles']}
ck('thin contact area retained',contact(horizontal(up,0,True),horizontal(thin,0,False))==Q(1,2**80))
(RUN/'data/exact_geometry_controls.json').write_text(json.dumps({'scope':'Synthetic fixtures only; no actual model/poses computed','tests':tests},indent=2));print('EXACT_GEOMETRY_FIXTURES',len(tests),'PASS')
