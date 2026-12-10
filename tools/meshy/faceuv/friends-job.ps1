# one heavy job for the friends round (run it through heavy.ps1): make.ps1 <id> <steps> for each "id:steps", then try/tone/gate
#   friends-job.ps1 "sol:eyes,build,pack" "try:sol" "tone:sol" "gate:sol"
$env:FACEUV_OUT = 'D:\WorkSpace\meshy\fitted\friends'; $env:FACEUV_SERVER = 'http://localhost:8801/'
$T = 'D:\WorkSpace\sv-faceuv-friends\tools\meshy\faceuv'; Set-Location 'D:\WorkSpace\sv-faceuv-friends'
foreach ($a in $args) {
  $k, $v = $a.Split(':', 2); $t0 = Get-Date
  if ($k -eq 'try') { & powershell -NoProfile -File "$T\try.ps1" $v }
  elseif ($k -eq 'tone') { & powershell -NoProfile -File "$T\tone.ps1" $v }
  elseif ($k -eq 'gate') { & powershell -NoProfile -File "$T\gate.ps1" $v.Split('/')[0] $(if ($v -match '/') { $v.Split('/')[1] } else { 'audit,page' }) }
  else { $log = "$env:FACEUV_OUT\faceuv-$k\make.log"; New-Item -ItemType Directory -Force (Split-Path $log) | Out-Null
         & cmd /c "powershell -NoProfile -File `"$T\make.ps1`" $k $v > `"$log`" 2>&1"; Get-Content $log -Tail 4 }
  "== $a exit $LASTEXITCODE in $([int]((Get-Date) - $t0).TotalSeconds) s"
}
"JOB DONE"
