# The face-UV face for animals, several in ONE heavy job: bake, eyes (eye finder, fur fill, moods), build, pack, for the
# near model and (step "far") the light model too.
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\amake.ps1 <id,id,...> [steps]"
# ids and steps: lists joined by + (heavy.ps1 splits a comma list into separate words); steps or 'all': bake,eyes,build,pack,far   ('far' runs bake,eyes,build,pack on the light model too)
# Output: D:\WorkSpace\meshy\fitted\faceuv-<id>\ (bake\, bake-far\, creature-<id>-hd-faceuv[-packed].glb, creature-<id>-faceuv[-packed].glb, make.log)
param([string]$Ids, [string]$Steps = 'all')
$ErrorActionPreference = 'Stop'
$py = 'C:\Users\nguye\tools\blender-4.2.23-windows-x64\4.2\python\bin\python.exe'; $t = $PSScriptRoot
$npx = 'C:\Program Files\nodejs\node_modules\npm\bin\npx-cli.js'
if ($Steps -eq 'all') { $Steps = 'bake,eyes,build,pack,far' }; $do = $Steps -split '[ ,+]+'
function Py($script, $a) { & $py (Join-Path $t $script) @a; if ($LASTEXITCODE -ne 0) { throw "$script failed" } }
foreach ($Id in ($Ids -split '[ ,+]+' | Where-Object { $_ })) {   # (heavy.ps1 hands "a,b" on as "a b")
  $O = "D:\WorkSpace\meshy\fitted\faceuv-$Id"; New-Item -ItemType Directory -Force $O | Out-Null
  $row = & $py (Join-Path $t 'amodel.py') $Id "$O\model.json" | ConvertFrom-Json
  $lods = @(, @('bake', $row.src, "creature-$Id-hd"))
  if ($do -contains 'far' -and $row.far -and (Test-Path $row.far)) { $lods += ,@('bake-far', $row.far, "creature-$Id") }
  foreach ($l in $lods) {
    $D = "$O\$($l[0])"; New-Item -ItemType Directory -Force $D | Out-Null; $out = "$O\$($l[2])-faceuv.glb"; $packed = "$O\$($l[2])-faceuv-packed.glb"
    if (-not (Test-Path $l[1])) { throw "no fitted model $($l[1])" }
    if ($do -contains 'bake') { Py 'abake.py' @($l[1], $D) }
    if ($do -contains 'eyes') { Py 'aeyes.py' @($D, "$O\model.json") }
    if ($do -contains 'build') { Py 'abuild.py' @($l[1], $D, $out, $Id) }
    if ($do -contains 'pack') {
      if (Test-Path $packed) { Remove-Item $packed }
      & node $npx -y gltfpack@0.20.0 -i $out -o $packed -cc -kn -km -ke -vp 12 -vt 12 -vn 6 2>&1 | Out-Null   # (as tools/meshy/make_animal.ps1 packs a pet, -Vt 12)
      if (-not (Test-Path $packed)) { throw "pack failed: $out" }
      "{0} {1} KB" -f $packed, [int]((Get-Item $packed).Length / 1KB) }
  }
  Write-Output "faceuv animal $Id done: $O"
}
