# the new model's close-ups in the darkest skin tone (the tone choice turned on), into faceuv-<id>\shots-tone, ONE heavy job
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\tone.ps1 sol,clara"
param([string]$Ids, [string]$Tone = '#7a4e33')
$env:FACEUV_TONE = $Tone
foreach ($i in $Ids.Split(',')) {
  $O = "$(if ($env:FACEUV_OUT) { $env:FACEUV_OUT } else { 'D:\WorkSpace\meshy\fitted' })\faceuv-$i"; $row = Get-Content "$O\model.json" -Raw | ConvertFrom-Json
  Remove-Item -Recurse -Force "$O\shots-tone" -ErrorAction SilentlyContinue
  & (Join-Path $PSScriptRoot 'shots.ps1') "$O\shots-tone" $(if ($row.name) { $row.name } else { $i }) $row.kind $row.model "$O\$($row.model)-faceuv-packed.glb" 'close' $row.server
  "$i exit $LASTEXITCODE"
}
