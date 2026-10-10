# Run via: tools/gpu_remote.py ps <this file>
# A/B: count "SSL Verification error" lines (Moonlight's HTTPS polls being rejected) for 21 s before and
# 35 s after restarting Sunshine. Tests whether a reload makes the paired client "enabled".
$log = Join-Path $env:ProgramFiles 'Sunshine\config\sunshine.log'
function CountSsl { @(Get-Content $log -Encoding UTF8 | Where-Object { $_ -match 'SSL Verification error' }).Count }
$b0 = CountSsl; Start-Sleep 21; $b1 = CountSsl
"before restart: $($b1 - $b0) rejected HTTPS polls in 21s"
Get-Content $log -Encoding UTF8 | Where-Object { $_ -match 'SSL Verification error' } | Select-Object -Last 1 | ForEach-Object { "  last: $_" }
Restart-Service SunshineService
"restarted at " + (Get-Date -Format HH:mm:ss)
Start-Sleep 35
$lines = Get-Content $log -Encoding UTF8
"after restart: $(@($lines | Where-Object { $_ -match 'SSL Verification error' }).Count) rejected HTTPS polls in 35s"
$lines | Where-Object { $_ -match 'SSL Verification error|not paired|not enabled|(?i)pair|Web UI' } | Select-Object -Last 10 | ForEach-Object { "  $_" }
"service: " + (Get-Service SunshineService).Status
