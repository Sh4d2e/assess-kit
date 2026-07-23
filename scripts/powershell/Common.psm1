Set-StrictMode -Version Latest

$script:EXIT_SUCCESS = 0
$script:EXIT_ERROR = 1
$script:EXIT_BLOCKED = 2

# Field delimiter for internal *.state TSV-like files. Kept identical to the
# Bash/Python delimiter (ASCII Unit Separator, not a tab) purely for
# cross-runtime file compatibility -- see common.sh for why Bash requires it.
$script:TSV_DELIM = [char]0x1f

function Resolve-ProjectRoot {
    param([Parameter(Mandatory)][string]$Path)
    try {
        return (Resolve-Path -LiteralPath $Path -ErrorAction Stop).ProviderPath
    } catch {
        Write-Error "ERROR: project root '$Path' does not exist"
        exit $script:EXIT_ERROR
    }
}

function Assert-WithinProject {
    param(
        [Parameter(Mandatory)][string]$ProjectRoot,
        [Parameter(Mandatory)][string]$TargetPath
    )
    $dir = Split-Path -Parent $TargetPath
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    $resolvedDir = (Resolve-Path -LiteralPath $dir).ProviderPath
    $resolved = Join-Path $resolvedDir (Split-Path -Leaf $TargetPath)
    $assessRoot = Join-Path $ProjectRoot '.assess'
    $claudeRoot = Join-Path $ProjectRoot '.claude'
    if ($resolved.StartsWith($assessRoot, [System.StringComparison]::OrdinalIgnoreCase) -or
        $resolved.StartsWith($claudeRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
        return
    }
    Write-Error "ERROR: refusing to write outside .assess/ or .claude/: $resolved"
    exit $script:EXIT_ERROR
}

function Test-Initialized {
    param([Parameter(Mandatory)][string]$ProjectRoot)
    return Test-Path -LiteralPath (Join-Path $ProjectRoot '.assess')
}

function Test-ProviderSelected {
    param([Parameter(Mandatory)][string]$ProjectRoot)
    return Test-Path -LiteralPath (Join-Path $ProjectRoot '.assess/integrations/provider.json')
}

function Assert-InitializedAndProvider {
    param(
        [Parameter(Mandatory)][string]$ProjectRoot,
        [Parameter(Mandatory)][string]$Command
    )
    if (-not (Test-Initialized -ProjectRoot $ProjectRoot)) {
        Write-JsonOutput '{"result": "blocked", "reason": "not_initialized"}'
        exit $script:EXIT_BLOCKED
    }
    if (-not (Test-ProviderSelected -ProjectRoot $ProjectRoot)) {
        Add-LogEntry -ProjectRoot $ProjectRoot -Command $Command -Result 'blocked' -ArtifactPath $null
        Write-JsonOutput '{"result": "blocked", "reason": "provider_not_selected"}'
        exit $script:EXIT_BLOCKED
    }
}

function Write-AtomicFile {
    param(
        [Parameter(Mandatory)][string]$TargetPath,
        [Parameter(Mandatory)][string]$Content
    )
    $dir = Split-Path -Parent $TargetPath
    if (-not (Test-Path -LiteralPath $dir)) {
        New-Item -ItemType Directory -Path $dir -Force | Out-Null
    }
    $tmp = Join-Path $dir (".tmp.$([System.Guid]::NewGuid().ToString('N'))")
    # -Encoding utf8 (Windows PowerShell 5.1) writes a BOM, which Bash/Python
    # do not -- write via .NET directly with a BOM-less UTF8Encoding so all
    # three runtimes produce byte-identical files.
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::WriteAllText($tmp, $Content, $utf8NoBom)
    Move-Item -LiteralPath $tmp -Destination $TargetPath -Force
}

function ConvertTo-JsonString {
    param([string]$Value)
    if ($null -eq $Value) { return '' }
    $escaped = $Value -replace '\\', '\\\\' -replace '"', '\"' -replace "`r", '\r' -replace "`n", '\n' -replace "`t", '\t'
    return $escaped
}

function Add-LogEntry {
    param(
        [Parameter(Mandatory)][string]$ProjectRoot,
        [Parameter(Mandatory)][string]$Command,
        [Parameter(Mandatory)][string]$Result,
        [string]$ArtifactPath
    )
    $ts = (Get-Date).ToUniversalTime().ToString('yyyy-MM-ddTHH:mm:ssZ')
    $artifactJson = 'null'
    if ($ArtifactPath) {
        $artifactJson = '"' + (ConvertTo-JsonString $ArtifactPath) + '"'
    }
    $line = '{{"timestamp":"{0}","command":"{1}","runtime":"powershell","result":"{2}","artifact_path":{3}}}' -f `
        $ts, (ConvertTo-JsonString $Command), (ConvertTo-JsonString $Result), $artifactJson
    $memoryDir = Join-Path $ProjectRoot '.assess/memory'
    if (-not (Test-Path -LiteralPath $memoryDir)) {
        New-Item -ItemType Directory -Path $memoryDir -Force | Out-Null
    }
    # See Write-AtomicFile: avoid Add-Content's BOM-on-create behavior so
    # log.jsonl bytes match what Bash/Python would produce for the same line.
    $logPath = Join-Path $memoryDir 'log.jsonl'
    $utf8NoBom = New-Object System.Text.UTF8Encoding($false)
    [System.IO.File]::AppendAllText($logPath, $line + "`n", $utf8NoBom)
}

function Write-JsonOutput {
    param([Parameter(Mandatory)][string]$Json)
    Write-Output $Json
}

# Get-ArgValue ARGS '--flag' -> single value following the first occurrence of --flag, or $null
function Get-ArgValue {
    param(
        [Parameter(Mandatory)][AllowEmptyCollection()][string[]]$ArgList,
        [Parameter(Mandatory)][string]$Name
    )
    for ($i = 0; $i -lt $ArgList.Count; $i++) {
        if ($ArgList[$i] -eq $Name -and ($i + 1) -lt $ArgList.Count) {
            return $ArgList[$i + 1]
        }
    }
    return $null
}

# Get-ArgValues ARGS '--flag' -> array of all values following every occurrence of --flag
function Get-ArgValues {
    param(
        [Parameter(Mandatory)][AllowEmptyCollection()][string[]]$ArgList,
        [Parameter(Mandatory)][string]$Name
    )
    $values = @()
    for ($i = 0; $i -lt $ArgList.Count; $i++) {
        if ($ArgList[$i] -eq $Name -and ($i + 1) -lt $ArgList.Count) {
            $values += $ArgList[$i + 1]
        }
    }
    return , $values
}

function ConvertTo-TsvField {
    param([string]$Value)
    if ($null -eq $Value) { return '' }
    return ($Value -replace '\\', '\\\\' -replace "`t", '\t' -replace "`n", '\n')
}

function ConvertFrom-TsvField {
    param([string]$Value)
    if ($null -eq $Value) { return '' }
    $sb = New-Object System.Text.StringBuilder
    $i = 0
    while ($i -lt $Value.Length) {
        $ch = $Value[$i]
        if ($ch -eq '\' -and ($i + 1) -lt $Value.Length) {
            $nxt = $Value[$i + 1]
            if ($nxt -eq 'n') { [void]$sb.Append("`n"); $i += 2; continue }
            if ($nxt -eq 't') { [void]$sb.Append("`t"); $i += 2; continue }
            if ($nxt -eq '\') { [void]$sb.Append('\'); $i += 2; continue }
        }
        [void]$sb.Append($ch)
        $i++
    }
    return $sb.ToString()
}

Export-ModuleMember -Function * -Variable EXIT_SUCCESS, EXIT_ERROR, EXIT_BLOCKED, TSV_DELIM
