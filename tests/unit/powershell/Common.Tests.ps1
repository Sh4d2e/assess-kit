BeforeAll {
    $RepoRoot = (Resolve-Path "$PSScriptRoot/../../..").Path
    Import-Module (Join-Path $RepoRoot 'scripts/powershell/Common.psm1') -Force
}

Describe 'Common.psm1' {
    BeforeEach {
        $script:Project = Join-Path $env:TEMP ([System.Guid]::NewGuid().ToString())
        New-Item -ItemType Directory -Path (Join-Path $script:Project '.assess/integrations') -Force | Out-Null
    }

    AfterEach {
        Remove-Item -Recurse -Force $script:Project -ErrorAction SilentlyContinue
    }

    It 'Resolve-ProjectRoot returns the absolute path' {
        (Resolve-ProjectRoot -Path $script:Project) | Should -Be (Resolve-Path $script:Project).ProviderPath
    }

    It 'Resolve-ProjectRoot exits with EXIT_ERROR for a missing directory' {
        { Resolve-ProjectRoot -Path (Join-Path $script:Project 'nope') } | Should -Throw
    }

    It 'Test-Initialized is true when .assess exists' {
        Test-Initialized -ProjectRoot $script:Project | Should -BeTrue
    }

    It 'Test-ProviderSelected is false until provider.json is written' {
        Test-ProviderSelected -ProjectRoot $script:Project | Should -BeFalse
        Set-Content -LiteralPath (Join-Path $script:Project '.assess/integrations/provider.json') -Value '{}'
        Test-ProviderSelected -ProjectRoot $script:Project | Should -BeTrue
    }

    It 'Assert-WithinProject allows paths under .assess' {
        { Assert-WithinProject -ProjectRoot $script:Project -TargetPath (Join-Path $script:Project '.assess/memory/log.jsonl') } | Should -Not -Throw
    }

    It 'Write-AtomicFile leaves no partial file behind' {
        $target = Join-Path $script:Project '.assess/memory/foo.txt'
        Write-AtomicFile -TargetPath $target -Content 'hello'
        Get-Content $target -Raw | Should -Be 'hello'
        (Get-ChildItem (Split-Path $target) -Filter '.tmp.*').Count | Should -Be 0
    }

    It 'Add-LogEntry appends one JSON line with runtime powershell' {
        Add-LogEntry -ProjectRoot $script:Project -Command 'assess-test' -Result 'success' -ArtifactPath 'some/path.md'
        $logPath = Join-Path $script:Project '.assess/memory/log.jsonl'
        $lines = Get-Content $logPath
        $lines.Count | Should -Be 1
        $entry = $lines[0] | ConvertFrom-Json
        $entry.command | Should -Be 'assess-test'
        $entry.runtime | Should -Be 'powershell'
        $entry.result | Should -Be 'success'
    }
}
