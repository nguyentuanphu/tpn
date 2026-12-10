# the face-UV auditor's face pass (tools/meshy/faceuv/audit.mts) against a page server; positional args for heavy.ps1
#   audit.ps1 <out dir> <id> [route: model=glb;...] [what] [server]     route '-' = the models as installed
# villagers: what = 'poses:face,pics,kitviews,villager' and server = the villagers worktree's page server (models.json)
param([string]$Out, [string]$Id, [string]$Route = '-', [string]$Quick = 'poses:face,pics,kitviews', [string]$Server = 'http://localhost:8797/')
$env:SV_URL = $Server
if ($Route -ne '-') { $env:AUDIT_ROUTE = $Route } else { $env:AUDIT_ROUTE = '' }
Set-Location (Join-Path $PSScriptRoot '..\..\..\tests')
& node ../tools/meshy/faceuv/audit.mts $Out $Id $Quick
exit $LASTEXITCODE
