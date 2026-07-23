param()
$ModuleRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Import-Module (Join-Path $ModuleRoot 'Common.psm1') -Force
$AssessKitRoot = Resolve-Path (Join-Path $ModuleRoot '../..')

$ProjectRootArg = Get-ArgValue -ArgList $args -Name '--project-root'
if (-not $ProjectRootArg) { $ProjectRootArg = '.' }
$Provider = Get-ArgValue -ArgList $args -Name '--provider'

$ProjectRoot = Resolve-ProjectRoot -Path $ProjectRootArg

if (-not (Test-Initialized -ProjectRoot $ProjectRoot)) {
    Write-JsonOutput '{"result": "blocked", "reason": "not_initialized"}'
    exit $EXIT_BLOCKED
}

$AllowListPath = Join-Path $AssessKitRoot 'templates/provider-allow-list.json'
$AllowList = Get-Content -LiteralPath $AllowListPath -Raw | ConvertFrom-Json
$Supported = $AllowList.supported_providers

if ($Supported -notcontains $Provider) {
    Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-provider-select' -Result 'blocked' -ArtifactPath $null
    $ListJson = ($Supported | ForEach-Object { '"' + $_ + '"' }) -join ','
    Write-JsonOutput ('{{"result": "blocked", "reason": "unsupported_provider", "supported_providers": [{0}]}}' -f $ListJson)
    exit $EXIT_BLOCKED
}

$SkillMappingSrc = Join-Path $AssessKitRoot "templates/provider-mappings/$Provider"
$SkillMappingDest = Join-Path $ProjectRoot '.claude/skills'
New-Item -ItemType Directory -Path $SkillMappingDest -Force | Out-Null

Get-ChildItem -LiteralPath $SkillMappingSrc -Directory | ForEach-Object {
    $dest = Join-Path $SkillMappingDest $_.Name
    if (Test-Path -LiteralPath $dest) {
        Remove-Item -LiteralPath $dest -Recurse -Force
    }
    Copy-Item -LiteralPath $_.FullName -Destination $dest -Recurse
}

$Ts = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
$ProviderJson = @"
{
  "provider_id": "$Provider",
  "selected_at": "$Ts",
  "skill_mapping_path": ".claude"
}
"@
Write-AtomicFile -TargetPath (Join-Path $ProjectRoot '.assess/integrations/provider.json') -Content $ProviderJson

Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-provider-select' -Result 'success' -ArtifactPath '.assess/integrations/provider.json'

Write-JsonOutput ('{{"result": "success", "provider_id": "{0}", "skill_mapping_path": ".claude"}}' -f $Provider)
exit $EXIT_SUCCESS
