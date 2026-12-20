# Sammelt die GEX-Daten und lädt sie in den Branch "gex-data" deines GitHub-Repos hoch.
# Von dort liest die tägliche Claude-Aufgabe die Levels und schickt dir die Nachricht.
# Wird von der Windows-Aufgabe "GEX-Sammler" aufgerufen (siehe gex_task_windows.ps1).
# Von Hand testen:  powershell -ExecutionPolicy Bypass -File deploy\gex_collect_push.ps1 -Force
param([switch]$Force)

$repo = Split-Path -Parent $PSScriptRoot
$wt   = Join-Path (Split-Path -Parent $repo) "trade-algo-gexdata"   # eigener Ordner nur für die Daten
$log  = Join-Path $repo "data\gex_collect.log"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
Start-Transcript -Path $log -Append | Out-Null
try {
    # Daten-Ordner (git worktree auf Branch gex-data) einmalig anlegen
    if (-not (Test-Path $wt)) {
        git -C $repo fetch -q origin gex-data 2>$null
        if ($LASTEXITCODE -eq 0) {
            git -C $repo worktree add -B gex-data $wt origin/gex-data
        } else {
            git -C $repo worktree add --detach $wt
            git -C $wt checkout -q --orphan gex-data
            git -C $wt rm -rq --cached .
            Get-ChildItem $wt -Force | Where-Object { $_.Name -ne ".git" } | Remove-Item -Recurse -Force
        }
    } else {
        git -C $wt pull -q origin gex-data 2>$null
    }

    # Sammeln (Code aus dem Repo, Daten in den Daten-Ordner)
    Push-Location $repo
    $pyArgs = @("-m", "gexalgo.cboe", "--outdir", (Join-Path $wt "data\gex"))
    if ($Force) { $pyArgs += "--force" }
    python @pyArgs
    $code = $LASTEXITCODE
    Pop-Location
    if ($code -ne 0) { throw "Sammler fehlgeschlagen (Exit $code)" }

    # Hochladen
    git -C $wt add data/gex
    git -C $wt diff --cached --quiet
    if ($LASTEXITCODE -ne 0) {
        git -C $wt commit -q -m ("GEX-Daten " + (Get-Date -Format "yyyy-MM-dd"))
        git -C $wt push -q -u origin gex-data
        if ($LASTEXITCODE -ne 0) { throw "git push fehlgeschlagen - ist GitHub auf diesem PC angemeldet?" }
        Write-Host "Hochgeladen nach Branch gex-data."
    } else {
        Write-Host "Nichts Neues zum Hochladen."
    }
} catch {
    Write-Host "FEHLER: $_"
    exit 1
} finally {
    Stop-Transcript | Out-Null
}
