# B46 全3D机器角色与累计账本

本表定义记录而非生成记录。每条均有原输入path/SHA/JSON Pointer、derived_from、surface_role、reference_parameter_domain、reference_S、candidate_G、K_star_mapping、K_sim_mapping、whole_domain_partition_id、whole_boundary_ids、geometry_error_id、storage_error_id、topology_or_attachment_id、status。没有实际数据时保持definition_only，不能用0填误差。

## 角色绑定

| B46 ID模式 / surface_role | B40/B44对应类别 | 完整参考及参数 | 共同表示和分支 |
|---|---|---|---|
| bridge.orig.i.lower / original_bridge_lower | references.bridge_bottom；frozen_bridge_reference | U_i上S_i^-=(A_i,b_i)，原T_i域/1840原底点全保留 | G^-=(P,h)；外壳底或原足上内部接口，按冻结邻接整域分类 |
| bridge.orig.i.upper / original_bridge_upper | references.bridge_top | 同U_i、同derived_from，S_i^+=S_i^-+3e_z | G^+=G^-+3e_z；真实外壳上面，独立全域/全边误差 |
| bridge.completion.c.lower / completion_bridge_lower | 新completion_targets.lower | Q_c上(x,W(x))，绑定W/h/P来源及新增域 | 与全L共同G同一物理atlas；不得重算进原T_i覆盖 |
| bridge.completion.c.upper / completion_bridge_upper | 新completion_targets.upper | 同Q_c/derived_from，S_lower+3e_z | G_upper=G_lower+3e_z；独立上面证书 |
| bridge.side.side.j.lower_curve / side_lower_curve | protected_boundary + side_reference_correspondence | s∈[0,1]，原C_j(s)，18条全长及全部闭端点 | 规范化q_j→R侧→G_j；原正向与物理半边正向分别列 |
| bridge.side.side.j.upper_curve / side_upper_curve | protected_boundary / bridge top perimeter | 原C_j(s)+3e_z，独立derived_from | 同一q_j、G_j+3e_z；不得只沿下沿验收 |
| bridge.side.side.j.vertical / bridge_vertical_band | plate_side/bridge side；新增可判角色分支 | (s,v)∈[0,1]²，C_j(s)+3v e_z；18整带、段接点/上下沿全保留 | G_j(s)+3v e_z；依原D/L两侧占有为exterior_vertical_side或internal_bridge_plate，整带正域必须有像 |
| plate.part.k.lower / original_plate_lower | plate_declared派生lower，原87片低面规则 | 原XY域(x,A_k(x)+1/4)，桥优先区另记覆盖角色 | 桥外非接口沿旧候选规则，L接口取W但原参考不改；全部移动仍入20µm |
| plate.part.k.upper / original_plate_upper | plate_declared派生upper | 同derived_from及域(x,A_k+13/4) | 与其理想下基准整域+3，桥接口取W+3，完整上面独立核 |
| plate.part.edge.vertical / plate_exterior_vertical | plate_side | 原外轮廓完整边s及v∈[0,1]，旧下曲线+3v e_z | 真实外壳侧面；有限面进入3D源/相交，不是只验XY投影 |
| interface.bridge_plate.segment / internal_bridge_plate | B40内部接口分支的明确扩展 | 同一批准L界两侧的全部旧桥/18带/板参考，正面积竖向带+上下整边 | 不生成两张重叠内壁；真实实体两侧归属、共同边、完整面积/承力连续账本 |
| foot.f.sole / foot_sole | foot_sole / whole_sole | 完整foot polygon，原plane+1/200 | 外壳底；全点原参考误差及实际0..1/50间隙、最小3D距离分别核 |
| foot.f.upper / foot_upper_attachment | foot_upper / internal_attachment | 完整foot polygon，原plane+1/4 | 内部正域，独立attachment_triangles/mappings与真实边界基础，不占exterior finite face |
| foot.f.edge.wall / foot_wall | foot_side | 完整足环s与v∈[0,1]，原sole曲线+(49/200)v e_z | 外壳足壁，连接sole/upper整环；原源/3D交全核 |
| interface.plate_foot.f / plate_foot_attachment | attachment_topology / plate lower cutout | 全foot upper域、原板低面参考和有序切口/足壁环 | 同一K的内部承力连通，不能只验足中心或生成重复盖面 |

每个原i必须恰有一lower与一upper derived记录，不能自由文本合并；每个新c也一样。18×3角色为同18来源的不同检查域，不能把角色数当新增18条原边。全部12足必须各列sole/upper/whole wall/attachment，4/4/2/2归属来自冻结输入而非候选。

## 面域、接口域和体积

外壳分支进入finite_faces/proof_triangles/mappings/face_uv partitions、完整半边/link/组件与全3D配对。内部正域进入attachment_triangles/attachment_mappings及volume_side_occupancy，不占finite_faces；两分支都是完整正域，不允许省略内部面积。

bridge_vertical_band按原D/L邻接与角色切分，不假定全部是外侧壁。处于同板体内部的L连接带必须和桥/板上下表面组成连续实体内部截面；不允许用另造闭合桥壳来证明桥和板各自无洞。若某段确是原物理外轮廓，则该正带是外壳并采用相应外向半边。角色无法从原边界唯一决定时停止，不读候选K的结果来补授权。

预期M沿原四组件/root1+inner3、原脚连通和桥同体规则，绑定冻结派生规范。候选必须全域连续、非自交、闭合、正体积、组件无嵌套/穿透，内部连接的物理两侧属于期待实体。内部虚拟分片用实际外壳边界存储节点的非负仿射组合，不虚构额外已存储顶点；需证其正像、面积无漏与位于正确实体体积内。每个虚拟节点列actual_storage_basis_ids和weights，不能凭作者一句“内部接口”跳过。

## 单一误差账本

对所有角色使用同一reference parameter和同一K对应：

- 原S_r保持原值，G_r选择规则按A2048范围修改，K*_r可以是G的有限近似。
- 记录完整三维多项式D_r=K*_r−S_r。每个分域提供Bernstein控制向量、有理范数上界；最大值为E_geom≤1/50000m。G−S与K*−G同时披露，若仅有分段上界，二者相加才是可用总界。
- 存储E64/E32来自真实拟存V*→64→32位值；所有面/边/内部虚拟域用同一存储基础传播，不各自焊接。E64+E32≤1/12500m，E_geom+E64+E32≤1/10000m。
- 未测Eeval必须null；actual_total/evaluated/reopened为unverified。名义3m不能变成新增容差预算。

上下表面须提供完整配对域以及S_upper−S_lower=G_upper−G_lower=K*_upper−K*_lower=3e_z的系数恒等证明；foot upper−sole为49/200 e_z，单独角色不混。实际K_sim的上下向量残差另按全部配对域计算，不能只验点数或默认精确3m。量化引起的残差可由两侧已证存储误差推导，不能替代原参考全点界、正体积或接触检查。

物理间隙g_z及3D相交用K_sim重新核，不使用S/G在源之上推断。完整原3863三角含竖向线/点投影；上/下/侧/桥/足同一实际几何，所有非邻面对、组件包含、全足底与整顶连接参与。0..0.02承载与+.005目标、+.25板/足接口、3m名义层厚分别记录，不能互相抵账。
