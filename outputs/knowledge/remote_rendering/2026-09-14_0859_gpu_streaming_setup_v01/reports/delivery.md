# GPU 服务器远程运行与串流 v01：交付说明

批次：`outputs/knowledge/remote_rendering/2026-09-14_0859_gpu_streaming_setup_v01/`
日期：2026-09-14（洛杉矶时间）
目标（用户原话）：“后面的游戏能不能在 gpu 上运行渲染，然后在我本地来看。”

**本批次没有改动任何游戏文件。** 新增了项目工具 `tools/gpu_remote.py`；GPU 服务器上装了软件；Mac 上装了 Moonlight。

## 结论

| 项目 | 状态 | 依据 |
|---|---|---|
| Mac → GPU 服务器免密 SSH（`ssh gpu`） | 已验证 | `~/.ssh/config` 别名，BatchMode 登录成功 |
| GPU 服务器上的工程与 Mac 完全一致 | 已验证 | `data/verify_hashes_r1.json`：310/310 个文件 SHA-256 相同，没有缺失、改动或多余 |
| 工程在 GPU 服务器导入无报错 | 已验证 | `logs/sync_r1.log`：import 退出码 0，0 条错误/警告 |
| 游戏在 GPU 服务器的**桌面会话**里运行，用的是 RTX 5080 | 已验证 | `logs/launch_f5_r1.log`、`launch_f6_r1.log`：会话 1，`Vulkan 1.4.325 - Forward+ - NVIDIA GeForce RTX 5080` |
| GPU 渲染出的画面正确（F5 机库、F6 弹幕测试场） | 已验证（目视＋像素测量） | `renders/preview/movie_f5_r1/`、`movie_f6_r1/`，见下文 |
| Sunshine 串流服务运行，并识别出硬件编码器 | 已验证 | 服务 Running、开机自启；日志找到 NVENC H.264/HEVC/AV1 |
| Moonlight 列表里的“Red Horizon 3D”入口 | 已写入，**未实测** | `logs/setup_r2.log`；实测需要先配对 |
| **Mac 上用 Moonlight 看到、玩到游戏** | **未验证** | 需要用户先设 Sunshine 账号、配对、解锁 Windows（见“需要用户做的事”） |
| 串流延迟和手感 | **未验证** | 只有网络测量（下文），没有实际试玩 |

## 装了什么

| 位置 | 内容 | 校验 |
|---|---|---|
| GPU 服务器 `C:\Users\zxzok\RedHorizon\godot\` | Godot 4.6.3 官方 Windows 版（与 Mac 的 4.6.3.stable.official.7d41c59c4 一致） | 官方 SHA512-SUMS 相符；zip 79,844,616 字节 |
| GPU 服务器 `C:\Users\zxzok\RedHorizon\godot_project\` | 工程镜像（不含 `.godot` 缓存，缓存由服务器自己导入生成） | `data/sync_manifest_r1.json` 记录了每个文件的 SHA-256 |
| GPU 服务器 | Sunshine 2026.906.222525（winget 安装，LizardByte） | winget 验证了安装包哈希；装了防火墙入站规则 |
| GPU 服务器 `C:\Users\zxzok\RedHorizon\launch.ps1`、`capture.ps1` | 由 `gpu_remote.py setup` 生成的启动和截图脚本 | — |
| GPU 服务器 Sunshine `apps.json` | 新增 “Red Horizon 3D (F5 Hangar)”“Red Horizon 3D (F6 Combat Test)” 两个入口 | 修改前已备份为 `apps.json.bak_<时间>` |
| Mac `/Applications/Moonlight.app` | Moonlight 6.1.0（brew cask） | — |
| 项目 `tools/gpu_remote.py` | 同步、启动、截图、停止、状态、执行远程脚本 | 从 `__file__` 向上找 `AGENTS.md` 定位根目录 |

## 需要用户做的事（涉及密码，Claude 不能代劳）

1. **设 Sunshine 管理员账号**：在 Mac 浏览器打开 `https://192.168.2.156:47990`，浏览器会提示证书不受信任（Sunshine 用的是自签名证书），选择继续访问，然后设一个用户名和密码。
2. **配对**：打开 Moonlight，点列表里的 `DESKTOP-ASELEMC`（没出现就点右上角“+”，输入 `192.168.2.156`）。Moonlight 会显示 4 位 PIN，把它填到 Sunshine 网页的 PIN 页面。
3. **解锁 Windows**：GPU 服务器平时处于锁屏。串流连上后先看到锁屏，在 Moonlight 里用键盘输入 Windows 密码解锁即可。
4. 然后在 Moonlight 里点 “Red Horizon 3D (F5 Hangar)” 或 “(F6 Combat Test)”，游戏会在服务器上全屏启动，画面传到 Mac。

建议的 Moonlight 设置：分辨率 1440p 或原生、60 FPS、码率 40–60 Mbps。常用快捷键：退出串流 Ctrl+Option+Shift+Q，显示延迟统计 Ctrl+Option+Shift+S。

可选：锁屏是 Windows 的安全设置，要不要关闭自动锁屏由用户决定，Claude 不改。

## 日常用法（Claude 侧）

```sh
# 在 Red Horizon 3D 根目录；验证命令按 AGENTS.md 经 project_journal 留档
python3 tools/project_journal.py run --log <批次>/logs/sync.log -- python3 tools/gpu_remote.py sync --manifest <批次>/data/sync_manifest.json
python3 tools/project_journal.py run --log <批次>/logs/launch.log -- python3 tools/gpu_remote.py launch f5     # 或 f6、res://…
python3 tools/project_journal.py run --log <批次>/logs/capture.log -- python3 tools/gpu_remote.py capture <批次>/renders/preview/x.png
python3 tools/gpu_remote.py stop
python3 tools/gpu_remote.py status
```

锁屏时 `capture` 会直接报 “Windows session is locked”。这种情况要看画面，就用 Godot Movie Maker 在服务器上逐帧渲染（`scripts/movie_runner.ps1` 的写法），锁屏时照常出帧。

## 验证记录

| 步骤 | 日志 | 结果 |
|---|---|---|
| 首次启动测试 r0 | `logs/launch_r0_console.txt` | **失败**：计划任务身份写成 `WORKGROUP\zxzok`，注册失败，报错被输出过滤吞掉（ERROR_LOG `cedb14b11175`） |
| setup r1 | `logs/setup_r1.log` | 启动/截图脚本写入；Sunshine 入口加好，服务重启正常 |
| sync r1 | `logs/sync_r1.log` | 310 个文件，87MB，上传 7.6 秒；robocopy 返回 3（删掉了服务器上多出的文件）；导入 4 秒，没有报错 |
| 哈希核对 | `logs/verify_hashes_r1.log` | 310/310 一致 |
| F5/F6 桌面截图 r1、r2 | `logs/capture_*`、`renders/preview/f5_desktop_r1.png` 等 | **拍到的是锁屏照片，不是游戏**（ERROR_LOG `799574ce40df`）。这几张 PNG 留作失败证据 |
| 窗口探针 r2 | `logs/probe_f5_r2a_before_capture.log` | 前台窗口是 LockApp；游戏窗口可见、没有最小化、铺满全屏，只是被锁屏盖住 |
| 锁屏检测 r3 | `logs/capture_lockcheck_r3.log` | 按预期拒绝截图并报锁屏（自动登记的两条已由 `046309d6b9f0` 说明） |
| 窗口模式 r3 | `logs/cmdline_f5w_r3.log` | `--windowed --resolution 1600x900` 确实传给了 Godot，但窗口仍是无边框全屏；原因未查明，串流用全屏所以不影响 |
| Movie Maker F5 | `logs/movie_f5_r1.log` | 90 帧 1280×720，RTX 5080，31 秒。机库、舷梯、ARES-07、中文提示都正常。第 0 帧和第 45 帧差 31.6%（门外光线变化），第 45 帧和第 89 帧相同（没人操作，静止） |
| Movie Maker F6 | `logs/movie_f6_r1.log` | 90 帧 1280×720，9 秒。战机、网格地面、岩柱、HUD、开始说明框都正常。第 0 帧有 37.8% 接近纯黑（首帧还没画完），之后正常 |

## 网络（Mac 走 Wi-Fi 5GHz）

- GPU 服务器 → Mac：161 Mbit/s（串流画面走这个方向，1440p60 大约需要 30–50）
- Mac → GPU 服务器：41–77 Mbit/s（同步工程走这个方向）
- ping：中位数 11ms，p90 51ms，最高 94ms，14% 超过 30ms。所以 Wi-Fi 下偶尔会卡一下；Mac 接网线会稳得多

## 已知差异与未解决

- 机库外墙的“07”大字用 Mac 系统字体（DIN Condensed / Avenir Next Condensed），Windows 上没有，会退回别的字体。本批次**没有目视核对**，工程里也没有打包字体文件。
- `--windowed` 在 GPU 服务器上不生效（见上）。
- Movie Maker 的输出分辨率固定为 1280×720（工程视口尺寸），`--resolution` 没有效果。
- Moonlight 串流端到端体验、延迟和手感都未验证，要等用户配对、解锁后试玩。

## 经验

1. 已锁定的 Windows 会话在 `query user` 里仍显示 Active；锁屏照片的像素统计又和正常画面差不多，所以“进程在跑 + 截图不黑”不能说明画面可见。要查前台窗口，并亲眼看图。
2. PowerShell 的错误走 stderr 的 CLIXML。把 CLIXML 整行过滤掉，会连报错一起吞掉；要把里面的 `<S S="Error">` 解码出来。
3. SSH 进程在没有桌面的会话 0；要开窗口得走 `-LogonType Interactive` 的计划任务，身份用 `whoami` 的结果，不能用 `$env:USERDOMAIN`（它在 SSH 里是 WORKGROUP）。
4. 桌面被锁、截不到图时，Godot Movie Maker 仍能拿到 GPU 真实渲染的帧。
