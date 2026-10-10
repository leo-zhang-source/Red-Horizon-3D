# Run via: tools/gpu_remote.py ps <this file>. Starts probe_windows.ps1 in the console session
# through conhost --headless so the probe itself never flashes a window or steals focus.
$out = "$R\runs\probe_latest.txt"
Remove-Item $out -ErrorAction SilentlyContinue
$pr = New-ScheduledTaskPrincipal -UserId (whoami) -LogonType Interactive -RunLevel Limited
$act = New-ScheduledTaskAction -Execute 'conhost.exe' -Argument ('--headless powershell.exe -NoProfile -ExecutionPolicy Bypass -File "' + "$R\probe_windows.ps1" + '" -Out "' + $out + '"')
Register-ScheduledTask -TaskName 'RedHorizon_Probe' -Action $act -Principal $pr -Force | Out-Null
Start-ScheduledTask -TaskName 'RedHorizon_Probe'
for ($i = 0; $i -lt 40 -and -not (Test-Path $out); $i++) { Start-Sleep 1 }
if (-not (Test-Path $out)) { throw 'probe produced no output in 40s' }
Start-Sleep 1
Get-Content $out -Encoding UTF8
