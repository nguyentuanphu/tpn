# (GPU rendering, 10 Dec 2026) run one picture job with MESHY_GL=<gpu|swiftshader> and measure it: wall time, the CPU seconds
# of the node and headless_shell processes it started (sampled every second, summed per process), the whole machine's
# average CPU and the GPU's 3D engine use while it ran. Writes <out>\gl-run.txt. Positional args for heavy.ps1:
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\gl_compare.ps1 gpu D:\...\out shots sol close"
#   ... gl_compare.ps1 swiftshader D:\...\out audit sol
# job shots <id> <close|device|both>: tools/meshy/faceuv/shots.ps1 on faceuv-<id>'s new packed model
# job proof <id>: tools/meshy/gl_proof.mts (pinned pictures, repeatable run to run) on faceuv-<id>'s new packed model
# job audit <id>: tools/meshy/faceuv/audit.ps1 (face pass) on faceuv-<id>'s new packed model
param([string]$Gl, [string]$Out, [string]$Job, [string]$Id, [string]$What = 'both')
$t = Join-Path $PSScriptRoot 'faceuv'; $O = "D:\WorkSpace\meshy\fitted\faceuv-$Id"; $row = Get-Content "$O\model.json" -Raw | ConvertFrom-Json
$glb = "$O\$($row.model)-faceuv-packed.glb"
Remove-Item -Recurse -Force $Out -ErrorAction SilentlyContinue; New-Item -ItemType Directory -Force $Out | Out-Null
$env:MESHY_GL = $Gl
if ($Job -eq 'shots') { $a = "-NoProfile -File `"$t\shots.ps1`" `"$Out`" $Id $($row.kind) $($row.model) `"$glb`" $What $($row.server)" }
elseif ($Job -eq 'proof') { $env:SV_URL = $row.server; $a = "-NoProfile -Command `"Set-Location '$PSScriptRoot\..\..\tests'; node ../tools/meshy/gl_proof.mts '$Out' $Id $($row.model) '$glb'; exit `$LASTEXITCODE`"" }
else { $a = "-NoProfile -File `"$t\audit.ps1`" `"$Out`" $Id `"$($row.model)=$glb`"" }
$cores = [Environment]::ProcessorCount; $before = @{}; Get-Process | ForEach-Object { $before[$_.Id] = 1 }
$cpu = @{}; $sys = @(); $gpu = @()
$sw = [Diagnostics.Stopwatch]::StartNew()
$p = Start-Process powershell -ArgumentList $a -PassThru -NoNewWindow -RedirectStandardOutput "$Out.log" -RedirectStandardError "$Out.err"
$null = $p.Handle   # (keeps the handle so ExitCode is read after the exit)
while (-not $p.HasExited) {
  Get-Process node, headless_shell, chrome -ErrorAction SilentlyContinue | Where-Object { -not $before.ContainsKey($_.Id) } | ForEach-Object { try { $cpu[$_.Id] = $_.TotalProcessorTime.TotalSeconds } catch {} }
  try { $c = Get-Counter '\Processor(_Total)\% Processor Time', '\GPU Engine(*engtype_3D)\Utilization Percentage' -ErrorAction SilentlyContinue
    $sys += ($c.CounterSamples | Where-Object { $_.Path -like '*processor(_total)*' }).CookedValue
    $gpu += (($c.CounterSamples | Where-Object { $_.Path -like '*gpu engine*' }) | Measure-Object CookedValue -Sum).Sum } catch {}
}
$p.WaitForExit(); $sw.Stop()
$secs = $sw.Elapsed.TotalSeconds; $cs = ($cpu.Values | Measure-Object -Sum).Sum
$lines = @("MESHY_GL=$Gl job=$Job $Id $What exit=$($p.ExitCode)",
  ("wall {0:N1} s; node+browser CPU {1:N1} s = {2:N0}% of one core on average ({3:N1}% of all {4} threads)" -f $secs, $cs, (100 * $cs / $secs), (100 * $cs / $secs / $cores), $cores),
  ("machine CPU average {0:N1}%, max {1:N1}%; GPU 3D engines average {2:N1}%, max {3:N1}% ({4} samples)" -f (($sys | Measure-Object -Average).Average), (($sys | Measure-Object -Maximum).Maximum), (($gpu | Measure-Object -Average).Average), (($gpu | Measure-Object -Maximum).Maximum), $sys.Count))
$lines | Set-Content "$Out\gl-run.txt"; $lines; Get-Content "$Out.log" | Select-String 'renderer'
exit $p.ExitCode
