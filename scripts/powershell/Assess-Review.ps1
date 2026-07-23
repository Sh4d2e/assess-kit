param()
$ModuleRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Import-Module (Join-Path $ModuleRoot 'Common.psm1') -Force

$ProjectRootArg = Get-ArgValue -ArgList $args -Name '--project-root'
if (-not $ProjectRootArg) { $ProjectRootArg = '.' }
$ElementsRaw = Get-ArgValues -ArgList $args -Name '--element'

$ProjectRoot = Resolve-ProjectRoot -Path $ProjectRootArg
Assert-InitializedAndProvider -ProjectRoot $ProjectRoot -Command 'assess-review'

$AssessmentDir = Join-Path $ProjectRoot '.assess/assessment'
$DefinitionState = Join-Path $AssessmentDir 'definition.state'

if (-not (Test-Path -LiteralPath $DefinitionState)) {
    Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-review' -Result 'blocked' -ArtifactPath $null
    Write-JsonOutput '{"result": "blocked", "reason": "no_definition"}'
    exit $EXIT_BLOCKED
}

$Elements = New-Object System.Collections.Generic.List[hashtable]
$n = 0
foreach ($raw in $ElementsRaw) {
    if (-not $raw) { continue }
    $n++
    $parts = $raw.Split('|', 3)
    if ($parts.Count -ne 3) {
        Write-JsonOutput '{"result": "error", "reason": "invalid_element_format", "hint": "use name|description|source"}'
        exit $EXIT_ERROR
    }
    $Elements.Add(@{
        element_id  = "E-$n"
        name        = $parts[0]
        description = $parts[1]
        source      = $parts[2]
    })
}

$ElementsState = Join-Path $AssessmentDir 'elements.state'
$ElementsMd = Join-Path $AssessmentDir 'elements.md'

$stateLines = foreach ($e in $Elements) {
    @('ELEMENT', $e.element_id, (ConvertTo-TsvField $e.name), (ConvertTo-TsvField $e.description), (ConvertTo-TsvField $e.source)) -join $TSV_DELIM
}
Write-AtomicFile -TargetPath $ElementsState -Content ((@($stateLines) -join "`n") + $(if ($Elements.Count -gt 0) { "`n" } else { '' }))

$mdLines = New-Object System.Collections.Generic.List[string]
$mdLines.Add('# Elements')
$mdLines.Add('')
if ($Elements.Count -eq 0) {
    $mdLines.Add('_No elements identified yet._')
} else {
    foreach ($e in $Elements) {
        $mdLines.Add("## $($e.element_id): $($e.name)")
        $mdLines.Add($e.description)
        $mdLines.Add("**Source**: $($e.source)")
        $mdLines.Add('')
    }
}
Write-AtomicFile -TargetPath $ElementsMd -Content ($mdLines -join "`n")

$openCount = 0
foreach ($line in Get-Content -LiteralPath $DefinitionState) {
    $parts = $line -split [regex]::Escape($TSV_DELIM)
    if ($parts[0] -eq 'QUESTION' -and $parts[2] -eq 'open') { $openCount++ }
}

$warningsJson = '[]'
if ($openCount -gt 0) {
    $warningsJson = '[{{"type": "unresolved_open_questions", "count": {0}}}]' -f $openCount
}

Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-review' -Result 'success' -ArtifactPath '.assess/assessment/elements.md'

Write-JsonOutput ('{{"result": "success", "elements_path": ".assess/assessment/elements.md", "element_count": {0}, "warnings": {1}}}' -f $Elements.Count, $warningsJson)
exit $EXIT_SUCCESS
