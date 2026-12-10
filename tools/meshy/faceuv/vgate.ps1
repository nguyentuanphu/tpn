# make.ps1 then gate.ps1 (auditor old and new, then the page) for one or more models, inside ONE heavy job; keep it to
# one or two models a job so other streams get the PC in between (about 25 minutes a villager).
#   powershell -NoProfile -Command "& 'D:\WorkSpace\meshy\tools\heavy.ps1' powershell -NoProfile -File tools\meshy\faceuv\vgate.ps1 'ba,teo' ['steps'] ['gate steps']"
# Quote every comma list in single quotes: unquoted inside -Command, a,b,c is an array and reaches this script as three
# separate arguments (Mai's first rerun ran only 'bake').
param([string]$Ids, [string]$Steps = 'all', [string]$GateSteps = 'audit,page')
$bad = 0
foreach ($i in $Ids.Split(',')) {
  $O = "D:\WorkSpace\meshy\fitted\faceuv-$i"; New-Item -ItemType Directory -Force $O | Out-Null
  if ($Steps -ne 'none') {
    & cmd /c "powershell -NoProfile -File `"$PSScriptRoot\make.ps1`" $i $Steps > `"$O\make.log`" 2>&1"
    "$i make exit $LASTEXITCODE"; if ($LASTEXITCODE -ne 0) { $bad++; continue } }
  & powershell -NoProfile -File "$PSScriptRoot\gate.ps1" $i $GateSteps
  "$i gate exit $LASTEXITCODE"; if ($LASTEXITCODE -ne 0) { $bad++ }
}
exit $bad
