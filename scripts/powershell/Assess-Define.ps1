param()
$ModuleRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Import-Module (Join-Path $ModuleRoot 'Common.psm1') -Force

$ProjectRootArg = Get-ArgValue -ArgList $args -Name '--project-root'
if (-not $ProjectRootArg) { $ProjectRootArg = '.' }
$Description = Get-ArgValue -ArgList $args -Name '--description'
$Frameworks = Get-ArgValues -ArgList $args -Name '--framework'
$OpenQuestions = Get-ArgValues -ArgList $args -Name '--open-question'
$Answers = Get-ArgValues -ArgList $args -Name '--answer'

$ProjectRoot = Resolve-ProjectRoot -Path $ProjectRootArg
Assert-InitializedAndProvider -ProjectRoot $ProjectRoot -Command 'assess-define'

$AssessmentDir = Join-Path $ProjectRoot '.assess/assessment'
$StatePath = Join-Path $AssessmentDir 'definition.state'
$MdPath = Join-Path $AssessmentDir 'definition.md'

$StateDescription = ''
$StateFrameworks = New-Object System.Collections.Generic.List[string]
$QIds = New-Object System.Collections.Generic.List[string]
$QStatus = New-Object System.Collections.Generic.List[string]
$QText = New-Object System.Collections.Generic.List[string]
$QAnswer = New-Object System.Collections.Generic.List[string]

if (Test-Path -LiteralPath $StatePath) {
    foreach ($line in Get-Content -LiteralPath $StatePath) {
        if (-not $line) { continue }
        $parts = $line -split [regex]::Escape($TSV_DELIM)
        switch ($parts[0]) {
            'DESCRIPTION' { $StateDescription = ConvertFrom-TsvField $parts[1] }
            'FRAMEWORK' { $StateFrameworks.Add((ConvertFrom-TsvField $parts[1])) }
            'QUESTION' {
                $QIds.Add($parts[1])
                $QStatus.Add($parts[2])
                $QText.Add((ConvertFrom-TsvField $parts[3]))
                $QAnswer.Add($(if ($parts.Count -gt 4) { ConvertFrom-TsvField $parts[4] } else { '' }))
            }
        }
    }
}

if ($null -ne $Description) { $StateDescription = $Description }

foreach ($fw in $Frameworks) {
    if ($StateFrameworks -notcontains $fw) { $StateFrameworks.Add($fw) }
}

$nextId = $QIds.Count + 1
# NOTE: loop variable deliberately not named $qtext -- PowerShell variable
# names are case-insensitive, so $qtext and $QText (the List above) would
# be the same variable and the foreach would silently overwrite the list.
foreach ($newQuestionText in $OpenQuestions) {
    $QIds.Add("OQ-$nextId")
    $QStatus.Add('open')
    $QText.Add($newQuestionText)
    $QAnswer.Add('')
    $nextId++
}

foreach ($ans in $Answers) {
    if ($ans -notmatch '=') {
        Write-JsonOutput '{"result": "error", "reason": "invalid_answer_format", "hint": "use OQ-1=text"}'
        exit $EXIT_ERROR
    }
    $eqIndex = $ans.IndexOf('=')
    $qid = $ans.Substring(0, $eqIndex)
    $atext = $ans.Substring($eqIndex + 1)
    $idx = $QIds.IndexOf($qid)
    if ($idx -eq -1) {
        Write-JsonOutput ('{{"result": "error", "reason": "unknown_question_id", "question_id": "{0}"}}' -f (ConvertTo-JsonString $qid))
        exit $EXIT_ERROR
    }
    $QStatus[$idx] = 'resolved'
    $QAnswer[$idx] = $atext
}

if (-not (Test-Path -LiteralPath $AssessmentDir)) {
    New-Item -ItemType Directory -Path $AssessmentDir -Force | Out-Null
}

$stateLines = New-Object System.Collections.Generic.List[string]
$stateLines.Add("DESCRIPTION$TSV_DELIM$(ConvertTo-TsvField $StateDescription)")
foreach ($fw in $StateFrameworks) { $stateLines.Add("FRAMEWORK$TSV_DELIM$(ConvertTo-TsvField $fw)") }
for ($i = 0; $i -lt $QIds.Count; $i++) {
    $stateLines.Add("QUESTION$TSV_DELIM$($QIds[$i])$TSV_DELIM$($QStatus[$i])$TSV_DELIM$(ConvertTo-TsvField $QText[$i])$TSV_DELIM$(ConvertTo-TsvField $QAnswer[$i])")
}
Write-AtomicFile -TargetPath $StatePath -Content (($stateLines -join "`n") + "`n")

$mdLines = New-Object System.Collections.Generic.List[string]
$mdLines.Add('# System Definition')
$mdLines.Add('')
$mdLines.Add($StateDescription)
$mdLines.Add('')
if ($StateFrameworks.Count -gt 0) {
    $mdLines.Add('## Compliance Frameworks')
    foreach ($fw in $StateFrameworks) { $mdLines.Add("- $fw") }
    $mdLines.Add('')
}
$mdLines.Add('## Open Questions')
if ($QIds.Count -eq 0) {
    $mdLines.Add('_None._')
} else {
    # Built via [char]0x2014 rather than a literal em-dash glyph: Windows
    # PowerShell 5.1 reads .ps1 files using the system codepage without a
    # BOM, which mangles non-ASCII literals embedded directly in source.
    $EmDash = [char]0x2014
    for ($i = 0; $i -lt $QIds.Count; $i++) {
        if ($QAnswer[$i]) {
            $mdLines.Add("- **$($QIds[$i])** [$($QStatus[$i])]: $($QText[$i]) $EmDash **Answer**: $($QAnswer[$i])")
        } else {
            $mdLines.Add("- **$($QIds[$i])** [$($QStatus[$i])]: $($QText[$i])")
        }
    }
}
$mdLines.Add('')
Write-AtomicFile -TargetPath $MdPath -Content ($mdLines -join "`n")

Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-define' -Result 'success' -ArtifactPath '.assess/assessment/definition.md'

$oqParts = New-Object System.Collections.Generic.List[string]
for ($i = 0; $i -lt $QIds.Count; $i++) {
    $oqParts.Add(('{{"id": "{0}", "status": "{1}", "question": "{2}"}}' -f $QIds[$i], $QStatus[$i], (ConvertTo-JsonString $QText[$i])))
}
Write-JsonOutput ('{{"result": "success", "definition_path": ".assess/assessment/definition.md", "open_questions": [{0}]}}' -f ($oqParts -join ','))
exit $EXIT_SUCCESS
