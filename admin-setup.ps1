# Run elevated on spectrum: gsudo pwsh -NoProfile -File C:\Users\decha\dev\porthole\admin-setup.ps1
# Makes porthole start at boot (no logon needed) and opens TCP 8737 to the local subnet only.

$py = 'C:\Users\decha\AppData\Local\Programs\Python\Python314\pythonw.exe'

# Stop the running instance so the new one can bind the port.
Stop-ScheduledTask -TaskName 'porthole' -ErrorAction SilentlyContinue

$action = New-ScheduledTaskAction -Execute $py -Argument 'C:\Users\decha\dev\porthole\porthole.py' -WorkingDirectory 'C:\Users\decha\dev\porthole'
$trigger = New-ScheduledTaskTrigger -AtStartup
$principal = New-ScheduledTaskPrincipal -UserId 'SPECTRUM\decha' -LogonType S4U
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew
Register-ScheduledTask -TaskName 'porthole' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Read-only relay status page on :8737 (~/dev/porthole)' -Force | Out-Null

# Port-scoped, LAN-only. Works whether Windows classifies the network as Private or Public.
Get-NetFirewallRule -DisplayName 'porthole 8737' -ErrorAction SilentlyContinue | Remove-NetFirewallRule
New-NetFirewallRule -DisplayName 'porthole 8737' -Direction Inbound -Protocol TCP -LocalPort 8737 -RemoteAddress LocalSubnet -Action Allow -Profile Any | Out-Null

Start-ScheduledTask -TaskName 'porthole'
