[CmdletBinding()]
param([switch]$ValidateOnly)
$ErrorActionPreference = 'Stop'
$python = Join-Path $PSScriptRoot '..\..\.venv-oa-proxy\Scripts\python.exe'
$probe = Join-Path $PSScriptRoot 'probe.py'
if (!(Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Install the pinned proxy first.' }
if ($ValidateOnly) {
    & $python -B -E -s $probe check
    if ($LASTEXITCODE) { throw 'Gateway validation failed.' }
    return
}
if ($global:OaOfflineGateway) { throw 'An offline launcher already exists in this console.' }
$info = [Diagnostics.ProcessStartInfo]::new()
$info.FileName = $python
$info.Arguments = '-B -E -s "' + $probe + '" offline'
$info.UseShellExecute = $false
$info.RedirectStandardInput = $true
$info.RedirectStandardOutput = $true
$proc = [Diagnostics.Process]::Start($info)
try {
    $line = $proc.StandardOutput.ReadLineAsync()
    if (!$line.Wait(100000) -or !$line.Result.StartsWith('Loopback PASS')) {
        throw 'Startup validation failed.'
    }
    $global:OaOfflineGateway = $proc
    Write-Host 'Offline proxy ready. Run Stop-Gateway.ps1 in this console to stop it.'
} catch {
    $proc.StandardInput.Close()
    $proc.WaitForExit(15000) | Out-Null
    $proc.Dispose()
    throw 'Startup failed.'
}
