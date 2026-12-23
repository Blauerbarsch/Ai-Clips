# AI Clips starten (Windows): Oberfläche im Hintergrund starten und das Programmfenster öffnen. Geht das nicht, öffnet sich der Browser.
$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Port = if ($env:AICLIPS_PORT) { $env:AICLIPS_PORT } else { 8765 }
$Url = "http://127.0.0.1:$Port"
function Up { try { Invoke-WebRequest "$Url/api/status" -UseBasicParsing -TimeoutSec 1 | Out-Null; $true } catch { $false } }
if (-not (Up)) {
  if (Test-Path "$Dir\.tools\env.json") {
    $e = Get-Content "$Dir\.tools\env.json" | ConvertFrom-Json
    $env:Path = "$($e.path);$env:Path"; $env:CHROME_PATH = $e.CHROME_PATH; $env:REMOTION_CHROME = $e.REMOTION_CHROME
  }
  $key = "$env:USERPROFILE\.config\ai-clips\api_key"
  if (Test-Path $key) { $env:ANTHROPIC_API_KEY = (Get-Content $key -Raw).Trim() }
  New-Item -ItemType Directory -Force -Path "$Dir\logs" | Out-Null
  Start-Process -WindowStyle Hidden -WorkingDirectory $Dir -FilePath "$Dir\.venv\Scripts\python.exe" `
    -ArgumentList "factory.py", "ui", "--port", $Port -RedirectStandardOutput "$Dir\logs\ui.log" -RedirectStandardError "$Dir\logs\ui.err.log"
  for ($i = 0; $i -lt 40 -and -not (Up); $i++) { Start-Sleep -Milliseconds 500 }
}
$w = Start-Process -PassThru -Wait -WindowStyle Hidden -WorkingDirectory $Dir -FilePath "$Dir\.venv\Scripts\python.exe" `
  -ArgumentList "desktop.py", "--url", $Url -RedirectStandardOutput "$Dir\logs\window.log" -RedirectStandardError "$Dir\logs\window.err.log"
if ($w.ExitCode -ne 0) { Start-Process $Url }
