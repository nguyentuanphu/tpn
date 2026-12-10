# (Meshy approved batches, owner pop-ups 28 Nov 2026: 22 animals, 880 credits, 40 each; 14 regional people, 630 credits, 45 each;
# Meshy 7.1; one journal; -Assets is an ordered list, animals first, then people.)
# Per asset by kind. Animal: the Meshy model (run_batch.py --scope approved), the 30k Remesh, the 9k Remesh chained from the
# 30k one (remesh_once.py --scope approved), no rig. Person: model, 30k Remesh, 9k Remesh made from the model task and the
# Auto-Rigging of the 30k remesh at height 1.25, exactly as regional_pilot.py did r045. Every paid step is ONE POST through the tools' durable journal (reserved
# before sending, never retried). Stops at the first error, or before a step that would pass -Cap, or before the live
# balance would fall below 150. Safe to run again after a stop: finished steps are read from the journal and skipped.
#   powershell -File tools/meshy/animals_batch.ps1 -StartBalance 1674
#   powershell -File tools/meshy/animals_batch.ps1 -Assets r088,r089 -StartBalance 1674      (a part of the order)
# Without -Assets all 36 run in order: 22 animals, then 14 people (-Cap 1510).
# MESHY_API_KEY is read from the user environment variable only and is never printed or logged.
param([string[]]$Assets = @(), [Parameter(Mandatory = $true)][int]$StartBalance, [int]$Cap = 1510,
      [string]$Journal = 'D:\WorkSpace\meshy\private\meshy-animals-jobs.sqlite3',
      [string]$Account = 'D:\WorkSpace\meshy\private\meshy-account.json', [string]$Raw = 'D:\WorkSpace\meshy\raw-models',
      [string]$LogFile = 'D:\WorkSpace\meshy\private\animals-batch.log', [int]$KeepBalance = 150, [string]$Batch = '')
$ErrorActionPreference = 'Stop'
# -Batch extra: the second approved batch (28 Nov 2026): 4 regional animals r091 r094 r095 r100, 160 credits, own journal and log,
# nothing kept. Without it everything is the first batch.
if ($Batch -eq 'extra') {
  $env:SV_MESHY_BATCH = 'extra'; $Cap = 160; $KeepBalance = 0
  if (-not $PSBoundParameters.ContainsKey('Journal')) { $Journal = 'D:\WorkSpace\meshy\private\meshy-animals-extra-jobs.sqlite3' }
  if (-not $PSBoundParameters.ContainsKey('LogFile')) { $LogFile = 'D:\WorkSpace\meshy\private\animals-extra-batch.log' }
} elseif ($Batch -eq 'dec') {
  # -Batch dec: the third approved batch (10 Dec 2026): 2 regional animals and 28 regional people, 1340 credits, own journal, 150 kept.
  $env:SV_MESHY_BATCH = 'dec'; $Cap = 1340
  if (-not $PSBoundParameters.ContainsKey('Journal')) { $Journal = 'D:\WorkSpace\meshy\private\meshy-dec-jobs.sqlite3' }
  if (-not $PSBoundParameters.ContainsKey('LogFile')) { $LogFile = 'D:\WorkSpace\meshy\private\dec-batch.log' }
} elseif ($Batch -ne '') { throw 'Batch must be empty, extra or dec' }
$DecPeople = @('r042', 'r043', 'r046', 'r047', 'r051', 'r053', 'r054', 'r055', 'r058', 'r059', 'r062', 'r063', 'r066', 'r067',
               'r070', 'r071', 'r075', 'r076', 'r077', 'r078', 'r079', 'r080', 'r081', 'r082', 'r083', 'r085', 'r086', 'r087')
$Order = if ($Batch -eq 'extra') { @('r091', 'r094', 'r095', 'r100') } elseif ($Batch -eq 'dec') { @('r098', 'r099') + $DecPeople } else { @('r088', 'r089', 'r090', 'r092', 'r093', 'r096', 'r097', 'chicken', 'sheep', 'pig', 'buffalo', 'bull',
           'bear', 'unicorn', 'koala', 'emu', 'platypus', 'elephant', 'penguin', 'turtle', 'peacock', 'crane',
           'r040', 'r041', 'r044', 'r048', 'r049', 'r052', 'r056', 'r060', 'r061', 'r065', 'r068', 'r069', 'r072', 'r073') }
$People = if ($Batch -eq 'extra') { @() } elseif ($Batch -eq 'dec') { $DecPeople } else { @('r040', 'r041', 'r044', 'r048', 'r049', 'r052', 'r056', 'r060', 'r061', 'r065', 'r068', 'r069', 'r072', 'r073') }
$Assets = @($Assets | ForEach-Object { $_ -split ',' } | Where-Object { $_ })   # (-File passes "a,b,c" as one string)
if ($Assets.Count -eq 0) { $Assets = $Order }
$env:PYTHONUTF8 = '1'; $env:MESHY_API_KEY = [Environment]::GetEnvironmentVariable('MESHY_API_KEY', 'User')
$py = 'C:\Users\nguye\tools\blender-4.2.23-windows-x64\4.2\python\bin\python.exe'
Set-Location (Split-Path $PSScriptRoot -Parent | Split-Path -Parent)
function Log($m) { $l = "$((Get-Date).ToString('yyyy-MM-dd HH:mm:ss')) $m"; Write-Output $l; Add-Content -Path $LogFile -Value $l }
function Balance {
  # A read-only GET (no credits): retried 3 times, 15 s apart, before the batch stops (10 Dec 2026: two brief outages stopped it).
  for ($t = 1; $t -le 3; $t++) {
    try { return [int](Invoke-RestMethod -Uri 'https://api.meshy.ai/openapi/v1/balance' -Headers @{ Authorization = "Bearer $env:MESHY_API_KEY" } -TimeoutSec 30).balance }
    catch { if ($t -lt 3) { Start-Sleep -Seconds 15 } }
  }
  throw 'Could not read the live balance (no credits were spent by this check)'   # (never echo the request or the key)
}
function Step($tool, $argsList) {
  $o = & $py $tool @argsList 2>&1 | Out-String
  if ($LASTEXITCODE -ne 0 -or $o -match 'errorType') { throw "$tool $($argsList[0]) $($argsList[1..2] -join ' '): $($o.Trim())" }
  return $o.Trim()
}
function Status { (Step 'tools\meshy\run_batch.py' @('status', '--scope', 'approved', '--journal', $Journal, '--raw-root', $Raw)) | ConvertFrom-Json }
function Wait($tool, $key, $kind) {
  for ($i = 0; $i -lt 90; $i++) {
    $o = if ($kind -eq 'job') { Step $tool @('poll', '--asset', $key, '--journal', $Journal) } else { Step $tool @('poll', '--source-asset', $key, '--journal', $Journal) }
    if ($o -match 'SUCCEEDED') { return }
    if ($o -match 'FAILED|CANCEL') { throw "$key failed: $o" }
    Start-Sleep -Seconds 20
  }
  throw "$key did not finish in 30 min; run the script again to keep polling (nothing is submitted twice)"
}
# Before each paid step: spent so far (start balance - live balance) + the step must stay within -Cap, and the live balance
# after the step must stay at or above -KeepBalance.
function Guard($need) {
  $b = Balance; $spent = [Math]::Max(0, $StartBalance - $b)
  if ($spent + $need -gt $Cap) { throw "cap: spent $spent, next step $need would pass $Cap" }
  if ($b - $need -lt $KeepBalance) { throw "floor: balance $b, next step $need would leave less than $KeepBalance" }
}
try {
  if ($Cap -gt $(if ($Batch -eq 'extra') { 160 } elseif ($Batch -eq 'dec') { 1340 } else { 1510 })) { throw 'Cap above the approved total' }
  foreach ($a in $Assets) { if ($Order -notcontains $a) { throw "$a is not one of the approved assets of this batch" } }
  $acc = Get-Content -Raw -Path $Account | ConvertFrom-Json
  if (($Assets | Where-Object { $People -notcontains $_ }) -and $null -eq $acc.approvedAnimalBatch) { throw 'approvedAnimalBatch is missing from the account JSON' }
  if (($Assets | Where-Object { $People -contains $_ }) -and $null -eq $acc.approvedPeopleBatch) { throw 'approvedPeopleBatch is missing from the account JSON' }
  $firstPerson = [Array]::IndexOf($Assets, ($Assets | Where-Object { $People -contains $_ } | Select-Object -First 1))
  if ($firstPerson -ge 0 -and ($Assets[$firstPerson..($Assets.Count - 1)] | Where-Object { $People -notcontains $_ })) { throw 'Animals come first, then the people' }
  if ([int]$acc.batchStartingAPIBalance -ne $StartBalance) { throw 'StartBalance differs from batchStartingAPIBalance in the account JSON' }
  $null = Step 'tools\meshy\run_batch.py' @('plan', '--scope', 'approved')   # offline: every spec and image hash re-checked
  $st = Status
  if ($st.ambiguousOrFailed) { throw 'The journal has an ambiguous or failed row: reconcile it first (docs/meshy-animals/RUN.md)' }
  foreach ($row in $st.assets) {   # raw files of a model that was never submitted would block its download after it was paid for
    if ($Assets -contains $row.asset -and $null -eq $row.model -and ($row.rawModel -or $row.raw30k -or $row.raw9k -or $row.rawRig)) { throw "$($row.asset): a raw file already exists but no job is in the journal; move it away first" }
  }
  $live = Balance
  Log "start: assets $($Assets -join ',') | start balance $StartBalance, live $live, cap $Cap, keep $KeepBalance"
  foreach ($a in $Assets) {
    Log "== $a"
    $s = (Status).assets | Where-Object { $_.asset -eq $a }
    $person = $People -contains $a
    if ($s.model -eq 'ambiguous' -or $s.remesh30k -eq 'ambiguous' -or $s.remesh9k -eq 'ambiguous' -or $s.rig -eq 'ambiguous') { throw "$a has an ambiguous step: reconcile it, never resubmit" }
    if ($null -eq $s.model) { Guard 30; Log (Step 'tools\meshy\run_batch.py' @('submit', '--scope', 'approved', '--asset', $a, '--journal', $Journal, '--account', $Account)) }
    Wait 'tools\meshy\run_batch.py' $a 'job'
    if (-not $s.rawModel) { Log (Step 'tools\meshy\run_batch.py' @('download', '--scope', 'approved', '--asset', $a, '--journal', $Journal, '--raw-root', $Raw)) }
    if ($null -eq $s.remesh30k) { Guard 5; Log (Step 'tools\meshy\remesh_once.py' @('submit', '--scope', 'approved', '--source-asset', $a, '--polycount', '30000', '--journal', $Journal, '--account', $Account, '--approved')) }
    Wait 'tools\meshy\remesh_once.py' $a 'remesh'
    if (-not $s.raw30k) { Log (Step 'tools\meshy\remesh_once.py' @('download', '--source-asset', $a, '--journal', $Journal, '--raw-root', $Raw)) }
    if ($null -eq $s.remesh9k) { Guard 5; Log (Step 'tools\meshy\remesh_once.py' @('submit', '--scope', 'approved', '--source-asset', "$a@9000", '--polycount', '9000', '--journal', $Journal, '--account', $Account, '--approved')) }
    Wait 'tools\meshy\remesh_once.py' "$a@9000" 'remesh'
    if (-not $s.raw9k) { Log (Step 'tools\meshy\remesh_once.py' @('download', '--source-asset', "$a@9000", '--journal', $Journal, '--raw-root', $Raw)) }
    if ($person) {   # (as the pilot: the rig of the 30k remesh, height 1.25, 5 credits)
      if ($null -eq $s.rig) { Guard 5; Log (Step 'tools\meshy\rig_once.py' @('submit', '--scope', 'approved', '--source-asset', $a, '--height', '1.25', '--journal', $Journal, '--account', $Account, '--approved')) }
      Wait 'tools\meshy\rig_once.py' $a 'remesh'
      if (-not $s.rawRig) { Log (Step 'tools\meshy\rig_once.py' @('download', '--source-asset', $a, '--journal', $Journal, '--raw-root', $Raw)) }
    }
    Log "done $a, balance $(Balance)"
  }
  Log "ALL DONE, balance $(Balance)"
} catch { Log "STOPPED: $($_.Exception.Message)" } finally { Remove-Item Env:MESHY_API_KEY -ErrorAction SilentlyContinue }
