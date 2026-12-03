# Read-only inventory. Run on the TARGET Windows PC, not automatically on the flashing laptop.
# This script does not change adapters, power settings, firewall, services, or device power state.
$ErrorActionPreference = 'Continue'
Write-Output '=== Timestamp / host ==='
Get-Date -Format o
hostname
Write-Output '=== Physical adapters ==='
Get-NetAdapter -Physical | Format-Table Name, InterfaceDescription, ifIndex, MacAddress, Status, LinkSpeed -AutoSize
Write-Output '=== IP / gateway ==='
Get-NetIPConfiguration | Format-List InterfaceAlias, InterfaceIndex, IPv4Address, IPv4DefaultGateway, DNSServer
Write-Output '=== NIC power management ==='
Get-NetAdapter -Physical | Get-NetAdapterPowerManagement | Format-List *
Write-Output '=== Advanced NIC properties (inspect actual driver-supported options) ==='
Get-NetAdapter -Physical | Get-NetAdapterAdvancedProperty | Format-Table Name, DisplayName, DisplayValue, RegistryKeyword -AutoSize
Write-Output '=== Supported sleep states ==='
powercfg /a
Write-Output '=== Devices currently armed to wake ==='
powercfg /devicequery wake_armed
Write-Output '=== Fast Startup registry value ==='
Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Session Manager\Power' -Name HiberbootEnabled -ErrorAction SilentlyContinue |
    Select-Object HiberbootEnabled
Write-Output '=== Existing remote access services ==='
Get-Service | Where-Object { $_.Name -match 'tailscale|sunshine' -or $_.DisplayName -match 'tailscale|sunshine' } |
    Format-Table Name, DisplayName, Status, StartType -AutoSize
Write-Output '=== Tailscale ==='
$ts = Get-Command tailscale.exe -ErrorAction SilentlyContinue
if ($ts) {
    & $ts.Source status
    & $ts.Source ip -4
} elseif (Test-Path "$env:ProgramFiles\Tailscale\tailscale.exe") {
    & "$env:ProgramFiles\Tailscale\tailscale.exe" status
    & "$env:ProgramFiles\Tailscale\tailscale.exe" ip -4
} else {
    Write-Output 'Tailscale CLI not found; inspect the existing installation rather than assuming it is absent.'
}
