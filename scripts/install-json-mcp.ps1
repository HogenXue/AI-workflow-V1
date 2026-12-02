# Shared user-level JSON MCP driver for Claude, MiniMax Code, WorkBuddy and Antigravity. PowerShell 7+.
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/install-lib.ps1"

$argv = @($args)
if ($argv.Count -eq 0) { exit 2 }
$hostName = [string]$argv[0]
$installHome = if ($env:HOME) { $env:HOME } else { $HOME }
switch ($hostName) {
    'claude' {
        $hostHome = Join-Path $installHome '.claude'
    }
    'minimax' {
        $hostHome = if ($env:MINIMAX_DATA_DIR) { $env:MINIMAX_DATA_DIR }
                    elseif ($env:MAVIS_DATA_DIR) { $env:MAVIS_DATA_DIR }
                    else { Join-Path $installHome '.minimax' }
    }
    'workbuddy' {
        $hostHome = if ($env:CODEBUDDY_CONFIG_DIR) { $env:CODEBUDDY_CONFIG_DIR }
                    else { Join-Path $installHome '.codebuddy' }
    }
    'antigravity' {
        $hostHome = if ($env:ANTIGRAVITY_HOME) { $env:ANTIGRAVITY_HOME }
                    else { Join-Path $installHome '.gemini/config' }
    }
    default { [Console]::Error.WriteLine("ERROR: unsupported JSON MCP host: $hostName"); exit 2 }
}

function Show-Usage {
    if ($hostName -eq 'claude') {
        [Console]::Error.WriteLine('Usage: install-claude-merge.ps1 [--dry-run|--apply] [--mcp-keep|--mcp-overwrite] [--recallium-url URL] [--mem0-url URL] [--mcp-file PATH] [--replace] [--backup-dir PATH] [--interactive]')
        [Console]::Error.WriteLine('       --project-root and --skip-project are accepted for wizard compatibility but ignored; Claude merge is user-level MCP only.')
    } else {
        [Console]::Error.WriteLine("Usage: install-$hostName-merge.ps1 [--dry-run|--apply] [--$hostName-home PATH] [--mcp-file PATH] [--mcp-keep|--mcp-overwrite] [--recallium-url URL] [--mem0-url URL] [--backup-dir PATH] [--interactive]")
    }
}
function Fail-Usage([string]$Message) {
    [Console]::Error.WriteLine("ERROR: $Message")
    Show-Usage
    exit 2
}

$mcpFile = ''
$backupDir = ''
$dryRun = $false
$modeSelected = ''
$policy = 'ask'
$recalliumUrl = ''
$mem0Url = ''
$interactive = $false
for ($i = 1; $i -lt $argv.Count; $i++) {
    $option = [string]$argv[$i]
    switch -Exact ($option) {
        { $_ -in @('--dry-run', '--apply') } {
            if ($modeSelected -and $modeSelected -ne $option) { Fail-Usage '--dry-run and --apply cannot be used together' }
            $modeSelected = $option
            $dryRun = $option -eq '--dry-run'
        }
        '--mcp-keep' { $policy = 'keep' }
        '--mcp-overwrite' { $policy = 'overwrite' }
        '--interactive' { $interactive = $true }
        '--replace' { }
        '--skip-project' {
            if ($hostName -eq 'claude') {
                [Console]::Out.WriteLine('SKIP: --skip-project ignored (Claude merge is user-level MCP only)')
            }
        }
        { $_ -in @('--minimax-home', '--workbuddy-home', '--antigravity-home', '--mcp-file', '--backup-dir', '--recallium-url', '--mem0-url', '--project-root') } {
            if ($i + 1 -ge $argv.Count -or [string]::IsNullOrEmpty([string]$argv[$i + 1]) -or ([string]$argv[$i + 1]).StartsWith('--')) {
                Fail-Usage "$option requires a value"
            }
            $i++
            $value = [string]$argv[$i]
            switch -Exact ($option) {
                "--$hostName-home" {
                    if ($hostName -eq 'claude') { Fail-Usage "unrecognized option: $option" }
                    $hostHome = $value
                }
                '--mcp-file' { $mcpFile = $value }
                '--backup-dir' { $backupDir = $value }
                '--recallium-url' { $recalliumUrl = $value }
                '--mem0-url' { $mem0Url = $value }
                '--project-root' {
                    if ($hostName -eq 'claude') {
                        [Console]::Out.WriteLine('SKIP: Claude merge has no project-scoped steps (project .claude/ is Trellis-managed)')
                    } else {
                        [Console]::Out.WriteLine("SKIP: $hostName merge has no project-scoped steps")
                    }
                }
                default { Fail-Usage "unrecognized option: $option" }
            }
        }
        { $_ -in @('--help', '-h') } { Show-Usage; exit 0 }
        default { Fail-Usage "unrecognized option: $option" }
    }
}

if (-not $mcpFile) {
    if ($hostName -eq 'claude') {
        $mcpFile = if (-not [string]::IsNullOrEmpty($env:CLAUDE_MCP_FILE)) { $env:CLAUDE_MCP_FILE } else { Join-Path $installHome '.claude.json' }
    } elseif ($hostName -eq 'minimax') {
        $mcpFile = Join-Path $hostHome 'mcp.json'
        $nested = Join-Path $hostHome 'mcp/mcp.json'
        if (-not (Test-InstallLibExistsOrLink -Path $mcpFile) -and (Test-InstallLibExistsOrLink -Path $nested)) { $mcpFile = $nested }
    } elseif ($hostName -eq 'antigravity') {
        $mcpFile = Join-Path $hostHome 'mcp_config.json'
    } else {
        $mcpFile = Join-Path $hostHome '.mcp.json'
        $oldFile = Join-Path $hostHome 'mcp.json'
        $legacyFile = Join-Path $installHome '.codebuddy.json'
        if (-not (Test-InstallLibExistsOrLink -Path $mcpFile)) {
            if (Test-InstallLibExistsOrLink -Path $oldFile) { $mcpFile = $oldFile }
            elseif ([IO.Path]::GetFullPath($hostHome) -eq [IO.Path]::GetFullPath((Join-Path $installHome '.codebuddy')) -and (Test-InstallLibExistsOrLink -Path $legacyFile)) { $mcpFile = $legacyFile }
        }
    }
}

$rootDir = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).ProviderPath
$fragmentFile = Join-Path $rootDir "trellis/$hostName/mcp/servers.json"
if (Test-InstallLibExistsOrLink -Path $mcpFile) {
    $item = Get-Item -LiteralPath $mcpFile -Force
    if ($hostName -ne 'claude' -and ($item.PSIsContainer -or $item.LinkType)) {
        [Console]::Error.WriteLine("ERROR: MCP target is not a regular file: $mcpFile")
        exit 1
    }
    if ((Test-Path -LiteralPath $mcpFile) -and ((Resolve-Path -LiteralPath $mcpFile).ProviderPath -eq (Resolve-Path -LiteralPath $fragmentFile).ProviderPath)) {
        if ($hostName -eq 'claude') {
            [Console]::Error.WriteLine("ERROR: Claude MCP target must not be the package MCP fragment: $mcpFile")
        } else {
            [Console]::Error.WriteLine("ERROR: MCP target must not be the package MCP fragment: $mcpFile")
        }
        exit 1
    }
}

if (-not $backupDir) { $backupDir = Join-Path $hostHome '.ai-workflow-backups' }
$backupName = if ($hostName -eq 'claude') { 'claude.json' } else { [IO.Path]::GetFileName($mcpFile) }

$python = Resolve-InstallLibPython
if (-not $python) { [Console]::Error.WriteLine('ERROR: Python is required for MCP merge'); exit 1 }
$mergeArgs = @(
    (Join-Path $PSScriptRoot 'lib/merge_host_mcp.py'),
    '--host', $hostName,
    '--target', $mcpFile,
    '--fragments', $fragmentFile,
    '--policy', $policy,
    '--backup-dir', $backupDir,
    '--backup-name', $backupName
)
if ($recalliumUrl) { $mergeArgs += @('--recallium-url', $recalliumUrl) }
if ($mem0Url) { $mergeArgs += @('--mem0-url', $mem0Url) }
if ($interactive -and (Test-InstallLibStdinTty)) { $mergeArgs += '--interactive' }
if ($dryRun) { $mergeArgs += '--dry-run' }
& $python @mergeArgs
exit $LASTEXITCODE
