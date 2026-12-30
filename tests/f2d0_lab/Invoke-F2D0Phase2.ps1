#requires -Version 5.1
[CmdletBinding()]
param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Gunakan Windows PowerShell biasa.'
}
$bundle = Join-Path $PSScriptRoot 'F2D0-Phase2'
if (-not (Test-Path -LiteralPath $bundle)) { $bundle = $PSScriptRoot }
$hashes = @{
    accounts = 'BEA4F752C171062E2F759A72D6EE4C50D34A7306319F90553F3621360E26EF62'
    baseline = 'DDCDC79AE64D5ADA6D2D9E36B40C0E3BEAB1222F606450FB82210EAD77AED64C'
    native = '79F6893D40A55FDEA28DCD14ED14412D37FF23AA35BC4596DD8048AA87054620'
    runner = 'A003A7699673B132DEFB65C5EB7B2BDFE3EB3596BCE1CA9A3D31261CC3FA7AF5'
    watch = 'A909DA469155B593F20B6333E292E66EB010865A5A556B605A3CD03E330400B6'
}
$files = @{}
foreach ($key in $hashes.Keys) {
    $file = Join-Path $bundle "$key.py"
    $contents = [IO.File]::ReadAllText($file).Replace([string][char]13,'')
    $sha = [Security.Cryptography.SHA256]::Create()
    try { $digest = [BitConverter]::ToString($sha.ComputeHash([Text.Encoding]::UTF8.GetBytes($contents))).Replace('-','') }
    finally { $sha.Dispose() }
    if ($digest -ne $hashes[$key]) { throw "Hash tidak sesuai: $key" }
    $files[$key] = $contents
}
$repo = 'C:\YY\GIT\sandiyudha\.worktrees\f2d0-windows-storage-security'
$source = [IO.File]::ReadAllText("$repo\src\sandiyudha\knowledge\durable.py").Replace([string][char]13,'')
$roles = 'F2D0Owner','F2D0Adversary'
$config = @{}
foreach ($role in $roles) {
    $config[$role] = [Security.Principal.NTAccount]::new($env:COMPUTERNAME,$role).Translate([Security.Principal.SecurityIdentifier]).Value
}
if ($CheckOnly) { Write-Host 'Bundle OK'; return }

function Start-Worker([string]$Name,[Security.SecureString]$Secret) {
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = "C:\F2D0-Lab\runtime\python-$($config.version)\python.exe"
    $info.WorkingDirectory = [Environment]::SystemDirectory
    $info.Arguments = '-I -S -B -u -c "import base64;exec(base64.b64decode(input()))"'
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.RedirectStandardError = $true
    $info.LoadUserProfile = $true
    $info.UserName = $Name
    $info.Domain = $env:COMPUTERNAME
    $info.Password = $Secret
    $config.role = $Name
    $child = [Diagnostics.Process]::Start($info)
    try {
        $child.StandardInput.WriteLine([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($files.runner)))
        $request = @{config=$config; files=$files; source=$source}
        $payload = $request | ConvertTo-Json -Depth 5 -Compress
        $child.StandardInput.WriteLine([Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($payload)))
        return $child
    } catch {
        $child.StandardInput.Close()
        $child.Dispose()
        throw
    }
}

function Receive-Worker($Child) {
    $line = $Child.StandardOutput.ReadLineAsync()
    if (-not $line.Wait(30000)) { throw 'WORKER_TIMEOUT' }
    if (-not $line.Result) { throw 'MISSING_RESULT' }
    $message = $line.Result | ConvertFrom-Json
    if ($message.kind -eq 'stop') {
        throw "STOP $($message.type) $($message.reason) line=$($message.line) winerror=$($message.winerror)"
    }
    return $message
}

function Save-Event($Message) {
    $record = $Message | ConvertTo-Json -Depth 4 -Compress
    if ($record -match 'S-1-|[A-Za-z]:\\|sd"|password') { throw 'UNSAFE_EVENT' }
    $writer.WriteLine($record)
    $writer.Flush()
    Write-Host $record
}

$secrets = @{}
$writer = $null
$report = Join-Path $PSScriptRoot ("F2D0-events-" + [guid]::NewGuid().ToString('N') + '.jsonl')
try {
    foreach ($role in $roles) { $secrets[$role] = Read-Host "Password lokal $role" -AsSecureString }
    $writer = [IO.StreamWriter]::new([IO.File]::Open($report,'CreateNew','Write','None'))
    foreach ($version in '3.12.13','3.13.14') {
        $config.version = $version
        $config.nonce = [guid]::NewGuid().ToString('N')
        $owner = $peer = $null
        try {
            $peer = Start-Worker $roles[1] $secrets[$roles[1]]
            $ready = Receive-Worker $peer
            if ($ready.case -ne 'profile' -or $ready.pid -ne $peer.Id) { throw 'PEER_START' }
            Save-Event $ready
            $owner = Start-Worker $roles[0] $secrets[$roles[0]]
            do {
                $message = Receive-Worker $owner
                if ($message.kind -eq 'open') {
                    $peer.StandardInput.WriteLine(($message | ConvertTo-Json -Compress))
                    $reply = Receive-Worker $peer
                    if ($reply.kind -ne 'reply' -or $reply.pid -ne $peer.Id) { throw 'PEER_ID' }
                    $owner.StandardInput.WriteLine(($reply | ConvertTo-Json -Compress))
                    continue
                }
                if ($message.kind -ne 'event' -or $message.pid -ne $owner.Id) { throw 'OWNER_ID' }
                Save-Event $message
            } until ($message.case -eq 'complete')
            $peer.StandardInput.WriteLine('{"kind":"finish"}')
            foreach ($worker in $owner,$peer) {
                if (-not $worker.WaitForExit(10000) -or $worker.ExitCode -ne 0) { throw 'WORKER_EXIT' }
            }
        } finally {
            foreach ($worker in $owner,$peer) {
                if ($null -ne $worker) {
                    $worker.StandardInput.Close()
                    $worker.Dispose()
                }
            }
        }
    }
    Save-Event @{kind='complete'; scope='synthetic_controls_only'}
} finally {
    if ($writer) { $writer.Dispose(); Write-Host ([IO.Path]::GetFileName($report)) }
    foreach ($secret in $secrets.Values) { $secret.Dispose() }
}
