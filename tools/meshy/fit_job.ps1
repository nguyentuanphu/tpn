# (animals-fit, 10 Dec 2026) One animal, one heavy job: fit, pack, install in the working copy, close shots, audit.
# Positional arguments only (heavy.ps1 swallows -flags and "--" after it; cmd.exe started from it is refused here):
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File D:\WorkSpace\sv-animals-fit\tools\meshy\fit_job.ps1 <kind> [quick|full|fit] [near.glb]"
# fit: fit and pack only (no shots, no audit). Output: D:\WorkSpace\meshy\fitted\animals-fit\<kind>\ (job.log and the rest)
param([string]$Kind, [string]$Mode = 'quick', [string]$Near = '')
$root = Split-Path (Split-Path $PSScriptRoot)
$O = "D:\WorkSpace\meshy\fitted\animals-fit\$Kind"; New-Item -ItemType Directory -Force $O | Out-Null
$a = @{ Kind = $Kind; Out = $O; Url = 'http://localhost:8803/' }
if ($Mode -ne 'full') { $a.Quick = $true }
if ($Near) { $a.Near = $Near }
if ($Mode -eq 'fit') { $a.FitOnly = $true }
& "$root\tools\meshy\make_animal.ps1" @a *> "$O\job.log"
"exit $LASTEXITCODE" | Out-File -Append -Encoding utf8 "$O\job.log"
