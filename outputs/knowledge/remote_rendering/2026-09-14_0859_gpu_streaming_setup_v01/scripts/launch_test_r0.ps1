[Console]::OutputEncoding = [Text.Encoding]::UTF8
$ProgressPreference = 'SilentlyContinue'
$root = "$env:USERPROFILE\RedHorizon"
$g = "$root\godot\Godot_v4.6.3-stable_win64.exe"
$proj = "$root\godot_project"
$tmp = "$root\runs"; New-Item -ItemType Directory -Force $tmp | Out-Null
$log = "$tmp\test_run.log"; $png = "$tmp\test_shot.png"
Remove-Item $log, $png -ErrorAction SilentlyContinue
@'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type -Namespace W -Name U -MemberDefinition '[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();'
[W.U]::SetProcessDPIAware() | Out-Null
$b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
$gr = [System.Drawing.Graphics]::FromImage($bmp)
$gr.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
$bmp.Save($args[0], [System.Drawing.Imaging.ImageFormat]::Png)
'@ | Set-Content -Encoding UTF8 "$tmp\capture.ps1"
$user = "$env:USERDOMAIN\$env:USERNAME"
$pr = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
$st = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Hours 12) -MultipleInstances IgnoreNew
$a1 = New-ScheduledTaskAction -Execute $g -Argument "--path `"$proj`" --log-file `"$log`"" -WorkingDirectory $proj
Register-ScheduledTask -TaskName 'RedHorizon_Run' -Action $a1 -Principal $pr -Settings $st -Force | Out-Null
$a2 = New-ScheduledTaskAction -Execute 'powershell.exe' -Argument "-NoProfile -WindowStyle Hidden -ExecutionPolicy Bypass -File `"$tmp\capture.ps1`" `"$png`""
Register-ScheduledTask -TaskName 'RedHorizon_Capture' -Action $a2 -Principal $pr -Settings $st -Force | Out-Null
"tasks registered for $user"
Start-ScheduledTask 'RedHorizon_Run'
Start-Sleep 15
Get-Process Godot* -ErrorAction SilentlyContinue | % { "proc: $($_.ProcessName) pid=$($_.Id) session=$($_.SessionId) ws=$([int]($_.WorkingSet64/1MB))MB" }
Start-ScheduledTask 'RedHorizon_Capture'
for ($i = 0; $i -lt 20 -and -not (Test-Path $png); $i++) { Start-Sleep 1 }
Start-Sleep 1
"gpu while running: " + (nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv,noheader)
Get-Process Godot* -ErrorAction SilentlyContinue | Stop-Process -Force
"png exists: $(Test-Path $png)  bytes: $((Get-Item $png -ErrorAction SilentlyContinue).Length)"
'--- log head'; Get-Content $log -TotalCount 12 -ErrorAction SilentlyContinue
'--- log ERROR/WARNING (distinct, first 15)'; Select-String -Path $log -Pattern 'ERROR|WARNING' -ErrorAction SilentlyContinue | % Line | Sort-Object -Unique | Select-Object -First 15
