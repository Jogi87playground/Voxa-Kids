; Skrypt Inno Setup 6 dla Aquarius Codex · Voxa Kids (alternatywna ścieżka kompilacji ISCC.exe)
#define MyAppBrand "Aquarius Codex"
#define MyAppName "Voxa Kids"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "Aquarius Codex"
#define MyAppURL "https://aquariuscodex.com"
#define MyAppExeName "VoxaKids.exe"

[Setup]
AppId={{8E94A2F0-7F4B-4C92-9A3E-5B6D21C0A102}
AppName={#MyAppBrand} · {#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={autopf}\Aquarius Codex\Voxa Kids
DefaultGroupName={#MyAppBrand} {#MyAppName}
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog
LicenseFile=..\LICENCJA.txt
OutputDir=..\..\installer
OutputBaseFilename=Aquarius_Codex_Voxa_Kids_v.{#MyAppVersion}_Setup
SetupIconFile=..\assets\voxa.ico
UninstallDisplayIcon={app}\{#MyAppExeName}
Compression=lzma2/fast
SolidCompression=yes
WizardStyle=modern
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "polish"; MessagesFile: "compiler:Languages\Polish.isl"; LicenseFile: "..\LICENCJA.txt"
Name: "english"; MessagesFile: "compiler:Default.isl"; LicenseFile: "..\LICENSE"
Name: "russian"; MessagesFile: "compiler:Languages\Russian.isl"; LicenseFile: "..\LICENSE"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"

[Files]
Source: "..\dist\VoxaKids\VoxaKids.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\VoxaKids\VoxaKids_Demo.bat"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\VoxaKids\LICENSE"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\VoxaKids\LICENCJA.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\VoxaKids\README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\VoxaKids\THIRD_PARTY_LICENSES.txt"; DestDir: "{app}"; Flags: ignoreversion
Source: "..\dist\VoxaKids\_internal\*"; DestDir: "{app}\_internal"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist\VoxaKids\lang\*"; DestDir: "{app}\lang"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "..\dist\VoxaKids\docks\*"; DestDir: "{app}\docks"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\{#MyAppName} (Demo)"; Filename: "{app}\{#MyAppExeName}"; Parameters: "--demo"
Name: "{group}\Poradnik - User Guide (HTML)"; Filename: "{app}\docks\index.html"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\docks\index.html"; Description: "Otwórz Poradnik HTML / Open HTML User Guide"; Flags: postinstall shellexec skipifsilent unchecked
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#StringChange(MyAppName, '&', '&&')}}"; Flags: nowait postinstall skipifsilent
