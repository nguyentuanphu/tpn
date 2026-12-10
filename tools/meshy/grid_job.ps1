# (animals-fit, 10 Dec 2026) One animal's grid views (for joints by hand), one heavy job. Positional arguments only:
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File D:\WorkSpace\sv-animals-fit\tools\meshy\grid_job.ps1 <kind>"
param([string]$Kind)
$root = Split-Path (Split-Path $PSScriptRoot)
$O = "D:\WorkSpace\meshy\fitted\animals-fit\grid"; New-Item -ItemType Directory -Force $O | Out-Null
$B = 'C:\Users\nguye\tools\blender-4.2.23-windows-x64\blender.exe'
& $B -b -P "$root\tools\meshy\grid_views.py" -- $Kind "D:\WorkSpace\meshy\raw-models\remesh\$Kind.glb" $O *> "$O\$Kind.log"
& 'D:\WorkSpace\meshy\tools\pyenv\Scripts\python.exe' "$root\tools\meshy\grid_draw.py" $O $Kind "$root\tools\meshy\animal_joints\$Kind.json" *>> "$O\$Kind.log"
"exit $LASTEXITCODE" | Out-File -Append -Encoding utf8 "$O\$Kind.log"
