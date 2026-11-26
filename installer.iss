; 小鱼 ZZZ Mod 安装脚本（D 盘版）

#define MyAppName "小鱼 ZZZ Mod"
#define MyAppVersion "1.0.0"
#define MyAppPublisher "xiaoyu"
#define MyAppURL "https://github.com/0028321962lxy-create/xiaoyu-zzz-mod"
#define MyAppExeName "小鱼ZZZMod.exe"

[Setup]
AppId={{8F3A2B1C-4D5E-6F7A-8B9C-0D1E2F3A4B5C}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
AppUpdatesURL={#MyAppURL}
DefaultDirName=D:\小鱼ZZZ Mod
DefaultGroupName={#MyAppName}
DisableProgramGroupPage=yes
LicenseFile=D:\小鱼ZZZMod\LICENSE
OutputDir=D:\小鱼ZZZMod\installer
OutputBaseFilename=小鱼ZZZMod_Setup_{#MyAppVersion}
SetupIconFile=D:\小鱼ZZZMod\assets\icon.ico
Compression=lzma2/ultra64
SolidCompression=yes
WizardStyle=modern
ArchitecturesInstallIn64BitMode=x64compatible
ArchitecturesAllowed=x64compatible
UninstallDisplayIcon={app}\{#MyAppExeName}
PrivilegesRequired=lowest
MinVersion=10.0
ShowLanguageDialog=no
DirExistsWarning=no
AllowNoIcons=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务:"; Flags: checkedonce

[Files]
Source: "D:\小鱼ZZZ Mod\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"
Name: "{group}\卸载 {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; WorkingDir: "{app}"; Tasks: desktopicon

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "立即运行 小鱼 ZZZ Mod"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}"
