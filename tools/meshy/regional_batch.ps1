# (10 Dec 2026 AEDT) Regional villagers in a batch, each the way the pilot made r045 (PILOT-1.md, HANDOFF-PILOT-1.md, gate w
# flags), one person per heavy job through D:\WorkSpace\meshy\tools\heavy.ps1 (the PC stays light; other chats queue too).
# Who is who (role, own fit flags): tools/meshy/regional_batch.json. Never calls Meshy: the raw files must be on disk
# ($SV_MESHY_ROOT/raw-models/{B,remesh,rigged}).
#   powershell -File tools/meshy/regional_batch.ps1 <step> <id,id,...|all> [out dir]
# Steps, in order (each runs every listed person, one heavy job each):
#   raw     open the four raw files, count triangles / pictures / bones, render them; sheet beside the ChatGPT views
#           (<out>/raw-check/<id>-sheet.jpg): look at each before fitting
#   refs    build the lumi.py villager references the listed people need and work-v108 does not have yet
#   fit     fit_person.ps1 -Villager with the base flags + the person's own; copies <id>-mid-packed.glb (500 KB limit) to
#           models/villager-<id>.glb
#   audit   audit_villager.mts on the listed people at once (<out>/audit)
#   shots   game_shots.mts village: the 480 px set, then the gate's 1024 px face set (<out>/shots, <out>/gate/<id>)
#   devices device_shots.mts: in play on a phone, a tablet and a computer (<out>/devices)
#   sheets  review_sheets.py village (480 px set) per person (<out>/sheets)
# The page server must run on this worktree's port first: node <sv-meshy-prod>/tools/meshy/serve.mjs <worktree> 8794
# (SV_URL defaults here to http://127.0.0.1:8794/). Then build once: node tools/build.mts '<worktree, lower-case drive>'.
# 'one <step> <id>' is what heavy.ps1 runs: a single person's step, never itself through heavy.ps1 (the lock is not shared).
param([Parameter(Position = 0)][string]$Step, [Parameter(Position = 1)][string]$Ids = 'all', [Parameter(Position = 2)][string]$Out = '', [Parameter(Position = 3)][string]$Extra = '')
$ErrorActionPreference = 'Stop'
$root = if ($env:SV_MESHY_ROOT) { $env:SV_MESHY_ROOT } else { 'D:\WorkSpace\meshy' }
$B = if ($env:SV_BLENDER) { $env:SV_BLENDER } else { 'C:\Users\nguye\tools\blender-4.2.23-windows-x64\blender.exe' }
$PY = if ($env:PY_PICS) { $env:PY_PICS } else { 'python' }
if (-not $env:SV_URL) { $env:SV_URL = 'http://127.0.0.1:8794/' }
$repo = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent; Set-Location $repo
$cfg = (Get-Content (Join-Path $PSScriptRoot 'regional_batch.json') -Raw | ConvertFrom-Json).people
$BASE = @('-Villager', '-NoLimbTint', '-LidMatch', '-FaceUV', '2', '-PieceSnap', '.001', '-MouthFind', '-LookSolid', '-LidSoft', '-PieceSink', '-LidHair', '-MouthSoft', '-LidLocal', '-VTile', '256', '-EyeSkin', '-LidClip', '-SnapCap', '.006', '-SadTilt', '.15')
if (-not $Out) { $Out = Join-Path $root 'fitted/regional-batch-20261128' }
New-Item -ItemType Directory -Force $Out | Out-Null
$list = if ($Ids -eq 'all') { @($cfg.PSObject.Properties.Name) } else { @($Ids -split ',') }
function RefOf($role) { $c = @(Get-ChildItem (Join-Path $root "work-v108/villager-$role-*-hd.glb") -ErrorAction SilentlyContinue | Where-Object { $_.Name -match "^villager-$role-(game|adult|elder)-hd\.glb$" }); if ($c.Count -eq 1) { return $c[0].FullName }; return $null }
function Spec($id) { "$id@$($cfg.$id.role)" }
function Heavy([string[]]$a) { & powershell -NoProfile -Command "& '$root\tools\heavy.ps1' powershell -NoProfile -File '$PSCommandPath' $($a -join ' ')"; if ($LASTEXITCODE) { Write-Warning "heavy job failed: $($a -join ' ') ($LASTEXITCODE)" } }

if ($Step -eq 'one') {
  # one person's step, inside heavy.ps1
  # (Windows PowerShell 5.1: a native program's stderr line, Blender's TBBmalloc note, is an error under 'Stop' with 2>&1)
  $ErrorActionPreference = 'Continue'
  $id = $Ids; $what = $Out; $Out = if ($Extra) { $Extra } else { Join-Path $root 'fitted/regional-batch-20261128' }
  switch ($what) {
    'raw' { $d = Join-Path $Out 'raw-check'; New-Item -ItemType Directory -Force $d | Out-Null
      & $B -b -P tools/meshy/regional_raw_check.py '--' $root $id $d 2>&1 | Select-String '^RAW|Error' | ForEach-Object { $_.Line }
      & $PY tools/meshy/regional_raw_sheet.py $d $id }
    'ref' { $role = $id; & $B -b -P tools/blender/lumi.py '--' (Join-Path $root 'work-v108') villager "role=$role" game glb hd 2>&1 | Select-String 'Error|Traceback' | ForEach-Object { $_.Line }
      Write-Output "ref $role -> $(RefOf $role)" }
    'fit' { $ref = RefOf $cfg.$id.role; if (-not $ref) { throw "no reference for $id ($($cfg.$id.role)): run the refs step" }
      $env:FIT_SAVE_F = Join-Path $root "fitted/$id/F.png"; $env:FIT_LOG = Join-Path $Out "$id-fit.log"; New-Item -ItemType Directory -Force (Split-Path $env:FIT_SAVE_F) | Out-Null
      $own = @($cfg.$id.flags | Where-Object { $_ })
      Write-Output "fit $id ref $ref flags $($own -join ' ')"
      & powershell -NoProfile -File tools/meshy/fit_person.ps1 -Id $id @BASE @own -Ref $ref
      if ($LASTEXITCODE) { throw "fit $id failed" }
      Copy-Item (Join-Path $root "fitted/$id/$id-mid-packed.glb") "models/villager-$id.glb" -Force
      Write-Output ("installed models/villager-{0}.glb {1} KB" -f $id, [int]((Get-Item "models/villager-$id.glb").Length / 1KB)) }
    'shots' { Push-Location tests
      try {
        node ../tools/meshy/game_shots.mts (Join-Path $Out 'shots') village (Spec $id) 2>&1 | Select-Object -Last 4
        $env:SHOT_GATE = '1'; $env:SHOT_SIZE = '1024'; $env:SHOT_DIST = '.45'; $env:SHOT_UP = '.06'
        node ../tools/meshy/game_shots.mts (Join-Path $Out "gate/$id") village (Spec $id) 2>&1 | Select-Object -Last 4
      } finally { Remove-Item Env:SHOT_GATE, Env:SHOT_SIZE, Env:SHOT_DIST, Env:SHOT_UP -ErrorAction SilentlyContinue; Pop-Location } }
    'devices' { Push-Location tests; try { node ../tools/meshy/device_shots.mts (Join-Path $Out 'devices') (Spec $id) 2>&1 | Select-Object -Last 6 } finally { Pop-Location } }
    default { throw "unknown step $what" }
  }
  exit 0
}

switch ($Step) {
  'raw' { foreach ($id in $list) { Heavy @('one', $id, 'raw', "'$Out'") } }
  'refs' { $need = @($list | ForEach-Object { $cfg.$_.role } | Sort-Object -Unique | Where-Object { -not (RefOf $_) })
    Write-Output "references to build: $($need -join ', ')"; foreach ($r in $need) { Heavy @('one', $r, 'ref', "'$Out'") } }
  'fit' { foreach ($id in $list) { Heavy @('one', $id, 'fit', "'$Out'") } }
  'shots' { foreach ($id in $list) { Heavy @('one', $id, 'shots', "'$Out'") } }
  'devices' { foreach ($id in $list) { Heavy @('one', $id, 'devices', "'$Out'") } }
  'audit' { $specs = ($list | ForEach-Object { Spec $_ }) -join ','
    & powershell -NoProfile -Command "& '$root\tools\heavy.ps1' powershell -NoProfile -Command `"Set-Location '$repo\tests'; node ../tools/meshy/audit_villager.mts '$(Join-Path $Out 'audit')' $specs`"" }
  'sheets' { $d = Join-Path $Out 'sheets'; New-Item -ItemType Directory -Force $d | Out-Null
    foreach ($id in $list) { & $PY tools/meshy/review_sheets.py village (Join-Path $Out 'shots') $id (Join-Path $d "$id.jpg") } }
  default { throw "step: raw | refs | fit | audit | shots | devices | sheets" }
}
