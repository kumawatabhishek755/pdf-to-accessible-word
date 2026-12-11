; Inno Setup script for PDF to Accessible Word.
; Build the app first:  pyinstaller packaging/pdf_to_accessible_word.spec
; Then:                 ISCC.exe packaging/installer.iss

#define MyAppName "PDF to Accessible Word"
#define MyAppVersion "1.0.1"
#define MyAppPublisher "Abhishek Kumawat"
#define MyAppURL "https://github.com/kumawatabhishek755/pdf-to-accessible-word"
#define MyAppExeName "PDF to Accessible Word.exe"

[Setup]
AppId={{7F2E1C54-9A3B-4C7D-8E21-5B6A0C4D9E13}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName={autopf}\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
OutputDir=..\dist
OutputBaseFilename=PDF-to-Accessible-Word-Setup-{#MyAppVersion}
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible
UninstallDisplayName={#MyAppName}
InfoBeforeFile=INSTALL_NOTE.txt
MinVersion=10.0

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Create a desktop shortcut"; GroupDescription: "Shortcuts:"; Flags: unchecked

[Files]
Source: "..\dist\PDF to Accessible Word\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Start {#MyAppName}"; Flags: nowait postinstall skipifsilent
