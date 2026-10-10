"""R2 lifecycle helpers, pure or bounded file-only; no geometry interpretation."""
import os,hashlib
from pathlib import Path
import runtime_support as U
from math_core import Stop

def persist_marker(file,payload,sync_fn=None):
 sync_fn=sync_fn or os.fsync
 file.seek(0);file.truncate()
 if file.write(payload)!=len(payload):raise Stop('MARKER_FAILURE',{'consumed':True,'reason':'short marker write'})
 sync_fn(file.fileno())
 fd=os.open(file.name.parent,os.O_RDONLY)
 try:sync_fn(fd)
 except BaseException as e:raise Stop('MARKER_FAILURE',{'consumed':True,'reason':'parent directory fsync failed','error':repr(e)})
 finally:os.close(fd)
 return hashlib.sha256(payload).hexdigest()

def failure_closure(root,out,refs,limits,check):
 """Preserve first failure outside this function. No solver invocation; all omissions explicit."""
 after=[];proofs=[];block=None
 for ref in refs:
  row={'path':ref['path'],'expected':ref['sha256'],'status':'unverified'}
  if block is None:
   try:
    check();p=Path(ref['path']);p=p if p.is_absolute() else root/p
    row['actual']=U.hash_file(p,check);row['status']='same' if row['actual']==ref['sha256'] else 'changed'
   except BaseException as e:
    row['reason']=repr(e)
    # A missing input does not prevent other intact inputs being checked. Clock/resource failure does.
    if isinstance(e,Stop):block={'kind':e.kind,'detail':e.detail}
  else:row['reason']={'remaining_audit_stopped':block}
  after.append(row)
 inventory={'status':'verified','meaning':'closed and fsynced bytes/prefix only; mathematical completeness is not asserted'}
 try:
  names=[]
  for p in out.glob('proof_*.jsonl'):
   if len(names)>=limits['max_shards']:raise Stop('RESOURCE_STOP',{'proof_inventory':'more than registered shard bound'})
   names.append(p)
  for p in sorted(names):
   row={'path':str(p.relative_to(root)),'status':'unverified'}
   try:
    check()
    if p.is_symlink():raise Stop('EXECUTION_FAULT',{'proof':'symlink'})
    row['bytes']=p.stat().st_size
    if row['bytes']>limits['file_bytes']:raise Stop('RESOURCE_STOP',{'proof_file_bytes':row['bytes']})
    # Only this attempt's already-written output. Does not rewrite any payload.
    with p.open('r+b',buffering=0) as f:os.fsync(f.fileno())
    row['sha256']=U.hash_file(p,check,limits['file_bytes']);row['status']='closed_prefix_hashed'
   except BaseException as e:row['reason']=repr(e)
   proofs.append(row)
 except BaseException as e:inventory={'status':'unverified','reason':repr(e),'meaning':'do not infer omitted shards absent'}
 return {'inputs_after':after,'closed_proof_hashes':proofs,'proof_inventory':inventory,'no_geometry_computation':True,'all_inputs_verified_same':all(x['status']=='same' for x in after) and len(after)==len(refs)}
