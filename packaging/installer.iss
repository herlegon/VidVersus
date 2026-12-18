; Inno Setup script: ISCC /DAppVersion=1.0.0 packaging\installer.iss
#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif

[Setup]
AppId={{8F2B6C1A-4D7E-4B39-9C55-2A1E7F0D6B84}
AppName=VidVersus
AppVersion={#AppVersion}
DefaultDirName={autopf}\VidVersus
DefaultGroupName=VidVersus
OutputDir=..\dist
OutputBaseFilename=VidVersus-{#AppVersion}-setup
SetupIconFile=..\dist\VidVersus.ico
UninstallDisplayIcon={app}\VidVersus.exe
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.22000
PrivilegesRequiredOverridesAllowed=dialog
Compression=lzma2
SolidCompression=yes
WizardStyle=modern

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; Flags: unchecked

[Files]
Source: "..\dist\VidVersus\*"; DestDir: "{app}"; Flags: recursesubdirs ignoreversion

[Icons]
Name: "{group}\VidVersus"; Filename: "{app}\VidVersus.exe"
Name: "{autodesktop}\VidVersus"; Filename: "{app}\VidVersus.exe"; Tasks: desktopicon

[Run]
Filename: "{app}\VidVersus.exe"; Description: "{cm:LaunchProgram,VidVersus}"; Flags: nowait postinstall skipifsilent
