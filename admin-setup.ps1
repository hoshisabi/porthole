$py = 'C:\Users\decha\AppData\Local\Programs\Python\Python314\python.exe'
$action = New-ScheduledTaskAction -Execute $py -Argument 'C:\Users\decha\dev\telescope\telescope.py' -WorkingDirectory 'C:\Users\decha\dev\telescope'
$trigger = New-ScheduledTaskTrigger -AtStartup
$principal = New-ScheduledTaskPrincipal -UserId 'SPECTRUM\decha' -LogonType S4U
$settings = New-ScheduledTaskSettingsSet -ExecutionTimeLimit ([TimeSpan]::Zero) -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1) -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries
Register-ScheduledTask -TaskName 'telescope' -Action $action -Trigger $trigger -Principal $principal -Settings $settings -Description 'Read-only relay status page on :8737 (~/dev/telescope)' -Force | Out-Null
if (-not (Get-NetFirewallRule -DisplayName 'telescope 8737' -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -DisplayName 'telescope 8737' -Direction Inbound -Protocol TCP -LocalPort 8737 -Action Allow -Profile Private | Out-Null
}
Start-ScheduledTask -TaskName 'telescope'
