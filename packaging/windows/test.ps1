# Prüft das fertige Setup wie ein Nutzer: installieren, starten, erster Download, Video, aktualisieren, entfernen.
# Nur für Wegwerf-Rechner (GitHub Actions): versteckt zeitweise die Microsoft-Laufzeit von Windows.
param([Parameter(Mandatory)][string]$Version)
$ErrorActionPreference = "Stop"
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
$Setup = "$Root\dist\AI-Clips-Setup-$Version.exe"
$Dir = "C:\Test Jörg\AI Clips"       # Leerzeichen und Umlaut im Pfad, wie bei vielen Benutzernamen
$Url = "http://127.0.0.1:8765"
$Shots = "$Root\shots"
New-Item -ItemType Directory -Force $Shots | Out-Null
Add-Type -AssemblyName System.Windows.Forms, System.Drawing

function Step($t) { Write-Host "`n== $t  ($(Get-Date -Format HH:mm:ss))" }
function Assert($ok, $t) { if (-not $ok) { throw "FEHLER: $t" }; Write-Host "ok  $t" }
function Api($path, $body) {
  if ($null -eq $body) { return Invoke-RestMethod "$Url$path" -TimeoutSec 60 }
  Invoke-RestMethod "$Url$path" -Method Post -ContentType "application/json" -TimeoutSec 60 -Body ([Text.Encoding]::UTF8.GetBytes(($body | ConvertTo-Json -Depth 6)))
}
function WaitFor($what, $seconds, [scriptblock]$test) {
  $end = (Get-Date).AddSeconds($seconds)
  while ((Get-Date) -lt $end) { try { $r = & $test; if ($r) { Write-Host "ok  $what"; return $r } } catch {}; Start-Sleep 1 }
  throw "FEHLER: $what (nach $seconds s)"
}
function Shot($name) {
  $b = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
  $bmp = New-Object System.Drawing.Bitmap $b.Width, $b.Height
  $g = [System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen($b.Location, [System.Drawing.Point]::Empty, $b.Size)
  $bmp.Save("$Shots\$name.jpg", [System.Drawing.Imaging.ImageFormat]::Jpeg); $g.Dispose(); $bmp.Dispose()
}
function RunSetup($exe, $more) {
  $p = Start-Process $exe -Wait -PassThru -ArgumentList (@("/VERYSILENT", "/SUPPRESSMSGBOXES", "/NORESTART") + $more)
  Assert ($p.ExitCode -eq 0) "$(Split-Path -Leaf $exe) endet ohne Fehler"
}
function Mine { Get-Process | Where-Object { $_.Path -and $_.Path.StartsWith("$Dir\", "OrdinalIgnoreCase") } }

$Hidden = @()
try {
  # Schlimmster Fall für eSpeak: Umlaut im Pfad und keine kurzen 8.3-Namen (so sind viele Laufwerke eingestellt)
  fsutil 8dot3name set 1 | Out-Null
  Step "Microsoft-Laufzeit verstecken (fehlt auf vielen PCs)"
  foreach ($n in "msvcp140.dll", "msvcp140_1.dll", "vcruntime140.dll", "vcruntime140_1.dll") {
    $f = "$env:SystemRoot\System32\$n"
    if (Test-Path $f) {
      takeown /f $f | Out-Null; icacls $f /grant "*S-1-5-32-544:F" | Out-Null
      try { Rename-Item $f "$n.weg"; $Hidden += $f } catch { Write-Host "nicht versteckt: $n" }
    }
  }
  Write-Host "versteckt: $($Hidden.Count)"

  Step "Assistent ansehen"
  $w = Start-Process $Setup -PassThru -ArgumentList "/LANG=de"
  Start-Sleep 8; Shot "1-assistent"
  Get-Process | Where-Object { $_.Name -like "AI-Clips-Setup*" } | Stop-Process -Force
  Start-Sleep 1

  Step "Installieren"
  RunSetup $Setup @("/LANG=de", "/NOSTART", "/DIR=`"$Dir`"", "/LOG=`"$Shots\setup.log`"")
  $Link = "$env:APPDATA\Microsoft\Windows\Start Menu\Programs\AI Clips.lnk"
  Assert (Test-Path $Link) "Eintrag im Startmenü"
  Assert (Test-Path "$([Environment]::GetFolderPath('Desktop'))\AI Clips.lnk") "Symbol auf dem Desktop"
  $Reg = "HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\{6E1B7C0B-6B0F-4C39-9F0C-2B4A9D5C71AE}_is1"
  Assert ((Get-ItemProperty $Reg).DisplayVersion -eq $Version) "Eintrag unter Installierte Apps"

  Step "Starten wie über das Symbol, ohne fremdes Python oder Node im Pfad"
  $env:Path = "$env:SystemRoot\System32;$env:SystemRoot;$env:SystemRoot\System32\WindowsPowerShell\v1.0"
  $env:AICLIPS_UPDATE_URL = "http://127.0.0.1:8899/releases.json"
  $env:REMOTION_CHROME = $null; $env:CHROME_PATH = $null; $env:PYTHONUTF8 = $null
  Start-Process $Link
  WaitFor "Oberfläche antwortet" 90 { Api "/api/status" } | Out-Null
  WaitFor "Eigenes Fenster ist offen" 60 { Mine | Where-Object { $_.MainWindowTitle -eq "AI Clips" } } | Out-Null
  WaitFor "Seite Einrichtung hat sich geöffnet" 60 { (Api "/api/setup/check" @{}).seen } | Out-Null
  $want = @((Api "/api/setup/check" @{}).items | ForEach-Object { $i = $_; $_.actions | Where-Object { $_.missing -and ($i.need -or $_.auto) } } | ForEach-Object id)
  Write-Host "Vorausgewählt: $($want -join ', ')"
  Start-Sleep 3; Shot "2-erster-start"
  Api "/api/setup/run" @{ ids = $want } | Out-Null      # derselbe Aufruf wie der Knopf „Installieren“
  $t = WaitFor "Einrichtung ist durch" 900 { $r = Api "/api/setup/status" @{}; if ($r.status -ne "läuft") { $r } }
  Write-Host ($t.log -split "`n" | Select-Object -Last 15 | Out-String)
  Assert ($t.status -eq "fertig") "Einrichtung ohne Fehler $($t.error)"
  $c = Api "/api/setup/check" @{}
  $c.items | ForEach-Object { Write-Host ("  {0,-5} {1}: {2}" -f $_.state, $_.name, $_.text) }
  Assert $c.ready "Alle nötigen Punkte sind grün"
  Write-Host ("Belegt: {0:N0} MB" -f ((Get-ChildItem $Dir -Recurse -File -Force | Measure-Object Length -Sum).Sum / 1MB))
  Start-Sleep 4; Shot "3-eingerichtet"

  Step "Probelauf"
  Write-Host "Kurzer Name: $((New-Object -ComObject Scripting.FileSystemObject).GetFolder("$Dir\python").ShortPath)"
  Api "/api/setup/run" @{ ids = @("test") } | Out-Null
  $t = WaitFor "Probelauf ist durch" 300 { $r = Api "/api/setup/status" @{}; if ($r.status -ne "läuft") { $r } }
  Assert ($t.status -eq "fertig") "Probelauf klappt $($t.error)"

  Step "Kurzes deutsches Video"
  Api "/api/render" @{ story = "Der Käse ist weg`nMein Mitbewohner hat meinen Käse gegessen. Jetzt esse ich seine Schokolade."
    profile = "revenge"; language = "de"; voice = "de_thorsten"; visual = "cartoon"; format = "9:16 (Reels, TikTok, Shorts)"; quality = "720p"; captions = $true; speed = ""; parts = "1"; part_seconds = 15 } | Out-Null
  $j = WaitFor "Auftrag ist durch" 600 { $x = @(Api "/api/jobs")[0]; if ($x.status -notin "wartet", "läuft") { $x } }
  if ($j.status -ne "fertig") { Write-Host ($j | ConvertTo-Json -Depth 5) }
  Assert ($j.status -eq "fertig") "Video ist fertig"
  $Videos = "$([Environment]::GetFolderPath('MyVideos'))\AI Clips"
  $mp4 = @(Get-ChildItem $Videos -Recurse -Filter *.mp4)
  Assert ($mp4.Count -ge 1 -and $mp4[0].Length -gt 100KB) "Video liegt in $Videos"
  Copy-Item $mp4[0].FullName "$Shots\video.mp4"

  Step "Ollama laden, entpacken, starten (ohne Modell)"
  $env:PYTHONUTF8 = "1"
  Push-Location $Dir
  & "$Dir\python\python.exe" "$Root\packaging\windows\check_ollama.py"
  $ok = $LASTEXITCODE -eq 0
  Pop-Location
  $env:PYTHONUTF8 = $null
  Assert $ok "Ollama antwortet und lässt sich wieder beenden"

  Step "Aktualisieren über einen nachgestellten Release"
  Set-Content "$Dir\config.local.yaml" "# eigene Einstellung" -Encoding utf8
  $rel = Get-Content "$Dir\release.json" -Raw | ConvertFrom-Json; $rel.version = "0.0.1-beta.1"
  $rel | ConvertTo-Json | Set-Content "$Dir\release.json" -Encoding utf8NoBOM
  $name = Split-Path -Leaf $Setup
  ConvertTo-Json -Depth 6 -InputObject @(@{ tag_name = "v$Version"; draft = $false; prerelease = $true; body = "Test"
      assets = @(@{ name = $name; size = (Get-Item $Setup).Length; browser_download_url = "http://127.0.0.1:8899/$name"
          digest = "sha256:" + (Get-FileHash $Setup -Algorithm SHA256).Hash.ToLower() }) }) | Set-Content "$Root\dist\releases.json" -Encoding utf8NoBOM
  $web = Start-Process "$Root\build\app\python\python.exe" -PassThru -WindowStyle Hidden -ArgumentList "-m", "http.server", "8899", "--bind", "127.0.0.1", "--directory", "`"$Root\dist`""
  WaitFor "Neue Version wird erkannt" 30 { (Api "/api/update_check" @{}).behind -eq 1 } | Out-Null
  $before = (Mine).Id
  Api "/api/update" @{} | Out-Null
  WaitFor "Neue Version läuft" 300 { (Api "/api/status").version -eq $Version } | Out-Null
  WaitFor "Fenster ist wieder offen" 60 { Mine | Where-Object { $_.MainWindowTitle -eq "AI Clips" -and $_.Id -notin $before } } | Out-Null
  Stop-Process $web.Id
  Assert (Test-Path "$Dir\config.local.yaml") "Eigene Einstellungen sind noch da"
  Assert ((Api "/api/setup/check" @{}).ready) "Nach dem Aktualisieren ist alles bereit, nichts wird neu geladen"
  Start-Sleep 3; Shot "4-aktualisiert"

  Step "Fenster schließen beendet alles"
  Mine | Where-Object { $_.MainWindowTitle -eq "AI Clips" } | ForEach-Object { $_.CloseMainWindow() | Out-Null }
  WaitFor "Kein Programmteil läuft mehr" 60 { -not (Mine) } | Out-Null

  Step "Entfernen"
  RunSetup "$Dir\unins000.exe" @()
  WaitFor "Programm ist weg" 60 { -not (Test-Path "$Dir\python") -and -not (Test-Path "$Dir\cartoon") -and -not (Test-Path $Reg) -and -not (Test-Path $Link) } | Out-Null
  Assert (Test-Path $mp4[0].FullName) "Videos sind noch da"
  Assert (Test-Path "$Dir\models") "Stimmen bleiben ohne ausdrückliches Ja erhalten"
  Write-Host "`nALLES BESTANDEN"
} catch {
  Write-Host $_ -ForegroundColor Red
  Shot "fehler"
  Get-ChildItem "$Dir\logs" -ErrorAction SilentlyContinue | ForEach-Object { Write-Host "--- $($_.Name)"; Get-Content $_.FullName -Tail 60 }
  Get-Content "$Shots\setup.log" -Tail 15 -ErrorAction SilentlyContinue
  exit 1
} finally {
  foreach ($f in $Hidden) { Rename-Item "$f.weg" (Split-Path -Leaf $f) -ErrorAction SilentlyContinue }
}
