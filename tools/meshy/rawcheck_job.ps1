# (animals-fit, 10 Dec 2026) Look-check renders of raw Meshy animals (render_check.py), one heavy job. Positional only:
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File D:\WorkSpace\sv-animals-fit\tools\meshy\rawcheck_job.ps1 r098,r099"
param([string]$Ids)
$O = 'D:\WorkSpace\meshy\fitted\animals-fit\rawcheck'
$glbs = $Ids.Split(',') | ForEach-Object { "D:\WorkSpace\meshy\raw-models\remesh\$_.glb" }
& 'C:\Users\nguye\tools\blender-4.2.23-windows-x64\blender.exe' -b -P "$PSScriptRoot\render_check.py" -- $O @glbs *> "$O\job-$($Ids.Replace(',','-')).log"
"exit $LASTEXITCODE" | Out-File -Append -Encoding utf8 "$O\job-$($Ids.Replace(',','-')).log"
