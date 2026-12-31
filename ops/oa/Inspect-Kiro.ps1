[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$expected = Join-Path $env:LOCALAPPDATA 'Kiro-Cli\kiro-cli.exe'
$installed = Get-Command kiro-cli.exe -CommandType Application -ErrorAction SilentlyContinue |
    Select-Object -First 1
if (!$installed -or $installed.Source -ne $expected) { throw 'Kiro location unverified.' }
$file = Get-Item -LiteralPath $expected
if ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) { throw 'Unexpected CLI link.' }
$version = & $expected --version
if ($LASTEXITCODE -or $version -cne 'kiro-cli 3.14.0') { throw 'Version needs review.' }
$help = (& $expected chat --help) -join [Environment]::NewLine
if ($LASTEXITCODE) { throw 'Help unavailable.' }
$flags = @('--agent','--model','--no-interactive','--trust-tools','--workspace-trust','--output-format')
foreach ($flag in $flags) {
    if (!$help.Contains($flag)) { throw "Missing capability $flag" }
}
[pscustomobject]@{
    Location = '%LOCALAPPDATA%\Kiro-Cli\kiro-cli.exe'
    Version = $version
    Flags = $flags -join ', '
    Execution = 'Mock only'
}
