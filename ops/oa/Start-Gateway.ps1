[CmdletBinding()]
param([switch]$ValidateOnly)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '..\..\.venv-oa-proxy\Scripts\python.exe'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Install the pinned proxy first.' }
& $python -B -E -s (Join-Path $PSScriptRoot 'probe.py') $(if ($ValidateOnly) { 'check' } else { 'offline' })
if ($LASTEXITCODE) { throw 'Gateway validation failed.' }
