# Run via: tools/gpu_remote.py ps <this file>. Shows exactly what the running game and its launcher received.
Get-CimInstance Win32_Process -Filter "Name like 'Godot%' or Name = 'powershell.exe'" |
  Where-Object { $_.CommandLine -match 'RedHorizon' } |
  ForEach-Object { "$($_.Name) pid $($_.ProcessId) session $($_.SessionId): $($_.CommandLine)" }
