# Run via: tools/gpu_remote.py ps <this file>
# Render the first frames of the F6 combat test scene with Godot's Movie Maker in the console session. Frames come from
# the game's own viewport, so this works even while the Windows desktop is locked.
$frames = 90
$dir = "$R\runs\movie_f6_" + (Get-Date -Format yyyyMMdd_HHmmss)
New-Item -ItemType Directory -Force $dir | Out-Null
$godot = "$R\godot\Godot_v4.6.3-stable_win64.exe"
$argLine = '--path "' + "$R\godot_project" + '" --windowed --resolution 1920x1080 --write-movie "' + "$dir\frame.png" + '" --quit-after ' + $frames + ' --log-file "' + "$dir\godot.log" + '" "res://场景/正面弹幕测试/frontal_combat_test.tscn"'
OurGames | ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
$pr = New-ScheduledTaskPrincipal -UserId (whoami) -LogonType Interactive -RunLevel Limited
$act = New-ScheduledTaskAction -Execute $godot -Argument $argLine -WorkingDirectory "$R\godot_project"
Register-ScheduledTask -TaskName 'RedHorizon_Movie' -Action $act -Principal $pr -Force | Out-Null
$sw = [Diagnostics.Stopwatch]::StartNew()
Start-ScheduledTask -TaskName 'RedHorizon_Movie'
Start-Sleep 3
$p = OurGames | Where-Object { $_.CommandLine -match 'write-movie' } | Select-Object -First 1
if ($p) { "movie pid $($p.ProcessId) session $($p.SessionId)"; "cmdline: $($p.CommandLine)" } else { "WARNING: movie process not seen after 3s" }
for ($i = 0; $i -lt 240 -and (OurGames | Where-Object { $_.CommandLine -match 'write-movie' }); $i++) { Start-Sleep 1 }
OurGames | Where-Object { $_.CommandLine -match 'write-movie' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force; "ERROR: movie run did not exit within 240s; killed" }
"elapsed: $([int]$sw.Elapsed.TotalSeconds)s"
$pngs = @(Get-ChildItem $dir -Filter 'frame*.png' | Sort-Object Name)
"frames written: $($pngs.Count)"
if ($pngs.Count) {
  Add-Type -AssemblyName System.Drawing
  $img = [System.Drawing.Image]::FromFile($pngs[0].FullName); "frame size: $($img.Width)x$($img.Height)"; $img.Dispose()
  "first: $($pngs[0].Name)  last: $($pngs[-1].Name)"
}
"RH_DIR " + (Split-Path -Leaf $dir)
Get-Content "$dir\godot.log" -Encoding UTF8 -ErrorAction SilentlyContinue | Where-Object { $_ -match 'ERROR|WARNING|Vulkan|Movie' } | Select-Object -Unique -First 20
