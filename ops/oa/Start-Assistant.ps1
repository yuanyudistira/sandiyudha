[CmdletBinding()]
param([ValidateSet('Mock','Personal','Benchmark','Simulated','N005','CA01','Workspace')][string]$Mode = 'Mock')
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path
$exe = Join-Path $root '.venv-oa-client\Scripts\python.exe'
$launch = Join-Path $PSScriptRoot 'launch.py'
if (!(Test-Path -LiteralPath $exe -PathType Leaf)) { throw 'Install the client first.' }
if ($Mode -in @('Personal','Benchmark','N005','CA01','Workspace')) {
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
    $secret = Read-Host 'OpenAI API key for this session' -AsSecureString
    $ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
    try {
        [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr) | & $exe -I -B $launch $Mode
    } finally {
        [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
        $secret.Dispose()
    }
} else {
    & $exe -I -B $launch $Mode
}
if ($LASTEXITCODE) { throw 'Session failed or blocked. No automatic retry.' }
