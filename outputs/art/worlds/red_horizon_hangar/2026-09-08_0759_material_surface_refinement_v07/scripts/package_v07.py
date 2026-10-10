from pathlib import Path
import json,hashlib,shutil
from PIL import Image,ImageDraw,ImageFont
B=Path(__file__).resolve().parents[1];R=json.loads((B/'data/material_changes_v07.json').read_text());V=json.loads((B/'data/validation_v07.json').read_text());A=json.loads((B/'data/source_audit.json').read_text());assert V['passed']
before=json.loads((B/'data/render_Before_final.json').read_text());after=json.loads((B/'data/render_After_final.json').read_text());assert before==after,'Comparison parameters differ'
fontpath='/System/Library/Fonts/Supplemental/Arial.ttf';font=ImageFont.truetype(fontpath,25);small=ImageFont.truetype(fontpath,18)
keys=['01_Aircraft_Material','02_Hangar_Overall','03_Door_Floor'];outputs=[]
for key in keys:
 result=Image.new('RGB',(3200,1060),(24,28,31));dr=ImageDraw.Draw(result)
 for j,(label,ver) in enumerate([('Before','v06'),('After','v07')]):
  im=Image.open(B/'renders/preview'/(key+'_'+label+'_final.png')).convert('RGB');assert im.size==(1600,1000)
  if key!='02_Hangar_Overall':
   detail='Detail_Engine' if key.startswith('01') else 'Detail_Oil';sz=(480,300) if key.startswith('01') else (400,250);x,y=(20,675) if key.startswith('01') else (1180,725)
   sub=Image.open(B/'renders/preview'/(detail+'_'+label+'_final.png')).convert('RGB').resize(sz,Image.Resampling.LANCZOS);draw=ImageDraw.Draw(im);draw.rectangle((x-3,y-27,x+sz[0]+3,y+sz[1]+3),fill=(24,28,31));draw.text((x+6,y-25),'ENGINE SURFACE DETAIL' if key.startswith('01') else 'EXISTING OIL RESIDUE',font=small,fill=(223,225,227));im.paste(sub,(x,y))
  result.paste(im,(j*1600,60));dr.text((j*1600+24,17),label.upper()+' / '+ver,font=font,fill=(231,234,236))
 dr.line((1599,0,1599,1060),fill=(94,104,110),width=2);p=B/'renders/comparison'/(key+'_BeforeAfter.png');result.save(p);outputs.append(str(p))
for p in (B/'models').glob('*.blend[0-9]'):shutil.move(str(p),str(B/'backups'/p.name))
modelhash=hashlib.sha256(Path(R['output']).read_bytes()).hexdigest();assert hashlib.sha256(Path(R['source']).read_bytes()).hexdigest()==R['source_sha256']
R['output_sha256']=modelhash;R['comparison_images']=outputs;R['render_parameters_match']=True;R['visual_review']=['Aircraft hero: armor variation restrained; glass and nose/tail geometry retained.','Engine close-up: rounded sidewall shading, hard front rim and unchanged throat detail.','Column_BoltedJoint.009 close-up: localized end oxidation, center mostly metal.','Door_TornBracket_WallHalf close-up: damage/oxidation stays by track, no geometry change.','Oil patch: retained outline; dark brown nonmetallic centre and rough dry edge.'];(B/'data/material_changes_v07.json').write_text(json.dumps(R,indent=2))
lines=['# v07 材质、表面、平滑与倒角修复','','## 文件与来源','',
'按最后指示，以 2026-09-07_2223_airframe_shape_v06 为唯一源工程；不采用早先文本指定的 v03。交付版本顺延为 v07，保留 v06 的全部形体及细节修复。','',f"源文件：`{R['source']}`",'',f"最终模型：`{R['output']}`",'',f"v06 SHA-256：`{R['source_sha256']}`",'',f"v07 SHA-256：`{modelhash}`",'',
'## 实施结果','',
f"- 原对象 {V['object_count_before']} 个，输出 {V['object_count_after']} 个，未新增或删除场景对象。",
'- 主机身、机翼、机头、机尾、座舱玻璃、电线、楼梯、门体的原始顶点和拓扑均保持不变。',
f"- 仅 52 个经名字与集合核对的圆形对象设置曲面平滑，共 {sum(x['after_smooth_faces'] for x in R['smoothing'])} 个侧壁面；端盖和装甲保持硬边，35°锐边分隔。没有全局平滑、细分或 Weighted Normal。",
f"- 25 个薄片目标重新审查，仅 {len(R['bevels'])} 个仍过大的倒角被缩小；v06 已修复的小倒角保留。保持 2 段、30°角度限制及 Clamp Overlap。",
f"- {len(R['assignments'])} 个材质槽分配变更，完整清单见下文。",
'- 主装甲材质的 11 个用户均已核实为飞机表面，包括 v06 新增机鼻肩部装甲及进气框上的装甲材质槽；因此本次允许在该已核实的材质内部调整节点。',
'- 没有修改通用 carbon black、aged graphite、原 rusted copper、原安全黄、通用 oxblood、玻璃、machined rims 或混凝土地面的节点。',
'- 轮胎采用细微橡胶颗粒，不使用密集裂地纹理；没有添加新的油迹、掉漆片或随机道具。','',
'## 实际材质参数','',
'以下为线性材质数值；粗糙度与颜色范围通过节点连接控制。完整节点、连接、ColorRamp 端点记录在 data/material_changes_v07.json 的 actual_nodes。','']
for name,p in R['materials'].items():
 state='修改已有' if name in A['materials'] else '复制新建'
 lines += ['### '+name+'（'+state+'）','','```json',json.dumps(p,ensure_ascii=False,indent=2),'```','']
lines += ['## 局部锈蚀与黄色分类','',
'- 100 个柱连接件、管夹、门柱安装座使用轻度氧化；37 个已有损坏目标使用局部重度锈蚀。',
'- 遮罩由物体真实局部轴上的端部/接触带产生，局部 AO 强化这些区域，噪声仅用于打散。以原始三角形面积采样校准混合覆盖，轻度目标约 10%、重度约 22%。这些是含平均噪声/AO假设的有效混合覆盖估计，不是逐像素实测锈层面积。',
'- 已查看发动机、近景柱连接件及损坏门导轨检查图。v06 新增喷口隔热片的既有热氧化材质保留，不将它们自动纳入重度破损名单。',
'- 黄色候选通过对象名与 Collection 联合分类：160 个金属结构、32 个地面标线/文字。机械臂、门锁止件和钢缆卡耳已按现有结构核实；轮挡的基材身份不明确，保留原分配。其余 44 个候选含轮挡及不属本轮类别的标签等，均保留。完整决策在 selection_review.json。','',
'## 验证结果','',
f"- 门体最低点：修改前 {V['door_lowest_before']:.7f} m；修改后 {V['door_lowest_after']:.7f} m。",
'- X=-6.5 至 +6.5、Y=-32 至 -20、Z=0 至 7 的门体净空检查无相交。',
'- 所有原对象的世界矩阵、集合、可渲染性、原始网格几何、相机参数、灯光参数、World、AgX、曝光 -0.15 与原场景输出设置验证一致。',
'- 允许范围外的材质分配、平滑或修改器变更：0。原共享材质中仅经用户清单核实的主装甲与轮胎材质发生节点修改。',
f"- {len(V['dimension_changes'])} 个对象的评估边界因获准的薄片倒角修正产生微小变化；最大 {max([x['max_bbox_delta_m'] for x in V['dimension_changes'].values()] or [0])*1000:.3f} mm，原顶点均未移动。详细变化见 validation_v07.json。",
'- 最终对比图前后使用完全相同的相机矩阵、焦距、灯光、AgX、曝光、1600×1000 单幅分辨率、Cycles 64 samples、随机种子 17 与降噪配置，参数 JSON 已逐项比对。',
'- 仅 3 张正式左右对比图，每张 3200×1060（含 60 像素标题条）。第一张包含同角度发动机插图；第三张主画面保留原门口机位，另附原维修区油迹插图。两侧插图也使用相同参数。审查框与尺寸文字在渲染进程中隐藏，不改写工程设置。','',
'## 正式对比图','']
lines += ['- `'+p+'`' for p in outputs]
lines += ['','## 平滑对象及面数','','| 对象 | 原平滑面 | 修改后平滑面 | 总面数 |','|---|---:|---:|---:|']
lines += [f"| {x['object']} | {x['before_smooth_faces']} | {x['after_smooth_faces']} | {x['total_faces']} |" for x in R['smoothing']]
lines += ['','## 倒角实际变化','','| 对象 | 修改前 m | 修改后 m |','|---|---:|---:|']
lines += [f"| {x['object']} | {x['before_width']:.6f} | {x['after_width']:.6f} |" for x in R['bevels']]
lines += ['','## 材质槽分配变化','','| 对象 | 集合 | 槽 | 原材质 | 新材质 |','|---|---|---:|---|---|']
for x in R['assignments']:lines.append('| '+x['object']+' | '+', '.join(x['collections'])+' | '+str(x['slot'])+' | '+x['before'].replace('|','／')+' | '+x['after'].replace('|','／')+' |')
lines += ['','## 原材质节点变化的直接用户','']
for name in ['Aircraft | main oxblood armor','Rubber | cracked tyre']:
 lines += ['- '+name+'：'+', '.join(n for n,o in A['objects'].items() if name in o['materials'])]
lines += ['','## 未执行项目及原因','']+['- '+x for x in R['skipped']]
lines += ['','## 范围说明','','本轮不修复源工程中新的建模或结构问题，不改变 v06 的形体设计。检查覆盖本轮表面修改与原场景保持性，不等同于全场景物理碰撞仿真。还原时重新打开未改写的 v06 即可。']
(B/'reports/material_surface_refinement_v07.md').write_text('\n'.join(lines)+'\n')
(B/'data/delivery_check.json').write_text(json.dumps({'source_sha256':R['source_sha256'],'output_sha256':modelhash,'comparison_parameters_identical':True,'comparisons':outputs},indent=2))
print('DELIVERY_COMPLETE',modelhash)
