# 听答 · OralMate

**[下载 Windows x64 安装包](https://github.com/Chen-zizheng/OralMate/releases/latest/download/OralMate-Setup-x64.exe)**　·　[版本说明与 SHA-256](https://github.com/Chen-zizheng/OralMate/releases/latest)

适用于 Windows x64 的英语口语练习助手。识别所选耳机或扬声器里的英语，显示原文、简体中文翻译、简单英语参考答复和中文要点。可以与 Discord 等通话软件一起使用，无需登录或填写 API 密钥。使用前请取得参与者同意，并遵守课堂、测试和直播规则。

## 从 v1.0.0 或 v1.1.0 更新到 v1.2.0

- **安装版**　退出听答，运行上方新版安装包，选择之前的安装目录。原有模型和依赖完整时会直接复用，不需要先卸载。
- **解压版**　退出听答，把 [ZIP 版升级包](https://github.com/Chen-zizheng/OralMate/releases/download/v1.2.0/OralMate-Patch-to-1.2.0.zip) 里的文件解压到原来的 `Start.cmd` 所在目录，确认替换同名文件，再运行 `Start.cmd`。首次安装请用上方 EXE。

## 课件优先

安装或更新时，请联网下载约 5.2 MB 的讲义和 PDF 解析组件。程序从[课程网站](https://users.iit.uni-miskolc.hu/~mileff/softwareeng.html)获取 7 份讲义，校验后在本机建立 313 页的索引。讲义和索引不随安装包或源代码分发。索引准备好后，听译和问答可以离线使用。

默认开启 **课件优先**。题目换了说法时，千问可以根据课程主题再找一次相关页。看答案上方的标记判断来源。

| 标记 | 含义 |
| --- | --- |
| 课内 | 找到可用的课件依据，点击 **查看原文** 核对页码和内容。 |
| 课内延伸 | 主题相关，但课件没有充分说明所问细节。自动显示通用回答，听译继续。 |
| 疑似超纲 | 现有讲义中未检索到依据，模型判断题目偏离课程主题。显示通用回答。 |
| 范围待确认 | 题意不清、证据不充分或回答未通过检查。显示通用回答。 |

范围提示仅供参考，不能替代老师公布的考试范围。点击 **本题通用回答** 可单独重答。取消 **课件优先** 后直接使用通用回答。

若显示“课件未载入”，仍可用通用回答。检查网络，退出听答并再次运行同一安装包，或运行安装目录下 `OralMateFiles\Start.cmd` 重试。课程网站更新了讲义时，版本校验可能失败。请勿手动跳过校验。

## 英文跟读

在“简单英语”栏切换 **逐词**、**整句** 或 **关闭**。逐词模式将汉字放在对应英语单词下方，跟随单词换行。整句模式在每句英文后面显示一行近似读音。**复制英文** 只复制原文。

注音离线生成，不额外调用模型。汉字只提示近似音，无法准确表达重音、连读、词尾辅音或所有多音词。未识别的词会标为“—”。

## 安装和试用

1. 双击 **OralMate-Setup-x64.exe**，确认安装目录并点击 **安装**。仅安装到当前用户，无需预装 Python。安装包未做代码签名，请确认下载来自上方的项目发布页。
2. 首次安装将从 GitHub、PyPI 和 Hugging Face 下载约 3.2 GB，建议预留至少 5 GB 可用空间。安装后可离线使用。完成时保留 **启动听答** 勾选并点 **完成**。
3. 等待“已就绪”，点 **模拟一题**。内置样题询问单元测试与集成测试的区别。此操作不接入通话，也不播放声音。
4. 选择与通话软件一致的播放设备，点 **开始听译**。可以在通话前点 **播放试音**，它会从 Windows 默认输出设备播放英语样题。音量条和字幕都应有变化。
5. 以后从桌面或开始菜单打开 **听答 OralMate**。卸载时先退出听答，然后在 Windows 设置的应用列表里选择听答并卸载。卸载会移除程序自带的运行环境与模型。

## 使用

- 连续讲话先显示临时字幕，停顿约 1.1 秒后处理整句。点 **停止听译** 也会处理刚才的最后一句。
- 英文回答尽量使用短句和常用词，保留关键术语。专有名词、数字和答案都可能出错，使用前请自行核对。
- **关联上一题** 可以处理追问。回答依据为上一题的参考答复，软件不会通过麦克风听你的实际回答。
- 在底部改正英文后按 Enter 可重答。回看、手动作答会停止听译，之后可重新开启。**清空** 会取消当前任务并移除历史。
- 开始听译后会处理所选设备的所有播放声，包括音乐和其他应用。应用不把通话写成音频文件，最近 20 条问答仅保留在内存。关闭窗口退出本机推理服务。

## 整屏共享

默认勾选 **共享时隐藏**。程序向 Windows 请求从兼容的屏幕捕获中排除自己的主窗口。列表在窗口内打开。开启后，本机仍能看到窗口。取消勾选即可让窗口正常参与共享。

**请在直播前用观众端或实际录制结果确认。** 绿色提示代表 Windows 已接受设置，无法证明所有直播软件都遵守它。红色提示代表未能确认设置。该开关不能隐藏任务栏图标、系统通知、启动命令行、其他软件或鼠标，也不影响声音共享。请提前完成启动。若观看端仍能看到窗口，请关闭听答或改为只共享目标应用。

[微软关于窗口显示限制的说明](https://learn.microsoft.com/windows/win32/api/winuser/nf-winuser-setwindowdisplayaffinity)

## 排查问题

- 适用于较新的 Windows 10（2004 或更新版本）或 Windows 11 x64，使用系统自带的 curl、tar 和 Windows PowerShell。建议使用有足够内存、支持 Vulkan 的电脑。无合适显卡时会尝试使用 CPU，可能明显变慢。
- 若加载 DLL 失败，可检查是否安装了 [微软 Visual C++ x64 运行库](https://learn.microsoft.com/cpp/windows/latest-supported-vc-redist)，再更新显卡驱动。遇到启动错误时可在本目录的命令提示符执行 `.runtime\python\python.exe -E -s -X utf8 oralmate.py` 查看具体报错。
- 网络中断后重新运行安装包，选择相同目录，模型下载会尝试续传。若已有模型校验失败，请移走对应文件再试。首次安装会下载外部可执行组件，建议先审阅脚本和来源。不要关闭系统安全保护。
- 音量条旁会显示“等待播放声”“声音偏小”或“收到播放声”。耳机有声音却没字幕时，停止听译、刷新并选择通话软件实际使用的输出设备。蓝牙通话时设备可能改变。
- 请勿在安装目录的 OralMateFiles 下存放个人文件。安装中断且决定不再安装时，可以清理安装程序创建的 OralMateFiles 子目录。

## 第三方项目

安装向导使用 [Inno Setup](https://jrsoftware.org/inno-setup/) 制作。随包提供的 `cmu-en.tsv.gz` 来自 [Carnegie Mellon University 的 CMUdict](https://github.com/cmusphinx/cmudict/tree/74790861f652b15e4ac49015a90074ad62a27690)，保留筛选词条的第一种读音并去除重音标记，详见[词典许可](CMUdict-LICENSE.txt)。模型未包含在仓库和安装包中。下列资源由安装脚本从各自的发布站点获取，各自适用其项目条款。

| 组件 | 用途 | 来源 |
| --- | --- | --- |
| CPython 3.13 x64 | 独立运行环境 | [Astral python-build-standalone](https://github.com/astral-sh/python-build-standalone/releases/tag/20261215) |
| Python 软件包 | 音频、模型推理等 | [锁定版本与校验值](requirements.txt) · [PyPI](https://pypi.org/) |
| pypdf 7.4.1 | 本地解析课件 | [PyPI](https://pypi.org/project/pypdf/7.4.1/) · [校验值与讲义来源](course_setup.py) |
| llama.cpp b13418 | 本机推理服务 | [ggml-org](https://github.com/ggml-org/llama.cpp/releases/tag/b13418) |
| faster-whisper-small.en | 英语语音转写 | [Systran · MIT](https://huggingface.co/Systran/faster-whisper-small.en) |
| Qwen3-4B-Instruct-2507 Q4_K_M | 中文翻译和口语回答 | [Unsloth · Apache 2.0](https://huggingface.co/unsloth/Qwen3-4B-Instruct-2507-GGUF) |

## 从源码运行与构建

在 Windows 上克隆仓库或将源码 ZIP 完整解压到本地可写目录，运行 **Start.cmd**。首次按任意键确认下载。此方式不创建快捷方式，关闭后可移除源码目录。请勿提交运行环境或模型。

使用带简体中文语言文件的 Inno Setup 7.1.1，在仓库根目录执行 `ISCC.exe OralMate.iss`，输出为 `dist\OralMate-Setup-x64.exe`。

课件就绪后运行 `.runtime\python\python.exe -E -s -X utf8 test_course.py` 测试检索。追加 `--live` 可检查本机模型生成的回答。另有 test_audio.py（合成音频）和 test_fallback.py（自动切换）。

源码版准备完成后可使用 `.runtime\python\python.exe -E -s -X utf8 test_stop.py` 验证停止与手动补答。另有 test_reading.py（注音与排版）、test_local.py（加载模型）和 test_privacy.py（显示两个短暂的色块窗口，只检查重叠处一个像素）。测试前请关闭正在运行的听答以节省内存。
