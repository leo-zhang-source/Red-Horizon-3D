# P B50登记审读

已全文审render_diagnostic.py、run_preview_supervised.py及实际导入scene_records.py/supervisor_support.py，核SPEC/PLAN/固定三视角、原Cycles CPU20采样/AgX/灯光World保留。snapshot检查完整B38R3，扩展lights/cameras/DOF/image RNA，逐图前对照保护；仅临时相机、scene.camera、75%分辨率和filepath变化，finally恢复/清除且不保存blend，未绑定外部图像/字体/library首停。无根姿态setter或模型修改。

监督单自有组600秒/3GiB、250ms采样，TERM后3秒KILL，630秒journal外层；严格ps解析、异常finally回收、前后输入核对。470项目+2runtime SHA一致（log03），准确外层argv已登记（log04），原Blender内层argv守卫单独通过（log05）。请求及脚本SHA见data/B50_registration_review.json。无运行时改灯/隐藏几何/备用构图重试。

唯一重槽目前空，分配B50执行一次。P只登记未运行Blender。实际渲染时长/保护/图可读性待B产物，C/A实际看图仍待完成；任何实际失败先留日志，不自动重跑或修模。B48/B49继续代码准备，实际任务等待槽释放。
