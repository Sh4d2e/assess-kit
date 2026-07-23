param()
$ModuleRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Import-Module (Join-Path $ModuleRoot 'Common.psm1') -Force

$ProjectRootArg = Get-ArgValue -ArgList $args -Name '--project-root'
if (-not $ProjectRootArg) { $ProjectRootArg = '.' }
$PrinciplesFile = Get-ArgValue -ArgList $args -Name '--principles-file'
$PrinciplesInline = Get-ArgValue -ArgList $args -Name '--principles'
$Bump = Get-ArgValue -ArgList $args -Name '--bump'
if (-not $Bump) { $Bump = 'patch' }

$ProjectRoot = Resolve-ProjectRoot -Path $ProjectRootArg

if (-not (Test-Initialized -ProjectRoot $ProjectRoot)) {
    Write-JsonOutput '{"result": "blocked", "reason": "not_initialized"}'
    exit $EXIT_BLOCKED
}

if (-not $PrinciplesFile -and -not $PrinciplesInline) {
    Write-JsonOutput '{"result": "error", "reason": "missing_principles", "hint": "pass --principles or --principles-file"}'
    exit $EXIT_ERROR
}

if ($PrinciplesFile) {
    $PrinciplesContent = Get-Content -LiteralPath $PrinciplesFile -Raw
} else {
    $PrinciplesContent = $PrinciplesInline
}

$ConstitutionPath = Join-Path $ProjectRoot '.assess/memory/constitution.md'

$Version = '1.0.0'
if (Test-Path -LiteralPath $ConstitutionPath) {
    $existing = Get-Content -LiteralPath $ConstitutionPath -Raw
    if ($existing -match '\*\*Version\*\*: (\d+)\.(\d+)\.(\d+)') {
        $vMajor = [int]$Matches[1]; $vMinor = [int]$Matches[2]; $vPatch = [int]$Matches[3]
        switch ($Bump) {
            'major' { $vMajor++; $vMinor = 0; $vPatch = 0 }
            'minor' { $vMinor++; $vPatch = 0 }
            default { $vPatch++ }
        }
        $Version = "$vMajor.$vMinor.$vPatch"
    }
}

$Today = (Get-Date).ToUniversalTime().ToString('yyyy-MM-dd')
$Content = "$PrinciplesContent`n`n**Version**: $Version | **Last Amended**: $Today`n"
Write-AtomicFile -TargetPath $ConstitutionPath -Content $Content

$AssessmentDir = Join-Path $ProjectRoot '.assess/assessment'
$Downstream = @()
foreach ($name in @('definition.md', 'elements.md', 'stride-table.md')) {
    if (Test-Path -LiteralPath (Join-Path $AssessmentDir $name)) {
        $Downstream += $name
    }
}

Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-constitution' -Result 'success' -ArtifactPath '.assess/memory/constitution.md'

$DownstreamJson = ($Downstream | ForEach-Object { '"' + $_ + '"' }) -join ','
Write-JsonOutput ('{{"result": "success", "constitution_path": ".assess/memory/constitution.md", "version": "{0}", "downstream_artifacts_warning": [{1}]}}' -f $Version, $DownstreamJson)
exit $EXIT_SUCCESS
