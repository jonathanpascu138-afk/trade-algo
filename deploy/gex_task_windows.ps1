# Richtet unter Windows eine geplante Aufgabe ein, die Mo–Fr um 22:45 (deutsche Zeit,
# = nach Börsenschluss New York) die GEX-Daten sammelt. War der PC aus, läuft sie beim nächsten Start.
# Ausführen in PowerShell im Repo-Ordner:
#   powershell -ExecutionPolicy Bypass -File deploy\gex_task_windows.ps1
$repo = Split-Path -Parent $PSScriptRoot
$py = (Get-Command python -ErrorAction Stop).Source
$action = New-ScheduledTaskAction -Execute $py -Argument "-m gexalgo.cboe" -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 22:45
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 10)
Register-ScheduledTask -TaskName "GEX-Sammler" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Aufgabe 'GEX-Sammler' eingerichtet. Test jetzt:  python -m gexalgo.cboe --force"
Write-Host "Daten landen in $repo\data\gex"
