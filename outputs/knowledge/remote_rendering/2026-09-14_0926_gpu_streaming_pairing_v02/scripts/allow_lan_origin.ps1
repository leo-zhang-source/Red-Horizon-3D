# Run via: tools/gpu_remote.py ps <this file>
# Sunshine's CSRF guard only trusts localhost origins by default; the Mac opens the Web UI at the LAN
# address, so that single origin is added. Backs up sunshine.conf first, then restarts the service.
$cfg = Join-Path $env:ProgramFiles 'Sunshine\config\sunshine.conf'
$origin = 'https://192.168.2.156:47990'
$bak = $cfg + '.bak_' + (Get-Date -Format yyyyMMdd_HHmmss)
Copy-Item $cfg $bak
"backup: $bak ($((Get-Item $bak).Length) bytes)"
$lines = @(Get-Content $cfg -Encoding UTF8 | Where-Object { $_ -notmatch '^\s*csrf_allowed_origins\s*=' })
$lines += "csrf_allowed_origins = $origin"
[IO.File]::WriteAllText($cfg, (($lines -join "`r`n") + "`r`n"), (New-Object Text.UTF8Encoding $false))
'sunshine.conf now:'; Get-Content $cfg -Encoding UTF8 | ForEach-Object { "  $_" }
Restart-Service SunshineService
Start-Sleep 4
"service: " + (Get-Service SunshineService).Status
"credentials file bytes: " + (Get-Item (Join-Path $env:ProgramFiles 'Sunshine\config\credentials')).Length
