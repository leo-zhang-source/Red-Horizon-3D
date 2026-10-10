# P31/B50 三视角原灯光诊断规格

B_WEAPONS 按 P31_MAIN_VISUAL_DIAGNOSTIC，仅打开 B38 correction2 候选 fdd7299b…，不保存场景。原形体、25 owned/1913保护对象、材质、灯光、World、色彩、曝光、可见性及已有相机均保留。无姿态setter，中立图不构成动作证据。v09概念已实际打开；对照重点为低宽座、短厚臂、原九体层次及尾部真实悬臂开口。

原 Cycles CPU / 20 samples / 原降噪及bounces沿用，只把1600×1100的resolution_percentage改75，输出1200×825 PNG。原AgX/曝光0/World及全部照明不改。单次Blender进程，三张图按main_side→low_aft→context串行；总上限600秒、进程组3GiB、250ms RSS采样，journal外层630秒。预计30–240秒，尚未实测渲染耗时；已验证环境为Blender5.2.1 LTS、macOS27.0.1 arm64，实际硬件与runtime SHA由准备和执行记录。

临时相机对象/数据唯一ID `B50_DIAGNOSTIC_CAMERA`，正交，clip_start2/clip_end15000，不加相机灯。main_side：位置(600,-780,125)，瞄准(0,-780,125)，ortho_scale320；完整侧面覆盖炮体/连接/固定座和原舰尾边。low_aft：位置(210,-1080,120)，瞄准(0,-790,104)，ortho_scale310，低尾侧展示环底空气与承托；禁止为露开口隐藏邻件。context直接选择原相机V06_stern，原矩阵/镜头不改，整舰及入口作为上下文。构图未预跑；可读性最终以实际看图为准。

只允许临时相机创建/变换/镜头、scene.camera选择、render.resolution_percentage及filepath三个预览控制；结束finally恢复原相机/设置，删除本轮新建临时相机对象和数据（不涉及文件删除），不调用任何save。打开后完整snapshot须等于B38 R3；另扩展所有原灯/相机RNA与DOF，原材质/World节点、对象mesh和呈现前后对照。临时相机存在阶段也要将原对象与材质/灯/World核为相同。

如果存在未绑定的外链library/未打包图像/外部字体，停止并记录路径，不联网补依赖或直接继续渲染。PNG文件存在才登记SHA/实际相机矩阵/耗时。超时/异常只保留已有图和日志，不自动重试。三图图注统一“冻结候选诊断，非验收；连续与内部实体检查未完成”，在预览索引及逐图记录呈现。完成后B实际打开三图并写发现，P转C/A独审；不能据图或保护通过提升模型验收。
