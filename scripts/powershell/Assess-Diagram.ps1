param()
$ModuleRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Import-Module (Join-Path $ModuleRoot 'Common.psm1') -Force

$TextExt = @('.mmd', '.puml', '.plantuml', '.txt', '.md')
$ImageExt = @('.png', '.jpg', '.jpeg', '.svg', '.gif')

$ProjectRootArg = Get-ArgValue -ArgList $args -Name '--project-root'
if (-not $ProjectRootArg) { $ProjectRootArg = '.' }
$FileArg = Get-ArgValue -ArgList $args -Name '--file'
$TypeArg = Get-ArgValue -ArgList $args -Name '--type'
if (-not $TypeArg) { $TypeArg = 'other' }

$ProjectRoot = Resolve-ProjectRoot -Path $ProjectRootArg
Assert-InitializedAndProvider -ProjectRoot $ProjectRoot -Command 'assess-diagram'

$AssessmentDir = Join-Path $ProjectRoot '.assess/assessment'
$DiagramsDir = Join-Path $AssessmentDir 'diagrams'
$StatePath = Join-Path $AssessmentDir 'diagrams.state'
$IndexPath = Join-Path $DiagramsDir 'index.json'

$Entries = New-Object System.Collections.Generic.List[hashtable]
if (Test-Path -LiteralPath $StatePath) {
    foreach ($line in Get-Content -LiteralPath $StatePath) {
        if (-not $line) { continue }
        $parts = $line -split [regex]::Escape($TSV_DELIM)
        if ($parts[0] -ne 'DIAGRAM') { continue }
        $Entries.Add(@{
            diagram_id       = $parts[1]
            status           = $parts[2]
            diagram_type     = $parts[3]
            format           = $parts[4]
            stored_path      = $(if ($parts[5]) { ConvertFrom-TsvField $parts[5] } else { $null })
            source_filename  = ConvertFrom-TsvField $parts[6]
            failure_reason   = $(if ($parts[7]) { ConvertFrom-TsvField $parts[7] } else { $null })
            added_at         = $parts[8]
        })
    }
}

$nextId = $Entries.Count + 1
$diagramId = "D-$nextId"
$addedAt = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
$sourceFilename = Split-Path -Leaf $FileArg
$ext = [System.IO.Path]::GetExtension($FileArg).ToLowerInvariant()

if (-not (Test-Path -LiteralPath $FileArg -PathType Leaf)) {
    $entry = @{
        diagram_id = $diagramId; status = 'failed'; diagram_type = $TypeArg; format = 'unknown'
        stored_path = $null; source_filename = $sourceFilename
        failure_reason = 'source file not found'; added_at = $addedAt
    }
} elseif (($TextExt -notcontains $ext) -and ($ImageExt -notcontains $ext)) {
    $entry = @{
        diagram_id = $diagramId; status = 'failed'; diagram_type = $TypeArg; format = 'unknown'
        stored_path = $null; source_filename = $sourceFilename
        failure_reason = 'unsupported file format'; added_at = $addedAt
    }
} else {
    $fmt = if ($TextExt -contains $ext) { 'text' } else { 'image' }
    New-Item -ItemType Directory -Path $DiagramsDir -Force | Out-Null
    $destName = "$diagramId$ext"
    Copy-Item -LiteralPath $FileArg -Destination (Join-Path $DiagramsDir $destName)
    $entry = @{
        diagram_id = $diagramId; status = 'accepted'; diagram_type = $TypeArg; format = $fmt
        stored_path = ".assess/assessment/diagrams/$destName"; source_filename = $sourceFilename
        failure_reason = $null; added_at = $addedAt
    }
}

$Entries.Add($entry)

New-Item -ItemType Directory -Path $DiagramsDir -Force | Out-Null

$stateLines = foreach ($e in $Entries) {
    @(
        'DIAGRAM', $e.diagram_id, $e.status, $e.diagram_type, $e.format,
        (ConvertTo-TsvField $e.stored_path), (ConvertTo-TsvField $e.source_filename),
        (ConvertTo-TsvField $e.failure_reason), $e.added_at
    ) -join $TSV_DELIM
}
Write-AtomicFile -TargetPath $StatePath -Content (($stateLines -join "`n") + "`n")

$jsonEntries = foreach ($e in $Entries) {
    $storedJson = if ($e.stored_path) { '"' + (ConvertTo-JsonString $e.stored_path) + '"' } else { 'null' }
    $failJson = if ($e.failure_reason) { '"' + (ConvertTo-JsonString $e.failure_reason) + '"' } else { 'null' }
    @"
    {
      "diagram_id": "$($e.diagram_id)",
      "status": "$($e.status)",
      "diagram_type": "$($e.diagram_type)",
      "format": "$($e.format)",
      "stored_path": $storedJson,
      "source_filename": "$(ConvertTo-JsonString $e.source_filename)",
      "failure_reason": $failJson,
      "added_at": "$($e.added_at)"
    }
"@
}
$indexContent = "{`n  ""diagrams"": [`n" + ($jsonEntries -join ",`n") + "`n  ]`n}`n"
Write-AtomicFile -TargetPath $IndexPath -Content $indexContent

Add-LogEntry -ProjectRoot $ProjectRoot -Command 'assess-diagram' -Result 'success' -ArtifactPath $entry.stored_path

if ($entry.status -eq 'accepted') {
    Write-JsonOutput ('{{"result": "success", "diagram_id": "{0}", "status": "accepted", "stored_path": "{1}"}}' -f $diagramId, $entry.stored_path)
} else {
    Write-JsonOutput ('{{"result": "success", "diagram_id": "{0}", "status": "failed", "failure_reason": "{1}"}}' -f $diagramId, (ConvertTo-JsonString $entry.failure_reason))
}
exit $EXIT_SUCCESS
