; Inno Setup : assistant d'installation de Mire.
; Compiler :  ISCC.exe packaging\installer.iss   (après PyInstaller)

#define AppName "Mire"
#define AppVersion "1.0.0"
#define AppExe "Mire.exe"
#define AppId "Tom.Mire"

[Setup]
AppId={{5C0E7B1A-3D64-4F2B-8A19-6E4D2C9B7F30}
AppName={#AppName}
AppVersion={#AppVersion}
AppPublisher=Viisp
DefaultDirName={code:DefaultDir}
DefaultGroupName={#AppName}
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputDir=..\installer
OutputBaseFilename=Mire-Setup-{#AppVersion}
SetupIconFile=..\assets\icon.ico
UninstallDisplayIcon={app}\{#AppExe}
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "french"; MessagesFile: "compiler:Languages\French.isl"

[Tasks]
Name: "desktopicon"; Description: "Créer un raccourci sur le bureau"; GroupDescription: "Raccourcis :"
Name: "autostart"; Description: "Lancer Mire au démarrage de Windows"; GroupDescription: "Options :"; Flags: unchecked

[Files]
Source: "..\dist\Mire\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
; même AppUserModelID que l'app : un seul bouton dans la barre des tâches, avec la bonne icône
Name: "{autoprograms}\{#AppName}"; Filename: "{app}\{#AppExe}"; AppUserModelID: "{#AppId}"
Name: "{autodesktop}\{#AppName}"; Filename: "{app}\{#AppExe}"; Tasks: desktopicon; AppUserModelID: "{#AppId}"

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Mire"; \
    ValueData: """{app}\{#AppExe}"" --cache"; Tasks: autostart; Flags: uninsdeletevalue

[Run]
Filename: "{app}\{#AppExe}"; Description: "Lancer Mire maintenant"; Flags: nowait postinstall skipifsilent
; mise à jour automatique (autoupdate.py) : l'installeur discret rouvre l'app une fois fini
Filename: "{app}\{#AppExe}"; Parameters: "{param:relaunch|}"; Flags: nowait; Check: IsUpdate

[Code]
// installer sur D (D:\Apps\<app>) quand ce disque existe, pour ne pas remplir C
function DefaultDir(Param: String): String;
begin
  if DirExists('D:\') then
    Result := 'D:\Apps\{#AppName}'
  else
    Result := ExpandConstant('{autopf}\{#AppName}');
end;

// /update=1 : installation lancée par l'app elle-même (mise à jour automatique)
function IsUpdate: Boolean;
begin
  Result := ExpandConstant('{param:update|0}') = '1';
end;
