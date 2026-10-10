from pathlib import Path
import json
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
c=json.loads((RUN/'data/contact_a4.json').read_text());out={}
for n,d in c.items():
 eligible=[r for r in d['samples'] if not r['boundary_sample'] and not r['vertical_riser']];good=[r for r in eligible if r['algebraic_top_gap'] is not None];bad=[r for r in eligible if r['algebraic_top_gap'] is None];out[n]={'eligible_interior_queries':len(eligible),'succeeded':len(good),'failed':len(bad),'coverage_pass':bool(eligible) and not bad,'missing_samples':bad}
(RUN/'data/query_coverage_a4.json').write_text(json.dumps(out,indent=2));print(json.dumps({n:{k:v for k,v in d.items() if k!='missing_samples'} for n,d in out.items()},indent=2));assert all(d['coverage_pass'] for d in out.values()),'Missing interior top query; cannot claim bearing pass'
