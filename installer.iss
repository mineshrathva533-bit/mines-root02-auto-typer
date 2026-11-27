; =====================================================================
; Inno Setup Script for mines.root02
; Professional Windows Setup Installer for Windows 10 / 11 (64-bit)
; Developer: Minesh Rathva
; =====================================================================

#define MyAppName "mines.root02"
#define MyAppVersion "1.1.0"
#define MyAppPublisher "Minesh Rathva"
#define MyAppURL "https://github.com/mines-root02"
#define MyAppExeName "mines.root02.exe"

[Setup]
; Unique application GUID for Windows installation management
AppId={{C78F9082-9442-43E7-9D5C-2BC09890F02A}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}

; Destination directory: defaults to user programs folder without requiring UAC admin rights
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
DisableDirPage=no
DirExistsWarning=yes
EnableDirDoesntExistWarning=yes
AppendDefaultDirName=yes

; Compiler output settings
OutputDir=dist\installer
OutputBaseFilename=mines.root02-Setup-{#MyAppVersion}
SetupIconFile=assets\icon.ico
UninstallDisplayName={#MyAppName}
UninstallDisplayIcon={app}\assets\icon.ico
CreateUninstallRegKey=yes

; Modern wizard look & feel with custom brand assets and MIT license agreement
WizardStyle=modern
WizardImageFile=assets\installer_banner.bmp
WizardSmallImageFile=assets\installer_small.bmp
LicenseFile=LICENSE
DisableWelcomePage=no
DisableProgramGroupPage=yes

; Permissions & User Mode
; Operates in standard user mode without unnecessary UAC administrator elevation
PrivilegesRequired=lowest
PrivilegesRequiredOverridesAllowed=dialog commandline

; Compression settings for high-performance offline packaging
Compression=lzma2/max
SolidCompression=yes
ArchitecturesInstallIn64BitMode=x64compatible

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
WelcomeLabel1=Welcome to the mines.root02 Setup Wizard
WelcomeLabel2=This wizard will install %1 on your computer.%n%nmines.root02 is a precision desktop typing automation tool developed by Minesh Rathva, engineered for 100%% offline operation, local privacy, and exact text fidelity.%n%nClick Next to continue, or Cancel to exit Setup.
FinishedHeadingLabel=Completing the mines.root02 Setup Wizard
FinishedLabelNoIcons=Setup has finished installing %1 on your computer.
FinishedLabel=Setup has finished installing %1 on your computer. The application may be launched by selecting the installed shortcuts.

[Tasks]
Name: "desktopicon"; Description: "Create a &desktop shortcut"; GroupDescription: "Additional shortcuts:"

[Files]
; Core application standalone executable (contains embedded Python runtime and all dependencies)
Source: "dist\{#MyAppExeName}"; DestDir: "{app}"; Flags: ignoreversion

; Embedded asset files (icons, logos), excluding setup wizard bitmaps
Source: "assets\*"; DestDir: "{app}\assets"; Excludes: "installer_*.bmp"; Flags: ignoreversion recursesubdirs createallsubdirs

; Default application seed data, excluding logs and temporary files
Source: "data\*"; DestDir: "{app}\data"; Excludes: "*.log,*.tmp,*.write_test"; Flags: ignoreversion recursesubdirs createallsubdirs

; Documentation and license
Source: "README.md"; DestDir: "{app}"; Flags: ignoreversion
Source: "LICENSE"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; Start Menu shortcut - created in Start Menu Programs
Name: "{autoprograms}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\icon.ico"; WorkingDir: "{app}"

; Desktop shortcut - created if desktopicon task is selected (checked by default)
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; IconFilename: "{app}\assets\icon.ico"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
; Finish page launch option - checked by default, launches from chosen installation folder
Filename: "{app}\{#MyAppExeName}"; Description: "{cm:LaunchProgram,{#MyAppName}}"; Flags: nowait postinstall skipifsilent; WorkingDir: "{app}"

[UninstallDelete]
; Clean up runtime logs or test artifacts in app dir on uninstall
Type: files; Name: "{app}\mines_root02.log"
Type: files; Name: "{app}\data\.write_test"

[Code]
// Verify destination directory write permissions before installation proceeds
function NextButtonClick(CurPageID: Integer): Boolean;
var
  SelectedDir, TestFile: String;
begin
  Result := True;
  if CurPageID = wpSelectDir then
  begin
    SelectedDir := ExpandConstant('{app}');
    if not ForceDirectories(SelectedDir) then
    begin
      MsgBox('The selected installation directory cannot be accessed or created:' + #13#10 +
             SelectedDir + #13#10 + #13#10 +
             'Please select a writable folder (such as the default %LOCALAPPDATA%\Programs\mines.root02).', mbError, MB_OK);
      Result := False;
      Exit;
    end;
    TestFile := SelectedDir + '\.write_test';
    if SaveStringToFile(TestFile, 'test', False) then
    begin
      DeleteFile(TestFile);
    end
    else
    begin
      MsgBox('The selected directory is not writable with standard user privileges:' + #13#10 +
             SelectedDir + #13#10 + #13#10 +
             'mines.root02 stores all settings, snippets, and statistics locally in its installation folder.' + #13#10 +
             'Please select a writable folder (such as the default %LOCALAPPDATA%\Programs\mines.root02).', mbError, MB_OK);
      Result := False;
    end;
  end;
end;

// Handles user data safety on uninstallation: prompts to retain or remove personal data
function InitializeUninstall(): Boolean;
var
  DataDir: String;
  RetainData: Integer;
begin
  Result := True;
  DataDir := ExpandConstant('{app}\data');
  if DirExists(DataDir) then
  begin
    if not UninstallSilent then
    begin
      RetainData := MsgBox('Do you want to retain your personal data (saved snippets, settings, and statistics)?' + #13#10 + #13#10 +
                           'Click "Yes" to keep your data files safely on disk for future installations.' + #13#10 +
                           'Click "No" to completely remove the data folder.', mbConfirmation, MB_YESNO);
      if RetainData = IDNO then
      begin
        DelTree(DataDir, True, True, True);
      end;
    end;
  end;
end;
