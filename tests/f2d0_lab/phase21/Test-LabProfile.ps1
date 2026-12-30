#requires -Version 5.1
[CmdletBinding()]
param([switch]$CheckOnly)
$ErrorActionPreference = 'Stop'
$principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) { throw 'Gunakan PowerShell biasa.' }

function Read-PinnedFile($Path, $Expected) {
    $data = [IO.File]::ReadAllBytes($Path)
    $sha = [Security.Cryptography.SHA256]::Create()
    try {
        if ([BitConverter]::ToString($sha.ComputeHash($data)).Replace('-','') -ne $Expected) { throw 'SCRIPT_DIGEST' }
    } finally { $sha.Dispose() }
    return [Convert]::ToBase64String($data)
}

$nativePath = Join-Path $PSScriptRoot 'native.py'
if (-not (Test-Path -LiteralPath $nativePath)) { $nativePath = Join-Path $PSScriptRoot '..\native.py' }
$native = Read-PinnedFile $nativePath '79F6893D40A55FDEA28DCD14ED14412D37FF23AA35BC4596DD8048AA87054620'
$profileCode = Read-PinnedFile "$PSScriptRoot\profile.py" '70F321BD9D02127FD06D0EEAA685512BA5E936BD814BDC34D56E369649F1B962'
$worker = @'
& {
$ErrorActionPreference = 'Stop'
function Get-RuntimeDigest([string]$Root) {
    $stack = [Collections.Generic.Stack[string]]::new()
    $stack.Push($Root)
    $sha = [Security.Cryptography.SHA256]::Create()
    $list = [Collections.Generic.List[string]]::new()
    try {
        while ($stack.Count) {
            $item = $stack.Pop()
            $attr = [IO.File]::GetAttributes($item)
            if ($attr -band [IO.FileAttributes]::ReparsePoint) { throw 'REPARSE' }
            if ($attr -band [IO.FileAttributes]::Directory) {
                foreach ($path in [IO.Directory]::EnumerateFileSystemEntries($item)) { $stack.Push($path) }
                continue
            }
            $stream = [IO.File]::OpenRead($item)
            try { $hash = [BitConverter]::ToString($sha.ComputeHash($stream)).Replace('-','') }
            finally { $stream.Dispose() }
            $list.Add($hash + ' ' + $item.Substring($Root.Length + 1))
        }
        $list.Sort([StringComparer]::Ordinal)
        $bytes = [Text.Encoding]::UTF8.GetBytes(($list -join [char]10))
        return [BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','')
    } finally { $sha.Dispose() }
}
try {
    $pins = @{
        '3.12.13' = '3564AD3CF0DEA178FADBB0717D17E5A6AB23C0D6794CDC6DB01D9D35796B6D20'
        '3.13.14' = 'C8D8A2AC55D7B8FE61085EDBEE3565B1234A09A56D244EDF37E5A789488E782E'
    }
    foreach ($v in $pins.Keys) {
        $root = "C:\F2D0-Lab\runtime\python-$v"
        foreach ($parent in 'C:\F2D0-Lab','C:\F2D0-Lab\runtime',$root) {
            if ([IO.File]::GetAttributes($parent) -band [IO.FileAttributes]::ReparsePoint) { throw 'REPARSE' }
            $acl = Get-Acl -LiteralPath $parent
            foreach ($ace in $acl.GetAccessRules($true,$true,[Security.Principal.SecurityIdentifier])) {
                if ($ace.IdentityReference.Value -in 'S-1-5-18','S-1-5-32-544') { continue }
                if ($ace.AccessControlType -ne 'Allow' -or [int]$ace.FileSystemRights -ne 1179817) { throw 'ACL' }
            }
        }
        if ((Get-RuntimeDigest $root) -ne $pins[$v]) { throw 'RUNTIME_DIGEST' }
    }
    $loader = 'import sys,types,base64; n=types.ModuleType(''native'');sys.modules[''native'']=n;exec(base64.b64decode(input()),n.__dict__);exec(base64.b64decode(input()))'
    @('NATIVE_SOURCE','PROFILE_SOURCE') | & 'C:\F2D0-Lab\runtime\python-3.12.13\python.exe' -I -B -S -c $loader 'LAB_ROLE' 'LAB_SID'
    exit $LASTEXITCODE
} catch {
    if ($_.Exception.Message -in 'RUNTIME_DIGEST','REPARSE','ACL') { Write-Output $_.Exception.Message }
    exit 91
}
}
'@
$worker = $worker.Replace('NATIVE_SOURCE',$native).Replace('PROFILE_SOURCE',$profileCode)
$null = [scriptblock]::Create($worker)
if ($CheckOnly) { Write-Host 'Profile bundle OK'; return }
foreach ($role in 'F2D0Owner','F2D0Adversary') {
    $sid = [Security.Principal.NTAccount]::new($env:COMPUTERNAME,$role).Translate([Security.Principal.SecurityIdentifier])
    $info = [Diagnostics.ProcessStartInfo]::new()
    $info.FileName = "$env:SystemRoot\System32\WindowsPowerShell\v1.0\powershell.exe"
    $info.Arguments = '-NoProfile -NonInteractive -Command -'
    $info.WorkingDirectory = [Environment]::SystemDirectory
    $info.UseShellExecute = $false
    $info.CreateNoWindow = $true
    $info.RedirectStandardInput = $true
    $info.RedirectStandardOutput = $true
    $info.LoadUserProfile = $true
    $info.UserName = $role
    $info.Domain = $env:COMPUTERNAME
    $secret = Read-Host "Password lokal $role" -AsSecureString
    try {
        $info.Password = $secret
        $process = [Diagnostics.Process]::Start($info)
    } finally { $secret.Dispose() }
    try {
        $output = $process.StandardOutput.ReadToEndAsync()
        $process.StandardInput.WriteLine($worker.Replace('LAB_ROLE',$role).Replace('LAB_SID',$sid.Value))
        $process.StandardInput.WriteLine()
        $process.StandardInput.Close()
        if (-not $process.WaitForExit(120000) -or -not $output.Wait(5000)) { throw 'TIMEOUT' }
        Write-Output $output.Result.Trim()
        if ($process.ExitCode -ne 0 -or ($output.Result | ConvertFrom-Json).role -ne $role) { throw 'CHECK_FAILED' }
    } finally { $process.Dispose() }
}
