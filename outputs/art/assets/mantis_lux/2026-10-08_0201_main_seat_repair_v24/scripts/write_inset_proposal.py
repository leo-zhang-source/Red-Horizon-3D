from pathlib import Path
import json,math,hashlib
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').exists());RUN=Path(__file__).resolve().parent.parent
factor=32*math.sin(math.tau/64);ring= factor*(20**2-9**2);inner=factor*(18**2-9**2);insert=factor*(20**2-18**2)
p={'status':'PROPOSAL_ONLY_NOT_AUTHORIZED_NO_CORRECTION2','input_candidate_sha256':'fded2c7295acfe6b67723269365182b27255028e0e3f0d3a0785e71d24c3d2f6','one_mutable_object':'B14.laser.bearing','unchanged_visible_insert':'B14.laser.bearing_inlay','bearing_cross_section_r_z':[[9,77.3],[20,77.3],[20,79.3],[18,79.3],[18,79.5],[9,79.5]],'segments':64,'construction':'Closed L-section annulus; subtract only radial18..20/Z79.3..79.5 socket from titanium bearing, retain existing bronze insert exact bytes/local geometry and existing world transforms. Reuse actual insert boundary positions for mating surfaces where numeric float alignment matters.','visible_exterior':'titanium r20 wall Z77.3..79.3 meets unchanged bronze r20 wall Z79.3..79.5 at edge; top titanium r9..18 meets unchanged bronze r18..20 at edge. No duplicated external surface.','intentional_internal_mating_regions':['insert bottom Z79.3,r18..20 to socket floor','insert inner wall r18,Z79.3..79.5 to socket wall'],'contact_graph_change':{'previous_direct_bearing_to_frame_area_m2':ring,'new_titanium_bearing_to_frame_m2':inner,'new_bronze_insert_to_frame_m2':insert,'sum_must_preserve_m2':inner+insert,'new_insert_to_bearing_floor_m2':insert,'interpretation':'No lost support area; material-separated complementary load path must be explicitly approved in updated P contract/check graph. Original1000.559 direct bearing check cannot be silently rewritten.'},'preservation':['original3mounts/3roots/9 optical pieces/1913 non-targets','seat,foundation,frame,U arms and all poses','bronze shader and exact visible outer insert dimensions','total occupied external bearing+insert envelope/union volume'],'new_checks_needed':['actual mesh closed/oriented/positive volume/manifold/no self-intersection','independent AABB+high precision exterior coplanar area zero, with internal contacts classified by exact stated regions','exact complementary frame contact areas each1% plus total1% and substrate floor matching','non-target/protected geometry exact, static and motion regressions in affected bearing interfaces','original-light7views show retained bronze appearance without shimmer risk'],'not_proved':['stress/load capacity','actual repaired mesh','actual exterior0overlap until built/reopened','visual approval']}
(RUN/'data/inset_repair_proposal.json').write_text(json.dumps(p,indent=2));(RUN/'reports/INSET_REPAIR_PROPOSAL.md').write_text(f'''# 最小自身支承修复提案：轴承真槽口，镶边不动

**仅建议，未获correction2实施授权。** 输入固定correction1 SHA {p['input_candidate_sha256']}；本轮不运行修模。

唯一修改对象B14.laser.bearing。把其截面做成闭合L形：r/Z点(9,77.3)→(20,77.3)→(20,79.3)→(18,79.3)→(18,79.5)→(9,79.5)，64段。恰好去掉r18..20、Z79.3..79.5的重合槽体；原B14.laser.bearing_inlay的几何/位置/铜色材质保持。配合边界应参考实际镶边顶点，防止各自圆整产生新缝。

外壁：钛轴承r20从Z77.3到79.3，铜镶边r20从79.3到79.5，只在边界相接。顶部：钛r9..18与铜r18..20在Z79.5互补，消除外表面重复。内部镶边底面Z79.3/r18..20和内壁r18/Z79.3..79.5保留真实实体配合面，明确只允许这些隐藏接触，不整对象豁免。

铜色外观、总外包络、合并占据体积、回转轴/限位/原3挂点、固定座/frame/U架/九炮体及1913非目标不动。不是隐藏/缩小/取消镶边。

需要P明确更新承力图：原bearing单件到frame面积{ring:.9f}m²，修复后分成钛{inner:.9f}＋铜{insert:.9f}={inner+insert:.9f}m²。新增铜→钛槽底{insert:.9f}m²，确保原总承力面积无损。每片和总和仍按1%检查；不能悄悄把原单件面积检查改小来过关。

若P另行派工，重开检查闭合/定向/正体积/自交；独立AABB高精度核外壁与顶面重复面积为0，内部配合仅允许上述范围；实际互补承力面、受保护项和相关运动回归，原灯图与铜色可读性复验。此处未证明修复已成功、强度或视觉已通过。
''');print(json.dumps(p['contact_graph_change'],indent=2))
