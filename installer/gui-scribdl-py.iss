; Inno Setup configuration modeled on GUIYTDLP/installer/sceneapp.iss.
; The publisher is hyjys for this fork.

#define MyAppName "GUI Scribdl-py"
#ifndef AppVersion
  #define AppVersion "0.1.0"
#endif
#define MyAppVersion AppVersion
#ifndef StageDir
  #define StageDir SourcePath + "..\dist\GUI-Scribdl-py"
#endif
#ifndef ReleaseDir
  #define ReleaseDir SourcePath + "..\dist"
#endif
#ifndef InstallerSuffix
  #define InstallerSuffix ""
#endif
#define MyAppPublisher "hyjys"
#define MyAppURL "https://github.com/hyjys/GUI-scribdl-py"
#define MyAppExeName "GUI-Scribdl-py.exe"
#define DoubleAmp(Value) StringChange(Value, "&", "&&")

[Setup]
AppId={{1AAB3261-3F34-4917-B4EF-5504710F5789}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={localappdata}\Programs\{#MyAppName}
UninstallDisplayIcon={app}\{#MyAppExeName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
SetupArchitecture=x64
DisableProgramGroupPage=yes
LicenseFile={#StageDir}\LICENSE
InfoAfterFile={#StageDir}\README.md
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=commandline
OutputDir={#ReleaseDir}
OutputBaseFilename=GUI-Scribdl-py{#InstallerSuffix}-{#MyAppVersion}-windows-x64-setup
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
CloseApplications=yes
RestartApplications=no
LZMAUseSeparateProcess=yes
LZMANumBlockThreads=4

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"
Name: "korean"; MessagesFile: "compiler:Languages\Korean.isl"

[Tasks]
Name: "desktopicon"; Description: "{cm:CreateDesktopIcon}"; GroupDescription: "{cm:AdditionalIcons}"; Flags: unchecked

[Files]
Source: "{#StageDir}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#DoubleAmp(MyAppName)}}"; Flags: nowait postinstall skipifsilent
