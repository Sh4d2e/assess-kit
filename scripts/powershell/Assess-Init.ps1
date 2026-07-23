param()
$ModuleRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Import-Module (Join-Path $ModuleRoot 'Common.psm1') -Force
$AssessKitRoot = Resolve-Path (Join-Path $ModuleRoot '../..')

$ProjectRootArg = Get-ArgValue -ArgList $args -Name '--project-root'
if (-not $ProjectRootArg) { $ProjectRootArg = '.' }

$ProjectRoot = Resolve-ProjectRoot -Path $ProjectRootArg
$AssessDir = Join-Path $ProjectRoot '.assess'

if (Test-Path -LiteralPath $AssessDir) {
    Write-JsonOutput '{"result": "blocked", "reason": "already_initialized", "assess_dir": ".assess"}'
    exit $EXIT_BLOCKED
}

New-Item -ItemType Directory -Path (Join-Path $AssessDir 'integrations') -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $AssessDir 'memory') -Force | Out-Null
New-Item -ItemType Directory -Path (Join-Path $AssessDir 'workflows') -Force | Out-Null
Copy-Item -Path (Join-Path $AssessKitRoot 'scripts') -Destination (Join-Path $AssessDir 'scripts') -Recurse
Copy-Item -Path (Join-Path $AssessKitRoot 'templates/assess-directory/templates') -Destination (Join-Path $AssessDir 'templates') -Recurse

Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-init' -Result 'success' -ArtifactPath '.assess'

Write-JsonOutput '{"result": "success", "assess_dir": ".assess", "created": ["integrations", "memory", "scripts", "templates", "workflows"]}'
exit $EXIT_SUCCESS
