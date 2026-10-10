# Runs inside the user's console session (via scheduled task): report Godot window state and z-order.
param([string]$Out)
$ErrorActionPreference = 'Stop'
try {
Add-Type -TypeDefinition @'
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class RHWin {
  public delegate bool EnumProc(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(EnumProc cb, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
  [DllImport("user32.dll")] static extern bool GetWindowRect(IntPtr h, out RECT r);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll", CharSet = CharSet.Unicode)] static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] static extern int GetWindowLong(IntPtr h, int i);
  [StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
  public static string Describe(IntPtr h) {
    uint pid; GetWindowThreadProcessId(h, out pid);
    var sb = new StringBuilder(256); GetWindowText(h, sb, 256);
    RECT r; GetWindowRect(h, out r);
    return String.Format("pid={0} title='{1}' visible={2} iconic={3} rect=({4},{5})-({6},{7}) style=0x{8:X8} exstyle=0x{9:X8} fg={10}",
      pid, sb, IsWindowVisible(h), IsIconic(h), r.L, r.T, r.R, r.B, GetWindowLong(h, -16), GetWindowLong(h, -20), h == GetForegroundWindow());
  }
  public static List<string> ForPid(uint want) {
    var o = new List<string>();
    EnumWindows(delegate(IntPtr h, IntPtr l) { uint p; GetWindowThreadProcessId(h, out p); if (p == want) o.Add(Describe(h)); return true; }, IntPtr.Zero);
    return o;
  }
  public static List<string> TopVisible(int max) {
    var o = new List<string>();
    EnumWindows(delegate(IntPtr h, IntPtr l) { if (IsWindowVisible(h)) { var sb = new StringBuilder(8); if (GetWindowText(h, sb, 8) > 0) o.Add(Describe(h)); } return o.Count < max; }, IntPtr.Zero);
    return o;
  }
}
'@
$lines = @("probe session: " + (Get-Process -Id $PID).SessionId)
$names = @{}; Get-Process | ForEach-Object { $names[[uint32]$_.Id] = $_.ProcessName }
function Tag($s) { if ($s -match 'pid=(\d+)') { $s + ' proc=' + $names[[uint32]$Matches[1]] } else { $s } }
$lines += "foreground: " + (Tag ([RHWin]::Describe([RHWin]::GetForegroundWindow())))
foreach ($p in Get-Process Godot* -ErrorAction SilentlyContinue) { $lines += "godot pid $($p.Id) windows:"; [RHWin]::ForPid([uint32]$p.Id) | ForEach-Object { $lines += '  ' + $_ } }
$lines += 'top visible titled windows (z-order):'
[RHWin]::TopVisible(10) | ForEach-Object { $lines += '  ' + (Tag $_) }
$lines | Set-Content -Path $Out -Encoding UTF8
} catch { Set-Content -Path $Out -Value ("PROBE ERROR: " + $_.Exception.Message) }
