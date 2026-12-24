# Baut dist\AI-Clips-Setup-<Version>.exe. Läuft in GitHub Actions (windows-latest) oder auf einem Windows-PC mit Git, Python und Inno Setup 6.
param([Parameter(Mandatory)][string]$Version, [string]$Repo = "blauerbarsch/ai-clips")
$ErrorActionPreference = "Stop"
$PSNativeCommandUseErrorActionPreference = $true
$env:PYTHONUTF8 = "1"
$Root = (Resolve-Path "$PSScriptRoot\..\..").Path
Set-Location $Root
$App = "$Root\build\app"
Remove-Item -Recurse -Force build, dist -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force $App, dist | Out-Null

Write-Host "== Programmdateien (nur eingecheckte)"
git archive --format=zip -o build\src.zip HEAD
Expand-Archive build\src.zip $App
foreach ($x in "tests", "packaging", ".github", "scripts", "clay", "blender", "examples", "install.sh", "install.ps1", "install.bat", "start.sh", "start.ps1", "start.bat", ".gitignore") {
  Remove-Item -Recurse -Force "$App\$x" -ErrorAction SilentlyContinue
}
Copy-Item packaging\LIZENZEN.md $App

Write-Host "== Python mit allen Paketen"
python -m pip install -q uv
uv python install 3.12 --install-dir build\py
$Src = Get-ChildItem build\py -Directory | Where-Object { -not $_.LinkType -and (Test-Path "$($_.FullName)\python.exe") } | Select-Object -First 1
Copy-Item -Recurse $Src.FullName "$App\python"
$Py = "$App\python\python.exe"
Remove-Item "$App\python\Lib\EXTERNALLY-MANAGED" -ErrorAction SilentlyContinue   # eigene Kopie, „Reparieren“ darf darin installieren
uv pip install --python $Py -r requirements.txt uv msvc-runtime
# Microsoft-Laufzeit neben python.exe: viele PCs haben sie nicht, ONNX Runtime braucht sie
Get-ChildItem "$App\python" -Recurse -Include msvcp140*.dll, vcruntime140*.dll, concrt140.dll | ForEach-Object {
  if (-not (Test-Path "$App\python\$($_.Name)")) { Copy-Item $_.FullName "$App\python" }
}
Remove-Item -Recurse -Force "$App\python\Lib\test", "$App\python\tcl", "$App\python\Lib\idlelib", "$App\python\Lib\tkinter" -ErrorAction SilentlyContinue
if (-not (Test-Path "$App\python\msvcp140.dll")) { throw "msvcp140.dll fehlt" }

Write-Host "== Version und Node.js"
@{ version = $Version; repo = $Repo; commit = (git rev-parse --short HEAD); date = (git log -1 --format=%cd --date=format:%d.%m.%Y) } |
  ConvertTo-Json | Set-Content -Encoding utf8NoBOM "$App\release.json"
Push-Location $App
& $Py -c "from rvf import setup; import os; setup.do_node(setup.Task(['node']), os.getcwd(), {})"
Pop-Location
if (-not (Test-Path "$App\.tools\node\node.exe")) { throw "Node.js fehlt" }
Remove-Item "$App\.tools\env.json"      # enthält Pfade dieses Rechners
Get-ChildItem $App -Recurse -Directory -Filter __pycache__ | Remove-Item -Recurse -Force

Write-Host "== Setup"
$Iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $Iscc) { choco install innosetup -y --no-progress | Out-Null; $Iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
$Num = (($Version -replace '-.*$', '') + ".0")
& $Iscc /Qp "/DVersion=$Version" "/DNumeric=$Num" packaging\windows\setup.iss
Get-ChildItem dist | Format-Table Name, @{ n = "MB"; e = { [math]::Round($_.Length / 1MB) } }
