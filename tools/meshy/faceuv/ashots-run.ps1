# The pictures for the animals' gate pages, several in ONE heavy job: for each id the face-UV model's close-ups, device
# shots and audit (with its hole atlas), the old model's close-ups and device shots, then aaudit.py and agate.py.
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\ashots-run.ps1 <id+id+...> [new+old+audit+gate]"
# Needs the page server of the game code the animal is drawn with (pets: node tools/meshy/serve.mjs D:/WorkSpace/sv-meshy-pets 8804);
# SV_URL overrides http://localhost:8804/. Output: D:\WorkSpace\meshy\fitted\faceuv-<id>\shots-{new,old}\, gate page
# D:\WorkSpace\meshy\fitted\gate\<id>\index.html.
param([string]$Ids, [string]$Steps = 'new+old+audit+gate')
$ErrorActionPreference = 'Stop'
$py = 'C:\Users\nguye\tools\blender-4.2.23-windows-x64\4.2\python\bin\python.exe'; $t = $PSScriptRoot
$tests = Join-Path $t '..\..\..\tests'
if (-not $env:SV_URL) { $env:SV_URL = 'http://localhost:8804/' }
$do = $Steps -split '[ ,+]+'
foreach ($Id in ($Ids -split '[ ,+]+' | Where-Object { $_ })) {
  $O = "D:\WorkSpace\meshy\fitted\faceuv-$Id"
  $row = Get-Content "$O\model.json" -Raw | ConvertFrom-Json
  $near = "$O\creature-$Id-hd-faceuv-packed.glb"; $far = "$O\creature-$Id-faceuv-packed.glb"
  if (-not (Test-Path $far)) { $far = '-' }
  Push-Location $tests
  try {
    if ($do -contains 'new') { & node ..\tools\meshy\faceuv\ashots.mts "$O\shots-new" $Id $near $far all "$O\bake\hole-atlas.png"; if ($LASTEXITCODE) { throw "shots new $Id" } }
    if ($do -contains 'old') {
      $of = if ($row.oldfar) { $row.oldfar } else { '-' }
      & node ..\tools\meshy\faceuv\ashots.mts "$O\shots-old" $Id $row.old $of all; if ($LASTEXITCODE) { throw "shots old $Id" } }
  } finally { Pop-Location }
  if ($do -contains 'audit') { & $py (Join-Path $t 'aaudit.py') "$O\shots-new"; if ($LASTEXITCODE) { throw "audit $Id" } }
  if ($do -contains 'gate') { & $py (Join-Path $t 'agate.py') $Id; if ($LASTEXITCODE) { throw "gate $Id" } }
  Write-Output "shots $Id done"
}
