param(
    [ValidateSet('Check','Tunnel','Mobile','Firewall')]
    [string]$Action = 'Check'
)
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$config = Get-Content -Raw -LiteralPath (Join-Path $PSScriptRoot 'windows.local.json') | ConvertFrom-Json
$python = (Get-Command python.exe -CommandType Application | Select-Object -First 1).Source
if ($config.sshUser -notmatch '^[a-z_][a-z0-9_-]*$') { throw 'Invalid Ubuntu username' }
$vm = [ipaddress]::Parse($config.vmHost)
$lan = [ipaddress]::Parse($config.host)
if ($vm.AddressFamily -ne 'InterNetwork' -or $lan.AddressFamily -ne 'InterNetwork') {throw 'Expected IPv4 addresses'}
if (!(Get-NetIPAddress -InterfaceAlias $config.interface -IPAddress $lan.IPAddressToString -AddressFamily IPv4)) {throw 'LAN address not assigned'}
& $python -c "import ipaddress as ip,sys; n=ip.IPv4Network(sys.argv[1]); a=ip.IPv4Address(sys.argv[2]); sys.exit(0 if a in n and n.prefixlen>=24 and n.is_private and not a.is_loopback else 1)" $config.subnet $lan.IPAddressToString
if ($LASTEXITCODE -ne 0) {throw 'Use a matching private LAN subnet of /24 or smaller'}
$destination = "$($config.sshUser)@$($vm.IPAddressToString)"
switch ($Action) {
    'Check' {
        & ssh.exe -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=6 $destination 'systemctl is-active pulse && systemctl is-enabled pulse && cat /opt/pulse/VERSION'
        if ($LASTEXITCODE -ne 0) {throw 'Check SSH access and the Pulse service'}
        Write-Output 'Configuration validated. No changes made.'
    }
    'Tunnel' {
        & ssh.exe -N -o StrictHostKeyChecking=yes -o ExitOnForwardFailure=yes -o ServerAliveInterval=30 -L 127.0.0.1:8771:127.0.0.1:8770 $destination
        if ($LASTEXITCODE -ne 0) {throw 'SSH tunnel stopped'}
    }
    'Mobile' {
        Invoke-WebRequest -UseBasicParsing -Uri 'http://127.0.0.1:8771/charts' -TimeoutSec 8 | Out-Null
        $file = Join-Path $root 'mobile.local.json'
        $mobile = @{host=$lan.IPAddressToString;subnet=$config.subnet}
        if (Test-Path -LiteralPath $file) {
            $current = Get-Content -Raw -LiteralPath $file | ConvertFrom-Json
            if ($current.host -ne $mobile.host -or $current.subnet -ne $mobile.subnet) {throw 'Reconcile mobile.local.json with windows.local.json first'}
        } else {
            $mobile | ConvertTo-Json | Set-Content -Encoding ascii -LiteralPath $file
        }
        & $python (Join-Path $root 'mobile_charts.py')
        if ($LASTEXITCODE -ne 0) {throw 'Mobile relay stopped'}
    }
    'Firewall' {
        $name = 'Pulse-ReadOnly-8780'
        if (Get-NetFirewallRule -Name $name -ErrorAction SilentlyContinue) {throw 'Rule exists. Review it before changing it.'}
        New-NetFirewallRule -Name $name -DisplayName 'Pulse mobile public charts only' -Direction Inbound -Action Allow -Protocol TCP -LocalAddress $lan.IPAddressToString -InterfaceAlias $config.interface -LocalPort 8780 -RemoteAddress $config.subnet -Program $python -Profile Public,Private -EdgeTraversalPolicy Block
    }
}
