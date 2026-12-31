[CmdletBinding()]
param(
    [ValidateSet('Offline','Mock','Benchmark','Simulated','N005','CA01','Workspace')][string]$Mode = 'Mock',
    [ValidateRange(1,86400)][int]$IdleSeconds = 1800,
    [ValidateRange(1,86400)][int]$MaxSessionSeconds = 28800
)
if ($IdleSeconds -gt $MaxSessionSeconds) { throw 'IdleSeconds exceeds MaxSessionSeconds.' }
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$exe = Join-Path $root '.venv-oa-client\Scripts\python.exe'
$launch = Join-Path $PSScriptRoot 'launch.py'
if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Install the client first.' }
if ($Mode -in @('Benchmark','N005','CA01','Workspace')) {
    Write-Host "Session limits: idle $IdleSeconds seconds, maximum $MaxSessionSeconds seconds."
    if ($Mode -eq 'Workspace') {
        Write-Host 'Satu sesi OpenAI. Maksimum 105 percobaan, 512 token keluaran per panggilan, estimasi USD 0,25.'
        Write-Host 'CA-01, N001-N100, D1-D4. Teks baru hanya diproses secara lokal.'
        Write-Host 'Kunci digunakan sepanjang sesi dan dilepas saat menutup aplikasi atau menggunakan Emergency stop.'
    } elseif ($Mode -eq 'CA01') {
        Write-Host 'OpenAI GPT-4o mini. CA-01 only. One call, maximum 512 output tokens, estimated USD 0.002 ceiling.'
        Write-Host 'Synthetic example only. One test application, two users, 8 hours and encrypted sessions.'
    } elseif ($Mode -eq 'N005') {
        Write-Host 'OpenAI GPT-4o mini. N005 only. One call, maximum 512 output tokens, estimated USD 0.002 ceiling.'
    } else {
        Write-Host 'OpenAI GPT-4o mini. Approved synthetic corpus only. Up to 105 calls, estimated USD 0.25 ceiling.'
    }
    Write-Host 'The API may retain abuse monitoring logs for up to 30 days. Cancellation cannot retract sent data.'
    Write-Host 'Confirm independent review of the selected synthetic inputs and the approved network controls first.'
    if ((Read-Host 'Type APPROVE-OA to authorize this session') -cne 'APPROVE-OA') { return }
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = $exe
    $info.Arguments = '-I -B "' + $launch + '" ' + $Mode + ' ' + $IdleSeconds + ' ' + $MaxSessionSeconds
    $info.UseShellExecute = $false
    $info.RedirectStandardInput = $true
    $secret = Read-Host 'OpenAI API key for this session' -AsSecureString
    $ptr = [IntPtr]::Zero
    $client = $null
    try {
        $client = [Diagnostics.Process]::Start($info)
        $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
        $client.StandardInput.WriteLine([Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr))
    } finally {
        if ($ptr -ne [IntPtr]::Zero) { [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr) }
        $secret.Dispose()
        if ($client) { $client.StandardInput.Close() }
    }
    try {
        $client.WaitForExit()
        if ($client.ExitCode -ne 0) { throw 'Session failed or blocked. No automatic retry.' }
    } finally { $client.Dispose() }
    return
} else {
    & $exe -I -B $launch $Mode $IdleSeconds $MaxSessionSeconds
}
if ($LASTEXITCODE) { throw 'Session failed or blocked. No automatic retry.' }
