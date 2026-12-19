param([switch]$Remove)
$ErrorActionPreference = 'Stop'
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    throw 'Right-click the Wi-Fi BAT file and choose Run as administrator.'
}
$ruleNames = @('GradeLink-Private-8767', 'GradeLink-Private-8767-1', 'GradeLink-Private-8767-2')
if ($Remove) {
    if ((Read-Host 'Remove the GradeLink-specific firewall rules? [y/N]') -notmatch '^[yY]$') { return }
    foreach ($name in $ruleNames) { Get-NetFirewallRule -Name $name -ErrorAction SilentlyContinue | Remove-NetFirewallRule }
    Write-Host 'GradeLink rules removed.'
    return
}
$native = Join-Path $PSScriptRoot 'GradeLink.exe'
if (Test-Path -LiteralPath $native -PathType Leaf) {
    $programs = @((Resolve-Path -LiteralPath $native).Path)
} else {
    $python = (& py -3 -c 'import sys; print(sys.executable)' | Select-Object -Last 1)
    if ($LASTEXITCODE -ne 0 -or -not $python -or -not (Test-Path -LiteralPath $python -PathType Leaf)) { throw 'Python 3 not found.' }
    $programs = @($python)
    $pythonw = Join-Path (Split-Path -Parent $python) 'pythonw.exe'
    if (Test-Path -LiteralPath $pythonw -PathType Leaf) { $programs += $pythonw }
}
Write-Host 'Adds rules only for these executables, TCP 8767, Private profile and LocalSubnet:'
$programs | ForEach-Object { Write-Host "  $_" }
if ((Read-Host 'Allow GradeLink on your trusted Private network? [y/N]') -notmatch '^[yY]$') { return }
foreach ($name in $ruleNames) { Get-NetFirewallRule -Name $name -ErrorAction SilentlyContinue | Remove-NetFirewallRule }
$i=0
foreach ($program in $programs) {
    $i++
    New-NetFirewallRule -Name "GradeLink-Private-8767-$i" -DisplayName "GradeLink (Private LAN $i)" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 8767 -RemoteAddress LocalSubnet -Profile Private -Program $program -EdgeTraversalPolicy Block | Out-Null
}
Write-Host 'Private-network rules installed. Keep Windows Firewall enabled.'
Get-NetConnectionProfile | Format-Table InterfaceAlias,NetworkCategory
