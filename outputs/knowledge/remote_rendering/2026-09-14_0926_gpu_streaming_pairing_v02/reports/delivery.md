# Moonlight 配对与串流验证 v02：交付说明

批次：`outputs/knowledge/remote_rendering/2026-09-14_0926_gpu_streaming_pairing_v02/`
来源批次：`2026-09-14_0859_gpu_streaming_setup_v01`（安装与 GPU 渲染验证，当时的状态是“等用户配对”）
日期：2026-09-14（洛杉矶时间；服务器是 2026-09-15 凌晨）

**本批次没有改动任何游戏文件。** 改动集中在 GPU 服务器上的 Sunshine 配置和项目工具 `tools/gpu_remote.py`。

## 结论

| 项目 | 状态 | 依据 |
|---|---|---|
| 在 Mac 上设置 Sunshine 账号 | 已修复并完成 | 最初被 CSRF 保护拦截。加上 `csrf_allowed_origins = https://192.168.2.156:47990` 后，00:27:12 日志显示 “New credentials have been created” |
| Moonlight 配对 | 已修复并完成 | 配对后一直被拒，原因是同一张客户端证书重复配对（见下）。清理后用户重新配对，结果是 1 条配对、0 次拒绝（`logs/check_pairings_r2.log`） |
| Mac 用 Moonlight 串流游玩 Red Horizon | **已验证（用户实际使用）** | Sunshine 日志和服务器上的游戏日志：F6 02:23、F5 02:26、F5 02:29–02:31 都是从 Moonlight 启动的，用的是 RTX 5080（`logs/box_game_logs/`） |
| 串流延迟和手感 | 未测量 | 用户玩过，但没有做延迟统计 |
| 手柄 | 不可用 | Sunshine 日志：没有 libvirtualhid，也没装 ViGEmBus，所以只能用键盘鼠标 |
| 截图和启动时不在用户桌面弹终端 | 已修复（截图已验证） | 修复后的截图里没有终端窗口 |
| Moonlight 里的 Red Horizon 入口改为无窗口启动 | 已写入，**要等 Sunshine 下次重启才生效**，还没实测 | `logs/setup_r3.log`：检测到有客户端连着，所以没有重启 |

## 问题与处理

### 1. 从 Mac 设置 Sunshine 账号时 CSRF 报错
Sunshine 2026.906 默认只信任 localhost 来源，Mac 用局域网地址打开网页会被拦下（日志里写着 “CSRF protection blocked request from origin: https://192.168.2.156:47990”）。处理：`sunshine.conf` 只加了这一个来源，改前已备份（原文件是空的）。见 `logs/allow_lan_origin_r1.log`。

### 2. 配对“成功”后 Moonlight 仍然一直被拒（ERROR_LOG `255ebdf184f9`）
- 现象：日志每隔约 7 秒报一次 “SSL Verification error :: Client certificate identity is not enabled”。
- 证据（`logs/pairing_diagnosis_r1.txt`）：`named_devices` 里有 3 条，都叫 “gpu”，证书指纹都是 `74cab3a8…`，也就是 Moonlight 的同一张客户端证书；而且都是 enabled=true。
- 根因：上游 `is_client_enabled()` 在遍历时第二次匹配到同一张证书就返回 false，所以同一证书重复配对后，这台客户端就一直是“未启用”。上游 issue [#5696](https://github.com/LizardByte/Sunshine/issues/5696) 仍未关闭。
- 为什么会重复：设账号前 `sunshine_state.json` 不存在，每次重启都会生成新的 uniqueid。Moonlight 于是留下一条旧 uuid 的“已配对”主机和一条新 uuid 的“未配对”主机，用户就又配了一次。网页端的配对结果回报在这个版本里也不可靠（#5680），所以更容易重试。
- 处理：停服务、备份 state，只删掉 `named_devices`（账号和 uniqueid 保持不变），然后启动（`logs/clear_pairings_r1.log`）。用户删掉 Moonlight 里的两条旧主机后只配对一次，结果 1 条、0 次拒绝。
- 以后注意：这个版本里**不要重复配对**。网页报错时先查 state，不要急着再提交 PIN。

### 3. 计划任务里的 powershell 会在用户桌面弹出终端
Windows 11 默认终端是 Windows Terminal，它不认 `-WindowStyle Hidden`。之前每次 `launch` 和 `capture` 都会在用户桌面（也就是 Moonlight 画面里）弹出终端，还会被截进图里。处理：`gpu_remote.py` 的启动、截图和 Sunshine 入口都改成 `conhost.exe --headless powershell.exe …`；`setup` 检测到有客户端连着时不再重启 Sunshine（输出 NOTE 行）。

### 4. F5 按 R 重来时报 `current_scene is null`（ERROR_LOG `ae75048a0b80`，待核实）
这是用户串流游玩时的日志里发现的，是游戏本身的问题，和串流无关。唯一的调用点是 `场景/机库开场3D/hangar_intro_3d.gd:196-198`，已经过滤了 echo。本批次只登记，没改代码，需要复现后再定。

## GPU 服务器上的改动（都有备份）

| 文件 | 改动 | 备份 |
|---|---|---|
| `C:\Program Files\Sunshine\config\sunshine.conf` | 加了 `csrf_allowed_origins` | `sunshine.conf.bak_20260915_002634` |
| `…\config\sunshine_state.json` | 删掉重复的 `named_devices`（之后用户重新配对，写回 1 条） | `sunshine_state.json.bak_20260915_004441` |
| `…\config\apps.json` | Red Horizon 两个入口改用 headless conhost 启动 | 每次写入前都自动备份为 `apps.json.bak_<时间>` |

`apps.json` 里另有一个不属于本项目的入口，`gpu_remote.py setup` 只改名字以 “Red Horizon” 开头的入口，其他入口会原样保留。

## 验证记录

| 步骤 | 日志 | 结果 |
|---|---|---|
| CSRF 来源放行 | `logs/allow_lan_origin_r1.log` | 配置写入，服务重启，Mac 能访问网页（HTTP 307） |
| 重启 A/B | `logs/restart_ab_r1.log` | 看不出结论：重启前 Moonlight 已经停止轮询 |
| 清理重复配对 | `logs/clear_pairings_r1.log` | 3 条（1 张证书）已清空，uniqueid 不变，账号保留 |
| 清理后核对 | `logs/check_pairings_r1.log` | 0 条，0 次拒绝 |
| 用户重新配对后核对 | `logs/check_pairings_r2.log` | **1 条（证书 `74cab3a8…`）、0 次拒绝** |
| 串流游玩留下的游戏日志 | `logs/box_game_logs/` | F6、F5 都正常渲染；有一局 F5 出现了问题 4 的报错 |
| setup r3 | `logs/setup_r3.log` | 新入口已写入；检测到客户端连着，没有重启 |

## 未验证 / 待办

- Red Horizon 的无窗口入口要等 Sunshine 重启后在 Moonlight 里实测。
- 串流延迟和帧率还没做统计（Moonlight 按 Ctrl+Option+Shift+S 可以显示）。
- 要不要用手柄，需要用户决定是否安装 ViGEmBus 驱动。
- F5 按 R 的报错需要复现。
