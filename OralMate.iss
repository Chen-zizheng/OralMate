#define AppVer "1.2.0"
[Setup]
AppId={{230E2149-E703-496D-A501-CFC040D3560C}
AppName=听答 OralMate
AppVersion={#AppVer}
AppVerName=听答 OralMate {#AppVer}
AppPublisher=Chen-zizheng
AppPublisherURL=https://github.com/Chen-zizheng/OralMate
AppSupportURL=https://github.com/Chen-zizheng/OralMate/issues
VersionInfoDescription=OralMate Windows Setup
VersionInfoVersion={#AppVer}.0
PrivilegesRequired=lowest
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
MinVersion=10.0.19041
DefaultDirName={localappdata}\Programs\OralMate
DisableProgramGroupPage=yes
DisableDirPage=no
DisableReadyPage=yes
WizardStyle=modern
SetupIconFile=oral.ico
UninstallDisplayIcon={app}\OralMateFiles\oral.ico
Compression=lzma2
SolidCompression=yes
OutputDir=dist
OutputBaseFilename=OralMate-Setup-x64
CloseApplications=no
ShowLanguageDialog=no
#ifndef TESTBUILD
AppMutex=Local\OralMateSoftwareTech
#else
Uninstallable=no
SetupLogging=yes
#endif

[Languages]
Name: "zh"; MessagesFile: "compiler:Languages\ChineseSimplified.isl"

[Messages]
SelectDirDesc=请选择听答的安装位置，然后点击“安装”。
DiskSpaceMBLabel=首次安装需联网下载约 3.2 GB，建议预留 5 GB。将从课程网站获取讲义并在本机建立索引。
FinishedHeadingLabel=听答已安装完成
FinishedLabel=可以从桌面或开始菜单打开听答。第一次启动请等待模型预热，再点击“模拟一题”。

[Files]
Source: "Start.cmd"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "setup_local.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "course_setup.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "course.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "requirements.txt"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "oralmate.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "reading.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "reading_ui.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "cmu-en.tsv.gz"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "CMUdict-LICENSE.txt"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "display_privacy.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "listen.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "local_ai.py"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "example.wav"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "oral.ico"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion
Source: "README.md"; DestDir: "{app}\OralMateFiles"; Flags: ignoreversion

#ifndef TESTBUILD
[Icons]
Name: "{userdesktop}\听答 OralMate"; Filename: "{app}\OralMateFiles\.runtime\python\pythonw.exe"; Parameters: "-E -s -B -X utf8 oralmate.py"; WorkingDir: "{app}\OralMateFiles"; IconFilename: "{app}\OralMateFiles\oral.ico"
Name: "{userprograms}\听答 OralMate"; Filename: "{app}\OralMateFiles\.runtime\python\pythonw.exe"; Parameters: "-E -s -B -X utf8 oralmate.py"; WorkingDir: "{app}\OralMateFiles"; IconFilename: "{app}\OralMateFiles\oral.ico"

[Run]
Filename: "{app}\OralMateFiles\.runtime\python\pythonw.exe"; Parameters: "-E -s -B -X utf8 oralmate.py"; WorkingDir: "{app}\OralMateFiles"; Description: "启动听答"; Flags: nowait postinstall skipifsilent

[UninstallDelete]
Type: filesandordirs; Name: "{app}\OralMateFiles\.runtime"
Type: filesandordirs; Name: "{app}\OralMateFiles\engine"
Type: filesandordirs; Name: "{app}\OralMateFiles\models"
Type: filesandordirs; Name: "{app}\OralMateFiles\course-data"
Type: filesandordirs; Name: "{app}\OralMateFiles\__pycache__"
Type: dirifempty; Name: "{app}\OralMateFiles"
#endif

[Code]
var
  Stage: TOutputProgressWizardPage;
  Phase, Detail: String;
  Low, High: Integer;

procedure InitializeWizard;
begin
  Stage := CreateOutputProgressPage('正在准备听答', '首次安装需要网络连接，完成后可以离线使用。');
end;

procedure SetStage(const Name: String; A, B: Integer);
begin
  Phase := Name;
  Low := A;
  High := B;
  Stage.SetText(Name, '请保持网络连接。下载中断后，重新运行安装包可重试。');
  Stage.SetProgress(A, 1000);
  Log(Name);
end;

procedure SetupOutput(const S: String; const Error, FirstLine: Boolean);
var
  N: Integer;
begin
  if Pos('PROGRESS ', S) = 1 then begin
    N := StrToIntDef(Copy(S,10,3),0);
    Stage.SetText(Phase + '   ' + IntToStr(N) + '%', '下载完成后会自动校验文件，请稍候。');
    Stage.SetProgress(Low + (High-Low) * N div 100, 1000);
    exit;
  end;
  if S <> '' then Log(S);
  if Pos('[2/4]', S) = 1 then SetStage('正在安装语音识别组件', 10, 55)
  else if Pos('[3/4]', S) = 1 then SetStage('正在准备本地推理程序', 55, 70)
  else if Pos('[4/4] Preparing english/model.bin', S) = 1 then SetStage('正在下载英语识别模型（484 MB）',75,225)
  else if Pos('[4/4] Preparing qwen.gguf', S) = 1 then SetStage('正在下载中文翻译与英语回答模型（2.5 GB）',225,995)
  else if Pos('[Course]', S) = 1 then SetStage('正在校验讲义并建立本地索引',995,999)
  else if Pos('Ready.', S) = 1 then SetStage('正在完成安装',1000,1000);
  if (Pos('Setup error:', S) = 1) or (Pos('curl:', S) = 1) or (Pos('ERROR:', S) = 1) then
    Detail := Copy(S,1,160);
end;

procedure StageFile(const Name, Folder: String);
begin
  ExtractTemporaryFile(Name);
  if not CopyFile(ExpandConstant('{tmp}\') + Name,Folder + '\' + Name,False) then
    RaiseException('无法写入安装目录，请选择有写入权限的文件夹。');
end;

function PrepareToInstall(var NeedsRestart: Boolean): String;
var
  Folder: String;
  Code: Integer;
begin
  Result := '';
  Detail := '';
  Folder := ExpandConstant('{app}\OralMateFiles');
  if Length(Folder) > 125 then begin
    Result := '路径过长，请选择更短的安装位置。';
    exit;
  end;
  if not ForceDirectories(Folder) then begin
    Result := '无法创建安装目录，请更换安装位置。';
    exit;
  end;
  Stage.Show;
  try
    try
      SetStage('正在准备独立运行环境',1,10);
      StageFile('Start.cmd', Folder);
      StageFile('setup_local.py', Folder);
      StageFile('course_setup.py', Folder);
      StageFile('requirements.txt', Folder);
      if not ExecAndLogOutput(ExpandConstant('{cmd}'), '/D /C Start.cmd --installer',Folder,
        SW_HIDE,ewWaitUntilTerminated,Code,@SetupOutput) or (Code<>0) then
        Result := Phase + '时遇到问题。请检查网络连接和剩余空间后重试。' + #13#10 + Detail;
    except
      Result := GetExceptionMessage;
    end;
  finally
    Stage.Hide;
  end;
end;
