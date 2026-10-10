# Run via: tools/gpu_remote.py ps <this file>
# Sunshine v2026.906.222525 is_client_enabled() returns false when the same client cert appears in more
# than one named_devices entry (upstream issue #5696). Remove all pairing records so the Mac can pair once.
# Credentials and root.uniqueid are left untouched; the state file is backed up first.
$cfgDir = Join-Path $env:ProgramFiles 'Sunshine\config'
$state = Join-Path $cfgDir 'sunshine_state.json'
Stop-Service SunshineService
Start-Sleep 2
"service stopped: " + (Get-Service SunshineService).Status
$bak = $state + '.bak_' + (Get-Date -Format yyyyMMdd_HHmmss)
Copy-Item $state $bak
"backup: $bak ($((Get-Item $bak).Length) bytes)"
$py = @'
import json, sys
p = sys.argv[1]
with open(p, encoding='utf-8') as f:
    d = json.load(f)
root = d.setdefault('root', {})
devs = root.get('named_devices', [])
print('named_devices before:', len(devs), '| distinct certs:', len({x.get('cert') for x in devs}))
root.pop('named_devices', None)
with open(p, 'w', encoding='utf-8') as f:
    json.dump(d, f, indent=4)
with open(p, encoding='utf-8') as f:
    d2 = json.load(f)
print('after edit: top keys', sorted(d2), '| root keys', sorted(d2['root']), '| uniqueid', d2['root'].get('uniqueid'))
'@
$pyFile = Join-Path $env:TEMP 'rh_clear_pairings.py'
Set-Content -Path $pyFile -Value $py -Encoding ASCII
$out = Native { python $pyFile $state }
$out
if ($LASTEXITCODE) { Copy-Item $bak $state -Force; Start-Service SunshineService; throw "state edit failed; backup restored" }
Remove-Item $pyFile
Start-Service SunshineService
Start-Sleep 6
"service: " + (Get-Service SunshineService).Status
$s = Get-Content $state -Raw -Encoding UTF8 | ConvertFrom-Json
"state after start: uniqueid=$($s.root.uniqueid) named_devices=$(@($s.root.named_devices).Count) username_set=$([bool]$s.username)"
Get-Content (Join-Path $cfgDir 'sunshine.log') -Encoding UTF8 | Where-Object { $_ -match "doesn't exist|state|Configuration UI" } | Select-Object -Last 5 | ForEach-Object { "  $_" }
