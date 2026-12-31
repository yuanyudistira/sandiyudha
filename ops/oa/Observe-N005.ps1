param([int]$ClientPid,[int]$ProxyPid)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
try {
    $ids = @($ClientPid,$ProxyPid)
    $proxyIds = @($ProxyPid)
    foreach ($parent in @($ClientPid,$ProxyPid)) {
        $children = Get-CimInstance Win32_Process -Filter "ParentProcessId=$parent AND Name='python.exe'" -Property ProcessId
        if ($children) {
            $ids += @($children.ProcessId)
            if ($parent -eq $ProxyPid) { $proxyIds += @($children.ProcessId) }
        }
    }
    $approved = @([System.Net.Dns]::GetHostAddresses('api.openai.com') | ForEach-Object { $_.IPAddressToString })
    if (!$approved.Count) { throw 'DNS' }
    $samples = 0
    $upstream = 0
    $listener = $false
    $buf = [byte[]]::new(1)
    $pending = [Console]::OpenStandardInput().ReadAsync($buf,0,1)
    do {
        if ($pending.IsCompleted) { break }
        $errors = @()
        $rows = @(Get-NetTCPConnection -OwningProcess $ids -ErrorAction SilentlyContinue -ErrorVariable errors)
        if ($pending.IsCompleted) { break }
        foreach ($issue in $errors) {
            if ($issue.FullyQualifiedErrorId -notlike 'CmdletizationQuery_NotFound_OwningProcess*') {
                throw 'Observation'
            }
        }
        $bound = $false
        foreach ($row in $rows) {
            if ($row.State -eq 'Listen') {
                if ($row.LocalAddress -ne '127.0.0.1' -or $row.LocalPort -ne 4000) { throw 'Bind' }
                if ($row.OwningProcess -notin $proxyIds) { throw 'Bind' }
                $bound = $true
            } elseif ($row.RemoteAddress -eq '127.0.0.1' -and ($row.LocalPort -eq 4000 -or $row.RemotePort -eq 4000)) {
                continue
            } elseif ($row.RemoteAddress -eq '127.0.0.1' -and $row.LocalAddress -eq '127.0.0.1' -and
                $row.OwningProcess -in $proxyIds -and $row.State -eq 'Established' -and
                @($rows | Where-Object {
                    $_.OwningProcess -eq $row.OwningProcess -and $_.State -eq 'Established' -and
                    $_.LocalAddress -eq '127.0.0.1' -and $_.RemoteAddress -eq '127.0.0.1' -and
                    $_.LocalPort -eq $row.RemotePort -and $_.RemotePort -eq $row.LocalPort
                }).Count -eq 1) {
                # Windows asyncio wakeup socket pair, both ends in the proxy process.
                continue
            } elseif ($row.RemotePort -eq 443 -and $row.RemoteAddress -in $approved -and $row.OwningProcess -in $proxyIds) {
                $upstream++
            } elseif ($row.State -ne 'Bound') {
                throw 'Destination'
            }
        }
        $samples++
        if ($listener -and !$bound) { throw 'Listener' }
        if ($bound) {
            $listener = $true
            [Console]::WriteLine('BOUND')
        } else { [Console]::WriteLine('WAIT') }
        Start-Sleep -Milliseconds 100
    } while ($true)
    [Console]::WriteLine("SAMPLES $samples HTTPS $upstream")
} catch {
    $reason = switch ($_.Exception.Message) {
        'DNS' { 'DNS' }
        'Observation' { 'EMPTY' }
        'Bind' { 'BIND' }
        'Destination' { 'DESTINATION' }
        'Listener' { 'LISTENER' }
        default { 'SYSTEM' }
    }
    [Console]::WriteLine("OBSERVATION_FAILED $reason")
    exit 1
}
