import bpy,json
from pathlib import Path
B=Path(__file__).resolve().parents[1];bpy.ops.wm.open_mainfile(filepath=str(B/'models/Red_Horizon_ARES07_Aircraft_v09.blend'));m=bpy.data.materials['Robot | enamel over industrial steel'];r={'diffuse_color':list(m.diffuse_color),'nodes':[]}
for n in m.node_tree.nodes:
 d={'name':n.name,'type':n.type}
 if n.type=='VALTORGB':d['ramp']=[{'position':e.position,'color':list(e.color)} for e in n.color_ramp.elements]
 if n.type=='BSDF_PRINCIPLED':d['inputs']={k:{'value':list(n.inputs[k].default_value) if k=='Base Color' else n.inputs[k].default_value,'from':[l.from_node.name for l in n.inputs[k].links]} for k in ['Base Color','Metallic','Roughness']}
 if n.type in {'MIX','MIX_RGB','MAP_RANGE'}:d['inputs']=[{'name':v.name,'value':list(v.default_value) if hasattr(v.default_value,'__len__') else v.default_value} for v in n.inputs if hasattr(v,'default_value')]
 r['nodes'].append(d)
(B/'data/robot_material_source.json').write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
