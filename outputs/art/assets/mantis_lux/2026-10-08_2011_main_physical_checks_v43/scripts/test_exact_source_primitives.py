"""Static mathematical fixtures only; no candidate/source JSON or Blender reads."""
import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
from exact_source_math import *
RUN=Path(__file__).resolve().parents[1];tests=[]
def ck(name,condition):tests.append({'test':name,'passed':bool(condition)});assert condition,name
square=[(Q(0),Q(0)),(Q(1),Q(0)),(Q(1),Q(1)),(Q(0),Q(1))];tiny=Q(1,2**80);strip=[(Q(0),Q(0)),(tiny,Q(0)),(tiny,Q(1)),(Q(0),Q(1))]
ck('nonzero2^-80 strip preserved exactly',signed(clip(square,strip))==tiny)
ck('exact convex difference area',sum(signed(p) for p in difference(square,strip))==1-tiny)
ck('closed exact full coverage',difference(square,square)==[])
ck('partial boundary intervals do not pass',not covers_unit([(Q(0),Q(1,2)),(Q(1,2)+tiny,Q(1))]))
ck('exact touching intervals cover',covers_unit([(Q(0),Q(1,2)),(Q(1,2),Q(1))]))
ck('boundary endpoint missing rejected',not covers_unit([(tiny,Q(1))]))
ck('collinear boundary edge full interval',interval((Q(0),Q(0)),(Q(1),Q(0)),square)==(Q(0),Q(1)))
ck('point outside has no interval',interval((Q(-1),Q(-1)),(Q(-1),Q(-1)),square) is None)
ck('point on boundary retains closed interval',interval((Q(0),Q(0)),(Q(0),Q(0)),square)==(Q(0),Q(1)))
ck('exact sloping plane',plane([(Q(0),Q(0),Q(3)),(Q(1),Q(0),Q(5)),(Q(0),Q(1),Q(7))])==(Q(2),Q(4),Q(3)))
ck('zero projection detected exactly',plane([(Q(0),Q(0),Q(0)),(Q(1),Q(0),Q(1)),(Q(1),Q(0),Q(2))]) is None)
ck('tiny nonzero projection never dropped',plane([(Q(0),Q(0),Q(0)),(Q(1),Q(0),Q(0)),(Q(1),tiny,Q(1))]) is not None)
ck('gap halfplane leaves exact half square',signed(linear_clip(square,(Q(1),Q(0),Q(-1,2)),False))==Q(1,2))
remaining=[square]
for domain in [[(Q(0),Q(0)),(Q(1,2),Q(0)),(Q(1,2),Q(1)),(Q(0),Q(1))],[(Q(1,2),Q(0)),(Q(1),Q(0)),(Q(1),Q(1)),(Q(1,2),Q(1))]]:remaining=[piece for p in remaining for piece in difference(p,domain)]
ck('two domains exactly exhaust union',not remaining)
(RUN/'data/exact_source_primitive_controls.json').write_text(json.dumps({'scope':'static algebra fixtures only; no actual model validation','tests':tests},indent=2));print('STATIC_CONTROLS',len(tests),'PASSED')
