# (animals-fit, 10 Dec 2026) Phone, tablet and computer shots of fitted animals, one heavy job. Positional arguments only:
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File D:\WorkSpace\sv-animals-fit\tools\meshy\device_job.ps1 <kind>[,<kind>...] <tag>"
param([string]$Kinds, [string]$Tag = 'devices')
$root = Split-Path (Split-Path $PSScriptRoot)
$O = "D:\WorkSpace\meshy\fitted\animals-fit\devices\$Tag"; New-Item -ItemType Directory -Force $O | Out-Null
$env:SV_URL = 'http://localhost:8803/'
Push-Location "$root\tests"
& node ../tools/meshy/device_shots.mts $O $Kinds *> "$O\job.log"
"exit $LASTEXITCODE" | Out-File -Append -Encoding utf8 "$O\job.log"
Pop-Location
