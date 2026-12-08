from pathlib import Path
import sys,time,json,hashlib,importlib.util,copy
B=Path(__file__).resolve().parents[2];T=time.monotonic();checks=[]
for p in [*(B/'scripts/candidate').glob('*.py'),B/'scripts/tests/p51_probe_worker.py']:compile(p.read_text(),str(p),'exec');checks.append(str(p.name)+' syntax')
p=B/'scripts/candidate/resource_runtime.py';spec=importlib.util.spec_from_file_location('r',p);M=importlib.util.module_from_spec(spec);spec.loader.exec_module(M)
man=json.loads((B/'data/author/probe_registration.json').read_text())
assert M.managed_rejection(man['commands']['P51_probe_H'],B/'logs/review/test.log');checks.append('omitted managed identity denied')
assert M.managed_rejection(['/bin/true'],B/'logs/author/ordinary.log') is None;checks.append('ordinary route preserved')
assert M.managed_rejection(['blender','-b'],B/'logs/review/a.log',blender_task='old');checks.append('old scoped task denied')
try:M.authorize(man['commands']['P51_probe_H'],B/'logs/review/test.log','P51_probe_H',4)
except M.Rejected:checks.append('inactive real trial denied')
else:raise AssertionError('inactive authorized')
s={'schema':1,'backend_sha256':M.CODE,'slots':{'H1':None,'L1':None,'L2':None},'operations':{}};assert M.validate_ledger(s)==s;checks.append('bounded empty ledger')
for label,edit in [('old_code',lambda q:q.update(backend_sha256='0'*64)),('slot',lambda q:q['slots'].update(H1='missing')),('nan',lambda q:q.update(schema=float('nan')))]:
 q=copy.deepcopy(s);edit(q)
 try:M.validate_ledger(q)
 except M.Unknown:checks.append(label+' unknown')
 else:raise AssertionError(label)
assert len(man['tasks'])==3 and all(len(t['inputs'])==2 for t in man['tasks'].values());checks.append('three probe records plus independent token')
files=[*(B/'scripts/candidate').glob('*.py'),B/'scripts/tests/p51_probe_worker.py'];result={'passed':True,'checks':checks,'elapsed_s':time.monotonic()-T,'source_hashes':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files},'control_metrics':M.METRICS,'no_workload_started':True};(B/'data/author/initial_result.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'passed':True,'checks':len(checks),'elapsed_s':result['elapsed_s']}))
