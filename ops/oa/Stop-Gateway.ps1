$ErrorActionPreference = 'Stop'
$proc = $global:OaOfflineGateway
if (!$proc) { throw 'No offline proxy owned by this console.' }
try {
    $proc.StandardInput.Close()
    if (!$proc.WaitForExit(15000) -or $proc.ExitCode -ne 0) { throw 'Shutdown incomplete.' }
    Write-Host 'Offline gateway stopped.'
} finally {
    $proc.Dispose()
    $global:OaOfflineGateway = $null
}
