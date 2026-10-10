# Run via: tools/gpu_remote.py ps <this file>. Exact pairing count (PowerShell's @($null).Count is 1, so use Python).
$cfgDir = Join-Path $env:ProgramFiles 'Sunshine\config'
$py = @'
import json, sys, hashlib, base64, re
d = json.load(open(sys.argv[1], encoding='utf-8'))
root = d.get('root', {})
devs = root.get('named_devices')
print('named_devices key present:', devs is not None, '| count:', len(devs or []), '| uniqueid:', root.get('uniqueid'), '| credentials set:', bool(d.get('username')))
for i, x in enumerate(devs or []):
    body = re.sub(r'\s', '', re.sub(r'-----[^-]+-----', '', x.get('cert', '')))
    print(f'  [{i}] name={x.get("name")} enabled={x.get("enabled")} cert={hashlib.sha256(base64.b64decode(body)).hexdigest()[:16]}')
'@
$f = Join-Path $env:TEMP 'rh_check_pairings.py'
Set-Content -Path $f -Value $py -Encoding ASCII
Native { python $f (Join-Path $cfgDir 'sunshine_state.json') }
Remove-Item $f
"service: " + (Get-Service SunshineService).Status
$lines = Get-Content (Join-Path $cfgDir 'sunshine.log') -Encoding UTF8
"rejected HTTPS polls since last start: $(@($lines | Where-Object { $_ -match 'SSL Verification error' }).Count)"
$lines | Where-Object { $_ -match '(?i)pair|pin|not enabled|not paired|Web UI' } | Select-Object -Last 8 | ForEach-Object { "  $_" }
