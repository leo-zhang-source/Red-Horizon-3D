"""P19 static preparation: fixed B34 geometry only; no DCC/model construction."""
from pathlib import Path
import sys, json, hashlib, math, itertools, time
sys.dont_write_bytecode = True
import numpy as np
ROOT = next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists())
RUN = Path(__file__).resolve().parents[1]
B34 = ROOT/'outputs/art/assets/mantis_lux/2026-10-08_1727_low_main_mount_proposal_v34'
sys.path.insert(0,str(B34/'scripts'))
from proposal_geometry import proposed, transform, P
T=time.monotonic()
D=json.loads((RUN/'data/dispatch.json').read_text())
for ref in D['inputs']+[D['contract'],D['module_manifest']]:
    assert hashlib.sha256((ROOT/ref['path']).read_bytes()).hexdigest()==ref['sha256'],ref['path']
F=json.loads((ROOT/'outputs/art/assets/mantis_lux/2026-10-08_0357_main_mount_numeric_proposal_v31/data/full_actual_geometry.json').read_text())
G={n:np.asarray(t,dtype=float) for n,t in proposed(F).items()}
body=set(P['body_ids'])
moving={n for n in G if F['current'][n]['parent']=='B14.laser.pitch'}
def bounds(a):return [a.min(axis=(0,1)).tolist(),a.max(axis=(0,1)).tolist()]
def cylinder_profile(a):
    v=np.unique(a.reshape(-1,3),axis=0)
    return {'bounds':bounds(a),'vertices':len(v),'triangles':len(a),'x_levels':sorted(set(float(x) for x in v[:,0])),
        'radius_range': [float(x) for x in (np.linalg.norm(v[:,1:]-[-752,116],axis=1).min(),np.linalg.norm(v[:,1:]-[-752,116],axis=1).max())]}
profiles={n:cylinder_profile(t) for n,t in G.items() if any(s in n for s in ['trunnion','axle_cap','yoke_trim'])}
# No contact license is guessed from a whole-object name. Each allowed pair is
# restricted to its physical connector portion in the yaw frame, cylinder axis X.
# Exact solid intersections are still required after the actual model is built.
licenses=[]
for side in [-1,1]:
    shaft=f'B14.laser.trunnion.{side}'
    for other,interval,radius in [('optical_hull',[33,45],10),('rear_collar',[33,41],10),
        (f'yoke.{side}',[48,60],10),(f'axle_cap.{side}',[62.2,64],10),
        (f'yoke_trim.{side}',[59.5,62],10)]:
        licenses.append({'pair':[shaft,'B14.laser.'+other],'signed_x_interval':interval,'side':side,
            'radial_region':{'center_yz':[-752,116],'outer_radius':radius},
            'region_type':'bounded connector cylinder intersected with both actual closed solids',
            'surface_rule':'only intersection surfaces inside this region; no whole-part exemption',
            'volume_rule':'only positive intersection volume inside this region may remain',
            'frame':'shared yaw frame; circular outer bound invariant under all pitch 0..20'})
    licenses.append({'pair':[f'B14.laser.yoke.{side}',f'B14.laser.yoke_trim.{side}'],
        'signed_x_interval':[59.5,60],'side':side,'radial_region':{'center_yz':[-752,116],'outer_radius':18},
        'region_type':'actual trim solid intersected with the yoke and finite X slab',
        'surface_rule':'contact/embedded surface only in declared slab and actual trim boundary',
        'volume_rule':'only intersection in declared slab, not the whole yoke or trim'})
out={'assignment':D['assignment'],'scope':'numeric static preparation only, no Blender invocation',
    'input_refs_verified':len(D['inputs'])+2,'profiles':profiles,
    'actual_pitch_parent_ids':sorted(moving),
    'B34_numeric_parent_correction':{'previous_pitch_set':sorted(body),'actual_additions':sorted(moving-body),
    'action':'preserve actual parent chain and include caps/trunnions in all pitch checks'},
    'proposed_joint_licenses':licenses,'seconds':time.monotonic()-T,
    'status':'inspection; licenses not yet frozen or accepted; full proof follows'}
(RUN/'data/joint_inventory.json').write_text(json.dumps(out,indent=2))
print(json.dumps(out,indent=2))
