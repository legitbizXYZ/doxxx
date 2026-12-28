; iscc /DVersion=1.9.0.0 /DBundle=C:\path\to\bundle /O<output dir> doxxx.iss
; Add /DSign and /Ssigntool=<command> to sign the installer and its uninstaller.

#ifndef Version
  #error Pass /DVersion=
#endif
#ifndef Bundle
  #error Pass /DBundle=
#endif

[Setup]
; Never change AppId: Windows uses it to recognise an upgrade.
AppId={{6F0E3C52-8B1D-4E0B-9C57-2D8A4F6B7E13}
AppName=doxxx engine
AppVersion={#Version}
VersionInfoVersion={#Version}
AppPublisher=legit{{biz}
AppPublisherURL=https://research.legitbiz.xyz/tools/doxxx
DefaultDirName={localappdata}\Programs\doxxx
DisableWelcomePage=no
DisableDirPage=yes
DisableProgramGroupPage=yes
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
OutputBaseFilename=doxxx-windows-x64
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
CloseApplications=no
#ifdef Sign
SignTool=signtool
SignedUninstaller=yes
#endif

[Messages]
WelcomeLabel2=This installs the scanner behind the doxxx browser extension, for your account only.%n%nScans run on this PC. There is no doxxx account and no doxxx server.
FinishedLabelNoIcons=Go back to your browser: the extension connects by itself.%n%nIf you add another browser later, run this installer again to connect it.

[InstallDelete]
Type: filesandordirs; Name: "{app}\python"

[Files]
Source: "{#Bundle}\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[UninstallDelete]
Type: filesandordirs; Name: "{app}\python"

[Code]
function RunHidden(const FileName, Params: String): Integer;
begin
  if not Exec(FileName, Params, '', SW_HIDE, ewWaitUntilTerminated, Result) then
    Result := -1;
end;

{ Only processes whose program is inside the install folder. A pip or Scoop
  bridge lives elsewhere and keeps running. }
procedure StopEngine;
var
  Folder: String;
begin
  Folder := ExpandConstant('{app}\');
  StringChangeEx(Folder, '''', '''''', True);
  RunHidden(ExpandConstant('{sys}\WindowsPowerShell\v1.0\powershell.exe'),
    '-NoProfile -NonInteractive -Command "Get-Process python -ErrorAction SilentlyContinue | ' +
    'Where-Object { $_.Path -and $_.Path.StartsWith(''' + Folder + ''', ''OrdinalIgnoreCase'') } | ' +
    'Stop-Process -Force"');
end;

function Bridge(const Command: String): Integer;
begin
  Result := RunHidden(ExpandConstant('{cmd}'),
    '/d /s /c ""' + ExpandConstant('{app}\doxxx-bridge.cmd') + '" ' + Command + '"');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
begin
  StopEngine;
  Result := '';
end;

var
  RegisterFailed: Boolean;

procedure CurStepChanged(CurStep: TSetupStep);
begin
  if (CurStep = ssPostInstall) and (Bridge('install --detected') <> 0) then
  begin
    RegisterFailed := True;
    SuppressibleMsgBox('doxxx was copied but could not be connected to your browser. ' +
      'Run this installer again. If that fails, your computer may be managed by an organisation that blocks it.',
      mbError, MB_OK, IDOK);
  end;
end;

function GetCustomSetupExitCode: Integer;
begin
  if RegisterFailed then Result := 10 else Result := 0;
end;

procedure CurUninstallStepChanged(CurUninstallStep: TUninstallStep);
begin
  if CurUninstallStep = usUninstall then
  begin
    Bridge('uninstall');
    StopEngine;
  end;
  if CurUninstallStep = usPostUninstall then
    SuppressibleMsgBox('doxxx is uninstalled. Your settings (.config\doxxx in your user folder) ' +
      'and saved reports were kept.', mbInformation, MB_OK, IDOK);
end;
