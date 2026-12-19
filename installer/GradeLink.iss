#define AppVersion "1.0.1"
[Setup]
AppId={{1B7EACFA-02AE-4F04-A1A9-8B432C341B18}
AppName=GradeLink
AppVersion={#AppVersion}
AppPublisher=GradeLink contributors
DefaultDirName={localappdata}\Programs\GradeLink
DefaultGroupName=GradeLink
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableProgramGroupPage=yes
OutputDir=..\build\release
OutputBaseFilename=GradeLink-{#AppVersion}-Setup-x64
SetupIconFile=..\assets\gradelink.ico
UninstallDisplayIcon={app}\GradeLink.exe
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
LicenseFile=..\LICENSE

[Tasks]
Name: desktopicon; Description: "Create a desktop shortcut"; Flags: unchecked

[Files]
Source: "..\build\dist\GradeLink\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\GradeLink"; Filename: "{app}\GradeLink.exe"
Name: "{autodesktop}\GradeLink"; Filename: "{app}\GradeLink.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\GradeLink.exe"; Description: "Launch GradeLink"; Flags: nowait postinstall skipifsilent
