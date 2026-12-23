; Windows-Setup für AI Clips (Inno Setup 6). Gebaut von build.ps1, Aufruf: ISCC /DVersion=0.1.0 /DNumeric=0.1.0.0 setup.iss
#define App "AI Clips"
[Setup]
AppId={{6E1B7C0B-6B0F-4C39-9F0C-2B4A9D5C71AE}
AppName={#App}
AppVersion={#Version}
AppVerName={#App} {#Version}
AppPublisher=Blauerbarsch
VersionInfoVersion={#Numeric}
; Nur für den eigenen Benutzer: keine Administrator-Rechte, keine Nachfrage von Windows
PrivilegesRequired=lowest
DefaultDirName={localappdata}\Programs\AI Clips
DisableProgramGroupPage=yes
DisableDirPage=auto
DisableReadyPage=yes
MinVersion=10.0.17763
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SourceDir=..\..\build
OutputDir=..\dist
OutputBaseFilename=AI-Clips-Setup-{#Version}
SetupIconFile=app\assets\icon.ico
UninstallDisplayIcon={app}\assets\icon.ico
WizardStyle=modern
Compression=lzma2/normal
SolidCompression=yes
LZMANumBlockThreads=4
LZMAUseSeparateProcess=yes
CloseApplications=no
; Platz für alles, was beim ersten Start dazukommt
ExtraDiskSpaceRequired=1600000000

[Languages]
Name: "de"; MessagesFile: "compiler:Languages\German.isl"; InfoBeforeFile: "..\packaging\windows\info-de.txt"
Name: "en"; MessagesFile: "compiler:Default.isl"; InfoBeforeFile: "..\packaging\windows\info-en.txt"

[CustomMessages]
de.Start=AI Clips starten
en.Start=Start AI Clips
de.Wipe=Sollen auch die geladenen Stimmen, Einstellungen und gemerkten Storys gelöscht werden?%n%nDeine fertigen Videos bleiben auf jeden Fall erhalten.
en.Wipe=Also delete downloaded voices, settings and saved stories?%n%nYour finished videos are always kept.

[InstallDelete]
; Programmteile der alten Version. Stimmen, Einstellungen, Storys und Videos sind hier absichtlich nicht dabei.
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\rvf"
Type: filesandordirs; Name: "{app}\cartoon\src"
Type: filesandordirs; Name: "{app}\library"

[Files]
Source: "app\*"; DestDir: "{app}"; Flags: recursesubdirs createallsubdirs ignoreversion

[Icons]
Name: "{autoprograms}\{#App}"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\launch.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\icon.ico"; AppUserModelID: "Blauerbarsch.AIClips"
Name: "{autodesktop}\{#App}"; Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\launch.py"""; WorkingDir: "{app}"; IconFilename: "{app}\assets\icon.ico"; AppUserModelID: "Blauerbarsch.AIClips"

[Registry]
; Legt nichts an, entfernt nur beim Deinstallieren den Autostart, den der Planer auf Wunsch einträgt
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: none; ValueName: "AI Clips"; Flags: dontcreatekey uninsdeletevalue

[Run]
; Auch nach dem stillen Aktualisieren startet das Programm wieder. /NOSTART verhindert das.
Filename: "{app}\python\pythonw.exe"; Parameters: """{app}\launch.py"""; WorkingDir: "{app}"; Description: "{cm:Start}"; Flags: nowait postinstall; Check: MayStart

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"
Type: filesandordirs; Name: "{app}\rvf"
Type: filesandordirs; Name: "{app}\cartoon"
Type: filesandordirs; Name: "{app}\.tools"
Type: filesandordirs; Name: "{app}\cache"
Type: filesandordirs; Name: "{app}\logs"
Type: filesandordirs; Name: "{app}\__pycache__"
Type: filesandordirs; Name: "{app}\comfyui_nodes"
Type: filesandordirs; Name: "{commonappdata}\AI Clips"
Type: dirifempty; Name: "{app}"

[Code]
function MayStart: Boolean;
begin
  Result := Pos('/NOSTART', Uppercase(GetCmdTail)) = 0;
end;

{ Beendet nur Programme, die aus dem Ordner von AI Clips laufen (Fenster, Oberfläche, Renderer). }
procedure StopApp;
var
  Code: Integer;
  Dir: String;
begin
  Dir := ExpandConstant('{app}\');
  StringChangeEx(Dir, '''', '''''', True);
  Exec(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -ExecutionPolicy Bypass -Command "$d=''' + Dir + ''';' +
    'Get-Process | Where-Object { $_.Path -and $_.Name -notlike ''unins*'' -and $_.Path.StartsWith($d, [StringComparison]::OrdinalIgnoreCase) } | ' +
    'Stop-Process -Force -ErrorAction SilentlyContinue; Start-Sleep -Milliseconds 800"',
    '', SW_HIDE, ewWaitUntilTerminated, Code);
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  if DirExists(ExpandConstant('{app}\python')) then StopApp;
  Result := '';
end;

procedure CurUninstallStepChanged(Step: TUninstallStep);
begin
  if Step = usUninstall then StopApp;
  if (Step = usPostUninstall) and DirExists(ExpandConstant('{app}')) and not UninstallSilent then
    if MsgBox(ExpandConstant('{cm:Wipe}'), mbConfirmation, MB_YESNO or MB_DEFBUTTON2) = IDYES then begin
      DelTree(ExpandConstant('{app}\models'), True, True, True);
      DelTree(ExpandConstant('{app}\stories'), True, True, True);
      DeleteFile(ExpandConstant('{app}\config.local.yaml'));
      DeleteFile(ExpandConstant('{app}\factory.db'));
      DeleteFile(ExpandConstant('{app}\storage.db'));
      DelTree(ExpandConstant('{%USERPROFILE}\.config\ai-clips'), True, True, True);
      DelTree(ExpandConstant('{localappdata}\ai-clips\window'), True, True, True);
      RemoveDir(ExpandConstant('{app}'));
    end;
end;
