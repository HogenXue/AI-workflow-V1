Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
. "$PSScriptRoot/install-lib.ps1"
$python = Resolve-InstallLibPython -RequireModule 'yaml'
if (-not $python) { [Console]::Error.WriteLine('ERROR: Python 3.10+ with PyYAML is required'); exit 2 }
& $python (Join-Path $PSScriptRoot 'lib/skill_catalog.py') audit @args
exit $LASTEXITCODE
