#!/usr/bin/env python3
"""Run Red Horizon 3D on the LAN GPU box (ssh alias `gpu`, Windows 11 + RTX 5080).

Subcommands:
  setup                      write launcher/capture scripts on the box, add Sunshine app entries
  sync [--manifest F]        mirror godot_project/ (minus .godot) to the box, then re-import
  launch [f5|f6|res://..]    start the game on the box's desktop (console session)
  capture OUT.png            screenshot the box's desktop and copy it here
  stop                       close games started by this tool or by Sunshine
  status                     running games, GPU load, Sunshine service, latest game log
  ps SCRIPT.ps1              run a PowerShell file on the box with the standard prelude

Why the scheduled-task detour: processes started over ssh live in session 0, which has
no desktop, so the game is launched through an interactive scheduled task that runs in
the logged-in user's session. Moonlight/Sunshine streams that desktop back to the Mac.
Remote failures are printed as `ERROR:` lines so tools/project_journal.py picks them up.
"""
from pathlib import Path
import argparse, base64, hashlib, html, json, os, re, subprocess, sys, tarfile, tempfile, time, unicodedata

ROOT = next(p for p in Path(__file__).resolve().parents if (p / 'AGENTS.md').exists())
PROJECT = ROOT / 'godot_project'
HOST = os.environ.get('RH_GPU_HOST', 'gpu')
GODOT_EXE = r'godot\Godot_v4.6.3-stable_win64.exe'
GODOT_CONSOLE = r'godot\Godot_v4.6.3-stable_win64_console.exe'
SCENES = {'f5': '', 'f6': 'res://场景/正面弹幕测试/frontal_combat_test.tscn'}
SKIP_DIRS = {'.godot', '__pycache__'}
SKIP_FILES = {'.DS_Store'}
SSH_NOISE = ('post-quantum', 'store now, decrypt later', 'may need to be upgraded', 'openssh.com/pq.html')

PRELUDE = r'''
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ProgressPreference = 'SilentlyContinue'
$ErrorActionPreference = 'Stop'
trap { Write-Output ("ERROR: " + $_.Exception.Message + " (remote line " + $_.InvocationInfo.ScriptLineNumber + ")"); exit 1 }
$R = Join-Path $env:USERPROFILE 'RedHorizon'
# Native tools write progress to stderr; with Stop that would abort the script.
function Native([scriptblock]$Block) {
  $old = $ErrorActionPreference; $ErrorActionPreference = 'Continue'
  try { & $Block 2>&1 | ForEach-Object { "$_" -replace '\x1b\[[0-9;]*m', '' } } finally { $ErrorActionPreference = $old }
}
function OurGames { Get-CimInstance Win32_Process -Filter "Name like 'Godot%'" | Where-Object { $_.CommandLine -match 'RedHorizon\\runs' } }
'''


def _stderr_lines(err):
    for line in err.splitlines():
        if any(s in line for s in SSH_NOISE) or line.startswith('#< CLIXML'):
            continue
        if line.startswith('<Objs'):
            # PowerShell serialises stderr as CLIXML; keep only real errors, drop progress records.
            for m in re.finditer(r'<S S="Error">(.*?)</S>', line):
                text = html.unescape(m.group(1)).replace('_x000D__x000A_', ' ').strip()
                if text:
                    yield 'ERROR: ' + text
            continue
        yield line


def run_ps(script, timeout=600):
    body = PRELUDE + script
    encoded = base64.b64encode(body.encode('utf-16-le')).decode()
    if len(encoded) < 24000:
        remote = f'powershell -NoProfile -NonInteractive -EncodedCommand {encoded}'
        cleanup = None
    else:
        # Too long for a command line: ship the script as a file (BOM so PowerShell 5.1 reads UTF-8).
        name = 'rh_tmp_' + hashlib.sha1(body.encode()).hexdigest()[:10] + '.ps1'
        with tempfile.NamedTemporaryFile('w', encoding='utf-8-sig', suffix='.ps1', delete=False) as f:
            f.write(body)
        scp(f.name, name)
        os.unlink(f.name)
        remote = f'powershell -NoProfile -NonInteractive -ExecutionPolicy Bypass -File {name}'
        cleanup = name
    try:
        p = subprocess.run(['ssh', '-o', 'BatchMode=yes', HOST, remote], capture_output=True,
                           text=True, encoding='utf-8', errors='replace', timeout=timeout)
    except subprocess.TimeoutExpired:
        print(f'ERROR: remote PowerShell timed out after {timeout}s')
        return 124
    finally:
        if cleanup:
            subprocess.run(['ssh', '-o', 'BatchMode=yes', HOST, f'Remove-Item {cleanup}'], capture_output=True)
    sys.stdout.write(p.stdout)
    for line in _stderr_lines(p.stderr):
        print(line)
    sys.stdout.flush()
    return p.returncode


def scp(src, dst, pull=False):
    args = ['scp', '-q', '-o', 'BatchMode=yes', f'{HOST}:{src}', str(dst)] if pull else \
           ['scp', '-q', '-o', 'BatchMode=yes', str(src), f'{HOST}:{dst}']
    p = subprocess.run(args, capture_output=True, text=True)
    for line in _stderr_lines(p.stderr):
        print(line)
    if p.returncode:
        print(f'ERROR: scp failed ({p.returncode}): {src} -> {dst}')
    return p.returncode


def ps_quote(s):
    return "'" + s.replace("'", "''") + "'"


def cmd_setup(args):
    scene_map = '; '.join(f'{k} = {ps_quote(v)}' for k, v in SCENES.items())
    launcher = r'''param([string]$Scene = 'f5', [switch]$Windowed)
$R = Split-Path -Parent $MyInvocation.MyCommand.Path
$godot = Join-Path $R '%GODOT%'
$proj = Join-Path $R 'godot_project'
$scenes = @{ %SCENES% }
$target = if ($scenes.ContainsKey($Scene)) { $scenes[$Scene] } else { $Scene }
New-Item -ItemType Directory -Force (Join-Path $R 'runs') | Out-Null
$log = Join-Path $R ('runs\game_{0:yyyyMMdd_HHmmss}_{1}.log' -f (Get-Date), ($Scene -replace '[^A-Za-z0-9]', '_'))
$a = @('--path', ('"' + $proj + '"'), '--log-file', ('"' + $log + '"'))
if ($Windowed) { $a += @('--windowed', '--resolution', '1600x900') }
if ($target) { $a += ('"' + $target + '"') }
Start-Process -FilePath $godot -ArgumentList ($a -join ' ') -WorkingDirectory $proj -Wait
'''.replace('%GODOT%', GODOT_EXE).replace('%SCENES%', scene_map)
    capture = r'''param([string]$Out)
try {
  Add-Type -AssemblyName System.Windows.Forms, System.Drawing
  Add-Type -Namespace RH -Name U32 -MemberDefinition @"
[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
[DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
"@
  [RH.U32]::SetProcessDPIAware() | Out-Null
  # A locked session still reports Active, and the lock screen photo looks like a valid render.
  $fgPid = [uint32]0
  [RH.U32]::GetWindowThreadProcessId([RH.U32]::GetForegroundWindow(), [ref]$fgPid) | Out-Null
  $fg = (Get-Process -Id $fgPid -ErrorAction SilentlyContinue).ProcessName
  if ($fg -in 'LockApp', 'LogonUI') { throw "Windows session is locked (foreground: $fg); unlock it at the machine or through Moonlight" }
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp)
  $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
  $bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
} catch { Set-Content -Path ($Out + '.err') -Value $_.Exception.Message }
'''
    script = f'''
New-Item -ItemType Directory -Force $R, "$R\\runs" | Out-Null
Set-Content -Path "$R\\launch.ps1" -Encoding UTF8 -Value {ps_quote(launcher)}
Set-Content -Path "$R\\capture.ps1" -Encoding UTF8 -Value {ps_quote(capture)}
"wrote launch.ps1, capture.ps1 in $R"
$appsPath = Join-Path $env:ProgramFiles 'Sunshine\\config\\apps.json'
Copy-Item $appsPath ($appsPath + '.bak_' + (Get-Date -Format yyyyMMdd_HHmmss))
$apps = Get-Content $appsPath -Raw -Encoding UTF8 | ConvertFrom-Json
$keep = @($apps.apps | Where-Object {{ $_.name -notlike 'Red Horizon*' }})
$new = foreach ($e in @(@('f5', 'Red Horizon 3D (F5 Hangar)'), @('f6', 'Red Horizon 3D (F6 Combat Test)'))) {{
  [ordered]@{{ name = $e[1]; cmd = ('conhost.exe --headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + "$R\\launch.ps1" + '" -Scene ' + $e[0]);
    'working-dir' = "$R\\godot_project"; 'auto-detach' = $false; 'wait-all' = $true; 'exit-timeout' = 5 }}
}}
$apps.apps = @($keep) + @($new)
[IO.File]::WriteAllText($appsPath, ($apps | ConvertTo-Json -Depth 10), (New-Object Text.UTF8Encoding $false))
$last = Get-Content (Join-Path $env:ProgramFiles 'Sunshine\\config\\sunshine.log') -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object {{ $_ -match '(?i)client connected|client disconnected' }} | Select-Object -Last 1
if ($last -match '(?i)client connected') {{ "NOTE: a Moonlight client is connected; Sunshine not restarted, app changes apply after its next restart" }}
else {{ Restart-Service SunshineService; Start-Sleep 2 }}
"sunshine apps: " + ((Get-Content $appsPath -Raw -Encoding UTF8 | ConvertFrom-Json).apps.name -join ' | ')
"sunshine service: " + (Get-Service SunshineService).Status
'''
    return run_ps(script)


def iter_project_files():
    for p in sorted(PROJECT.rglob('*')):
        rel = p.relative_to(PROJECT)
        if any(part in SKIP_DIRS for part in rel.parts) or p.name in SKIP_FILES or p.suffix == '.pyc':
            continue
        if p.is_file() and not p.is_symlink():
            yield p, unicodedata.normalize('NFC', rel.as_posix())


def cmd_sync(args):
    manifest, total = {}, 0
    with tempfile.TemporaryDirectory() as tmp:
        tgz = Path(tmp) / 'incoming.tar.gz'
        with tarfile.open(tgz, 'w:gz', format=tarfile.PAX_FORMAT, compresslevel=3) as t:
            for p, rel in iter_project_files():
                data = p.read_bytes()
                manifest[rel] = hashlib.sha256(data).hexdigest()
                total += len(data)
                info = t.gettarinfo(str(p), arcname='godot_project/' + rel)
                info.uid = info.gid = 0
                info.uname = info.gname = ''
                with p.open('rb') as f:
                    t.addfile(info, f)
        print(f'packed {len(manifest)} files, {total / 1e6:.1f} MB raw, {tgz.stat().st_size / 1e6:.1f} MB gz')
        start = time.time()
        if scp(tgz, 'RedHorizon/incoming.tar.gz'):
            return 1
        print(f'uploaded in {time.time() - start:.1f}s')
    if args.manifest:
        args.manifest.parent.mkdir(parents=True, exist_ok=True)
        args.manifest.write_text(json.dumps({'host': HOST, 'files': manifest}, ensure_ascii=False, indent=1) + '\n')
    script = r'''
$tgz = "$R\incoming.tar.gz"; $inc = "$R\incoming"
if (Test-Path $inc) { Remove-Item -Recurse -Force $inc }
$n = Native { python -c "import sys,tarfile; t=tarfile.open(sys.argv[1]); t.extractall(sys.argv[2], filter='data'); print(sum(m.isfile() for m in t.getmembers()))" $tgz $inc }
if ($LASTEXITCODE) { throw "extract failed: $n" }
"extracted $n files"
# /MIR deletes files removed on the Mac; /XD keeps the box's own import cache.
Native { robocopy "$inc\godot_project" "$R\godot_project" /MIR /XD .godot /NFL /NDL /NJH /NJS /NP /R:1 /W:1 } | Out-Null
if ($LASTEXITCODE -ge 8) { throw "robocopy failed with $LASTEXITCODE" }
"mirror ok (robocopy code $LASTEXITCODE)"
Remove-Item -Recurse -Force $inc, $tgz
''' + ('' if args.no_import else r'''
$sw = [Diagnostics.Stopwatch]::StartNew()
$out = Native { & "$R\%CONSOLE%" --headless --path "$R\godot_project" --import }
"import exit $LASTEXITCODE in $([int]$sw.Elapsed.TotalSeconds)s, $(@($out | Where-Object { $_ -match 'ERROR|WARNING' }).Count) error/warning lines"
$out | Where-Object { $_ -match 'ERROR|WARNING' } | Select-Object -Unique -First 30
'''.replace('%CONSOLE%', GODOT_CONSOLE))
    return run_ps(script)


def cmd_launch(args):
    scene = args.scene
    if scene not in SCENES and not scene.startswith('res://'):
        print(f'ERROR: unknown scene {scene!r}; use f5, f6 or a res:// path')
        return 2
    # Sunshine and the scheduled task both go through launch.ps1; non-alias paths are passed as-is.
    # Backtick-escaped quotes: this string sits inside a double-quoted PowerShell string below.
    # conhost --headless: Windows 11's default terminal ignores -WindowStyle Hidden, so a plain powershell.exe
    # task pops a visible terminal on the user's desktop (and into captures).
    task_args = (f'--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File `"$R\\launch.ps1`" -Scene `"{scene}`"'
                 + (' -Windowed' if args.windowed else ''))
    script = f'''
OurGames | ForEach-Object {{ Stop-Process -Id $_.ProcessId -Force }}
$before = @(Get-ChildItem "$R\\runs" -Filter 'game_*.log' -ErrorAction SilentlyContinue).Name
$pr = New-ScheduledTaskPrincipal -UserId (whoami) -LogonType Interactive -RunLevel Limited
$st = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew
$act = New-ScheduledTaskAction -Execute 'conhost.exe' -Argument "{task_args}" -WorkingDirectory "$R\\godot_project"
Register-ScheduledTask -TaskName 'RedHorizon_Run' -Action $act -Principal $pr -Settings $st -Force | Out-Null
Start-ScheduledTask -TaskName 'RedHorizon_Run'
$proc = $null
for ($i = 0; $i -lt 30 -and -not $proc; $i++) {{ Start-Sleep 1; $proc = OurGames | Select-Object -First 1 }}
if (-not $proc) {{ $info = Get-ScheduledTaskInfo -TaskName 'RedHorizon_Run'; throw ("game process did not start; task result 0x{{0:X}}" -f $info.LastTaskResult) }}
"game pid $($proc.ProcessId) in session $($proc.SessionId) (console session is where Sunshine captures)"
Start-Sleep {args.settle}
if (-not (Get-Process -Id $proc.ProcessId -ErrorAction SilentlyContinue)) {{ "ERROR: game exited within {args.settle}s" }}
"gpu util/mem: " + (Native {{ nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader }})
$log = Get-ChildItem "$R\\runs" -Filter 'game_*.log' | Where-Object {{ $before -notcontains $_.Name }} | Sort-Object LastWriteTime | Select-Object -Last 1
if ($log) {{
  "log: $($log.FullName)"
  Get-Content $log.FullName -Encoding UTF8 | Where-Object {{ $_ -match 'Vulkan|D3D12|Direct3D|OpenGL|Using Device|Forward|Mobile|Compatibility' }} | Select-Object -First 4
  Get-Content $log.FullName -Encoding UTF8 | Where-Object {{ $_ -match 'ERROR|WARNING' }} | Select-Object -Unique -First 20
}} else {{ "WARNING: no new game log found" }}
'''
    return run_ps(script)


def cmd_capture(args):
    remote = r'RedHorizon\runs\capture_latest.png'
    script = r'''
$out = "$R\runs\capture_latest.png"
Remove-Item $out, ($out + '.err') -ErrorAction SilentlyContinue
$pr = New-ScheduledTaskPrincipal -UserId (whoami) -LogonType Interactive -RunLevel Limited
$act = New-ScheduledTaskAction -Execute 'conhost.exe' -Argument ('--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + "$R\capture.ps1" + '" -Out "' + $out + '"')
Register-ScheduledTask -TaskName 'RedHorizon_Capture' -Action $act -Principal $pr -Force | Out-Null
Start-ScheduledTask -TaskName 'RedHorizon_Capture'
for ($i = 0; $i -lt 30 -and -not (Test-Path $out) -and -not (Test-Path ($out + '.err')); $i++) { Start-Sleep 1 }
Start-Sleep 1
if (Test-Path ($out + '.err')) { throw ("capture failed: " + (Get-Content ($out + '.err') -Raw)) }
if (-not (Test-Path $out)) { throw "capture produced no file in 30s" }
"captured $((Get-Item $out).Length) bytes"
'''
    code = run_ps(script)
    if code:
        return code
    args.out.parent.mkdir(parents=True, exist_ok=True)
    if args.out.exists():
        print(f'ERROR: refusing to overwrite {args.out}')
        return 1
    code = scp(remote.replace('\\', '/'), args.out, pull=True)
    if not code:
        print(f'saved {args.out}')
    return code


def cmd_stop(args):
    return run_ps(r'''
$g = @(OurGames)
$g | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
"stopped $($g.Count) game process(es)"
''')


def cmd_status(args):
    return run_ps(r'''
$g = @(OurGames)
"games running: $($g.Count)"; $g | ForEach-Object { "  pid $($_.ProcessId) session $($_.SessionId)" }
"gpu util/mem: " + (Native { nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader })
"sunshine: " + (Get-Service SunshineService).Status
$log = Get-ChildItem "$R\runs" -Filter 'game_*.log' -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
if ($log) { "latest log: $($log.Name)"; Get-Content $log.FullName -Encoding UTF8 -Tail 15 }
''')


def cmd_ps(args):
    return run_ps(args.script.read_text(encoding='utf-8-sig'), timeout=args.timeout)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest='action', required=True)
    sub.add_parser('setup').set_defaults(func=cmd_setup)
    p = sub.add_parser('sync'); p.add_argument('--manifest', type=Path); p.add_argument('--no-import', action='store_true'); p.set_defaults(func=cmd_sync)
    p = sub.add_parser('launch'); p.add_argument('scene', nargs='?', default='f5')
    p.add_argument('--windowed', action='store_true',
                   help='adds --windowed --resolution 1600x900; as of 2026-09-14 the project fullscreen setting still wins on the GPU box')
    p.add_argument('--settle', type=int, default=12, help='seconds to wait before reporting GPU load and log'); p.set_defaults(func=cmd_launch)
    p = sub.add_parser('capture'); p.add_argument('out', type=Path); p.set_defaults(func=cmd_capture)
    sub.add_parser('stop').set_defaults(func=cmd_stop)
    sub.add_parser('status').set_defaults(func=cmd_status)
    p = sub.add_parser('ps'); p.add_argument('script', type=Path); p.add_argument('--timeout', type=int, default=600); p.set_defaults(func=cmd_ps)
    args = parser.parse_args()
    return args.func(args)


if __name__ == '__main__':
    sys.exit(main())
