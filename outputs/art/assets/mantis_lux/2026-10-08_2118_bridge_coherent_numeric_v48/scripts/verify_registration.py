from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];ROOT=next(p for p in R.parents if (p/'AGENTS.md').is_file())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
def main():
 p=R/'data/registration_request.json';reg=json.loads(p.read_text());refs=reg['inputs']+reg['scripts']+reg['scope_records']+reg['runtime_dependencies']
 for ref in refs:
  f=Path(ref['path']) if ref.get('absolute') else ROOT/ref['path'];assert sha(f)==ref['sha256'],ref['path']
 assert not (R/'data/execution_started.json').exists()
 assert not list((R/'data/evidence').glob('*'))
 print(json.dumps({'all_references_verified':len(refs),'registration_sha256':sha(p),'production_executions':0,'production_evidence_records':0}))
if __name__=='__main__':main()
