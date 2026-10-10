"""Plot actual reopened mesh data; not an edited render or model operation."""
import json,hashlib
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection,Line3DCollection
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());R=Path(__file__).resolve().parent.parent
check=json.loads((R/'data/check_t0.json').read_text());g=check['actual_target_geometry'];v=np.array(g['vertices']);tri=[t['v'] for t in g['triangles']];xyz=v[tri];norm=np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]);norm/=np.linalg.norm(norm,axis=1)[:,None];centers=xyz.mean(axis=1);bottom=np.where(norm[:,2]<-1e-6)[0];out=R/'renders/preview'
plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
fig,ax=plt.subplots(figsize=(11,7));seen=set()
for ti in bottom:
 ids=tri[ti]
 for a,b in zip(ids,ids[1:]+ids[:1]):
  e=tuple(sorted((a,b)))
  if e in seen:continue
  seen.add(e);ax.plot(v[list(e),0],v[list(e),1],color='#245b78',lw=.65)
prov=json.loads((R/'data/provenance_t0.json').read_text());domain=np.array(prov['domain']+[prov['domain'][0]]);ax.plot(domain[:,0],domain[:,1],color='#c45622',lw=1.2,linestyle='--',label='Nominal footprint')
ax.set_aspect('equal');ax.set_xlabel('World X (m)');ax.set_ylabel('World Y (m)');ax.set_title('Actual reopened carrier.05 lower-face wire\nDiagnostic geometry projection; original-light views are separate');ax.legend();fig.tight_layout();fig.savefig(out/'diagnostic_lower_wire.png',dpi=160);plt.close(fig)
fig=plt.figure(figsize=(11,8));ax=fig.add_subplot(111,projection='3d');colors=['#bd7a4a' if n[2]<-1e-6 else '#4e91a4' if n[2]>1e-6 else '#999999' for n in norm];ax.add_collection3d(Poly3DCollection(xyz,facecolors=colors,edgecolors='#243444',linewidths=.4,alpha=.18))
take=np.arange(0,len(tri),4);ax.quiver(centers[take,0],centers[take,1],centers[take,2],norm[take,0],norm[take,1],norm[take,2],length=.35,color='#bf3333',linewidth=.7)
mins=v.min(axis=0);maxs=v.max(axis=0);span=maxs-mins;ax.set_xlim(mins[0]-.5,maxs[0]+.5);ax.set_ylim(mins[1]-.5,maxs[1]+.5);ax.set_zlim(mins[2]-.25,maxs[2]+.25);ax.set_box_aspect([span[0],span[1],span[2]*6]);ax.view_init(elev=24,azim=-57);ax.set_xlabel('World X (m)');ax.set_ylabel('World Y (m)');ax.set_zlabel('World Z (m)');ax.set_title('Actual mesh wire and every fourth face normal\nDiagnostic Z display expanded 6x; not an appearance or scale render');fig.tight_layout();fig.savefig(out/'diagnostic_wire_normals.png',dpi=160);plt.close(fig)
(R/'data/diagnostic_plot_metadata.json').write_text(json.dumps({'source_check_sha256':hashlib.sha256((R/'data/check_t0.json').read_bytes()).hexdigest(),'candidate_sha256':check['candidate_sha256'],'source':'actual reopened evaluated target geometry','views':['diagnostic_lower_wire.png','diagnostic_wire_normals.png'],'normal_sampling':'every fourth evaluated triangle','display_only_z_expansion':6,'model_changed':False},indent=2));print('Actual-data diagnostic plots saved')
