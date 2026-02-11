#define MyAppName "Hat-Ja BG Solution"
#define MyAppExeName "Hat-Ja BG Solution.exe"
#define MyAppPublisher "Hat-Ja"
#define MyAppVersion "1.0.0"

[Setup]
AppId={{9A2C2A6C-2D3F-4D93-8B0B-4F1C6D0C2B77}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
DefaultDirName={code:GetBestInstallDir}\{#MyAppName}
DefaultGroupName={#MyAppName}
OutputDir=output_installer
OutputBaseFilename=Hat-Ja_BG_Solution_Setup
SetupIconFile=app.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64
PrivilegesRequired=lowest
DisableProgramGroupPage=yes

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Files]
; Copy the complete one-folder PyInstaller build
Source: "..\dist\Hat-Ja BG Solution\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
; Desktop icon (current user only)
Name: "{userdesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
; Start menu
Name: "{userprograms}\{#MyAppName}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
; Uninstall shortcut
Name: "{userprograms}\{#MyAppName}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch {#MyAppName}"; Flags: nowait postinstall skipifsilent

[Code]
function DriveExists(Drive: string): Boolean;
begin
  Result := DirExists(Drive + '\');
end;

function GetBestInstallDir(Param: string): string;
begin
  { Prefer D:\ if it exists }
  if DriveExists('D:') then
    Result := 'D:'
  else
    { fallback to user-local appdata (no admin) }
    Result := ExpandConstant('{localappdata}');
end;
