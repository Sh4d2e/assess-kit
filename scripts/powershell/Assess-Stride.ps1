param()
$ModuleRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Import-Module (Join-Path $ModuleRoot 'Common.psm1') -Force

$StrideCategories = @('Spoofing', 'Tampering', 'Repudiation', 'Information Disclosure', 'Denial of Service', 'Elevation of Privilege')

$ProjectRootArg = Get-ArgValue -ArgList $args -Name '--project-root'
if (-not $ProjectRootArg) { $ProjectRootArg = '.' }
$FindingsRaw = Get-ArgValues -ArgList $args -Name '--finding'

$ProjectRoot = Resolve-ProjectRoot -Path $ProjectRootArg
Assert-InitializedAndProvider -ProjectRoot $ProjectRoot -Command 'assess-stride'

$AssessmentDir = Join-Path $ProjectRoot '.assess/assessment'
$ElementsState = Join-Path $AssessmentDir 'elements.state'

if (-not (Test-Path -LiteralPath $ElementsState)) {
    Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-stride' -Result 'blocked' -ArtifactPath $null
    Write-JsonOutput '{"result": "blocked", "reason": "elements_missing", "hint": "run assess-review first"}'
    exit $EXIT_BLOCKED
}

$ValidElementIds = New-Object System.Collections.Generic.HashSet[string]
foreach ($line in Get-Content -LiteralPath $ElementsState) {
    $parts = $line -split [regex]::Escape($TSV_DELIM)
    if ($parts[0] -eq 'ELEMENT') { [void]$ValidElementIds.Add($parts[1]) }
}

$Findings = New-Object System.Collections.Generic.List[hashtable]
foreach ($raw in $FindingsRaw) {
    if (-not $raw) { continue }
    $parts = $raw.Split('|', 3)
    if ($parts.Count -ne 3) {
        Write-JsonOutput '{"result": "error", "reason": "invalid_finding_format", "hint": "use element_id|stride_category|potential_risk"}'
        exit $EXIT_ERROR
    }
    $elementId, $strideCategory, $potentialRisk = $parts
    if (-not $ValidElementIds.Contains($elementId)) {
        Write-JsonOutput ('{{"result": "error", "reason": "unknown_element_id", "element_id": "{0}"}}' -f (ConvertTo-JsonString $elementId))
        exit $EXIT_ERROR
    }
    if ($StrideCategories -notcontains $strideCategory) {
        $allowedJson = ($StrideCategories | ForEach-Object { '"' + $_ + '"' }) -join ', '
        Write-JsonOutput ('{{"result": "error", "reason": "invalid_stride_category", "stride_category": "{0}", "allowed": [{1}]}}' -f (ConvertTo-JsonString $strideCategory), $allowedJson)
        exit $EXIT_ERROR
    }
    $Findings.Add(@{ element_id = $elementId; stride_category = $strideCategory; potential_risk = $potentialRisk })
}

$StrideState = Join-Path $AssessmentDir 'stride.state'
$StrideMd = Join-Path $AssessmentDir 'stride-table.md'

$stateLines = foreach ($f in $Findings) {
    @('FINDING', $f.element_id, $f.stride_category, (ConvertTo-TsvField $f.potential_risk), '') -join $TSV_DELIM
}
Write-AtomicFile -TargetPath $StrideState -Content ((@($stateLines) -join "`n") + $(if ($Findings.Count -gt 0) { "`n" } else { '' }))

$mdLines = New-Object System.Collections.Generic.List[string]
$mdLines.Add('# STRIDE Findings')
$mdLines.Add('')
$mdLines.Add('| STRIDE Category | Element | Potential Risk | Notes |')
$mdLines.Add('|---|---|---|---|')
foreach ($f in $Findings) {
    $mdLines.Add("| $($f.stride_category) | $($f.element_id) | $($f.potential_risk) |  |")
}
$mdLines.Add('')
Write-AtomicFile -TargetPath $StrideMd -Content ($mdLines -join "`n")

Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-stride' -Result 'success' -ArtifactPath '.assess/assessment/stride-table.md'

Write-JsonOutput ('{{"result": "success", "stride_table_path": ".assess/assessment/stride-table.md", "finding_count": {0}}}' -f $Findings.Count)
exit $EXIT_SUCCESS
