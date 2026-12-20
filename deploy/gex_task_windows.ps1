# Richtet unter Windows die geplante Aufgabe "GEX-Sammler" ein: Mo–Fr um 22:45 (deutsche Zeit,
# nach Börsenschluss New York) Daten sammeln und in den Branch gex-data hochladen.
# War der PC aus, läuft sie beim nächsten Start nach.
# Ausführen in PowerShell im Repo-Ordner:
#   powershell -ExecutionPolicy Bypass -File deploy\gex_task_windows.ps1
$repo = Split-Path -Parent $PSScriptRoot
$script = Join-Path $PSScriptRoot "gex_collect_push.ps1"
Get-Command python -ErrorAction Stop | Out-Null
Get-Command git -ErrorAction Stop | Out-Null
$action = New-ScheduledTaskAction -Execute "powershell.exe" `
    -Argument "-NoProfile -ExecutionPolicy Bypass -File `"$script`"" -WorkingDirectory $repo
$trigger = New-ScheduledTaskTrigger -Weekly -DaysOfWeek Monday,Tuesday,Wednesday,Thursday,Friday -At 22:45
$settings = New-ScheduledTaskSettingsSet -StartWhenAvailable -ExecutionTimeLimit (New-TimeSpan -Minutes 15)
Register-ScheduledTask -TaskName "GEX-Sammler" -Action $action -Trigger $trigger -Settings $settings -Force | Out-Null
Write-Host "Aufgabe 'GEX-Sammler' eingerichtet (Mo-Fr 22:45)."
Write-Host "Jetzt einmal testen:  powershell -ExecutionPolicy Bypass -File deploy\gex_collect_push.ps1 -Force"
Write-Host "Log: $repo\data\gex_collect.log"
