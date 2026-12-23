# AI Clips – Installation unter Windows 10/11 (PowerShell). UNGETESTET.
# Start: Rechtsklick auf install.bat -> "Ausführen" (oder: powershell -ExecutionPolicy Bypass -File install.ps1)
# Optional: -ComfyDir "D:\ComfyUI_windows_portable\ComfyUI"
param([string]$ComfyDir = "$env:USERPROFILE\ComfyUI")
$ErrorActionPreference = "Stop"
$Dir = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Dir
function Step($t) { Write-Host "`n== $t" -ForegroundColor Cyan }
New-Item -ItemType Directory -Force -Path "$Dir\.tools" | Out-Null

Step "Git und ffmpeg (über winget, falls nötig)"
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { winget install --id Git.Git -e --silent --accept-package-agreements --accept-source-agreements }
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) { winget install --id Gyan.FFmpeg -e --silent --accept-package-agreements --accept-source-agreements }

Step "Node.js (in den Programmordner)"
$NodeDir = "$Dir\.tools\node"
if (-not (Test-Path "$NodeDir\node.exe")) {
  $V = "v22.12.0"
  Invoke-WebRequest "https://nodejs.org/dist/$V/node-$V-win-x64.zip" -OutFile "$Dir\.tools\node.zip"
  Expand-Archive "$Dir\.tools\node.zip" -DestinationPath "$Dir\.tools" -Force
  Move-Item "$Dir\.tools\node-$V-win-x64" $NodeDir
  Remove-Item "$Dir\.tools\node.zip"
}
$env:Path = "$NodeDir;$env:Path"
& "$NodeDir\node.exe" -v

Step "Python-Umgebung (uv)"
if (-not (Get-Command uv -ErrorAction SilentlyContinue)) {
  powershell -ExecutionPolicy Bypass -c "irm https://astral.sh/uv/install.ps1 | iex"
  $env:Path = "$env:USERPROFILE\.local\bin;$env:Path"
}
if (-not (Test-Path "$Dir\.venv\Scripts\python.exe")) { uv venv --python 3.12 .venv }
uv pip install --python "$Dir\.venv\Scripts\python.exe" -r requirements.txt

Step "Stimmen-Modelle"
New-Item -ItemType Directory -Force -Path "$Dir\models\piper" | Out-Null
foreach ($f in "kokoro-v1.0.onnx", "voices-v1.0.bin") {
  if (-not (Test-Path "$Dir\models\$f")) {
    Invoke-WebRequest "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f" -OutFile "$Dir\models\$f"
  }
}
& "$Dir\.venv\Scripts\python.exe" -m rvf.tts models
if ($LASTEXITCODE -ne 0) { Write-Host "Deutsche Stimmen konnten nicht geladen werden, das Programm lädt sie im Bereich Stile & Sounds per Klick." }

Step "Renderer (Remotion + Low-Poly)"
Push-Location cartoon; & "$NodeDir\npm.cmd" install --no-audit --no-fund; & "$NodeDir\npx.cmd" remotion browser ensure; Pop-Location
Push-Location lowpoly; & "$NodeDir\npm.cmd" install --no-audit --no-fund; Pop-Location
$Chrome = Get-ChildItem -Recurse -Filter "chrome-headless-shell.exe" "$Dir\cartoon\node_modules\.remotion" -ErrorAction SilentlyContinue | Select-Object -First 1
$ChromePath = if ($Chrome) { $Chrome.FullName } else { "" }
@{ path = $NodeDir; CHROME_PATH = $ChromePath; REMOTION_CHROME = $ChromePath } | ConvertTo-Json | Set-Content -Encoding UTF8 "$Dir\.tools\env.json"

Step "Eigene Einstellungen"
if (-not (Test-Path "$Dir\config.local.yaml")) {
  "# Eigene Einstellungen. Wird beim Aktualisieren nie überschrieben.`n" | Set-Content -Encoding UTF8 "$Dir\config.local.yaml"
}

Step "ComfyUI-Nodes"
if (Test-Path "$ComfyDir\custom_nodes") {
  $link = "$ComfyDir\custom_nodes\ai_clips"
  if (-not (Test-Path $link)) { New-Item -ItemType Junction -Path $link -Target "$Dir\comfyui_nodes" | Out-Null }
  New-Item -ItemType Directory -Force -Path "$ComfyDir\user\default\workflows" | Out-Null
  Copy-Item "$Dir\workflows\comfyui_story_workflow.json" "$ComfyDir\user\default\workflows\AI Clips Story.json" -Force
  Write-Host "Eingerichtet. ComfyUI neu starten, Workflow 'AI Clips Story' öffnen."
} else { Write-Host "ComfyUI nicht gefunden ($ComfyDir) - übersprungen. Anderer Ort: install.ps1 -ComfyDir <Pfad>" }

Step "Startsymbol"
$ws = New-Object -ComObject WScript.Shell
foreach ($target in @([Environment]::GetFolderPath("Desktop"), "$env:APPDATA\Microsoft\Windows\Start Menu\Programs")) {
  $lnk = $ws.CreateShortcut("$target\AI Clips.lnk")
  $lnk.TargetPath = "powershell.exe"
  $lnk.Arguments = "-ExecutionPolicy Bypass -WindowStyle Hidden -File `"$Dir\start.ps1`""
  $lnk.WorkingDirectory = $Dir
  $lnk.IconLocation = "$Dir\assets\icon.ico"
  $lnk.Save()
}
Step "Fertig - Symbol 'AI Clips' auf dem Desktop oder im Startmenü anklicken."
