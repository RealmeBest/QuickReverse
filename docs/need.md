我的需求是 做一个键盘输入的本地监控 比如我准备输入中文 你好 但是我当时是英文输入法就会输入为nihao 这时候输错了 我就需要删除重新输入 这个时候需要有一个小工具记录最近输入的nihao 然后自动切换中文 重新帮我输入nihao 就能打出你好了
📝 会话交接卡 (Session Handover Card)

  项目名称: QuickReverse (输入法智能纠错助手)
  开发环境: Python 3.11, Windows 10 (win32)
  项目路径: D:\Code\QuickReverse
  最后更新: 2026-05-21

  ---

  📌 项目当前状态与核心功能
  本项目已从一个纯命令行脚本重构为一个带有 GUI 和系统托盘支持的完善 Windows 桌面应用程序。

   1. 核心逻辑 (CorrectorCore):
      * 基于 keyboard 库的全局低级键盘钩子，在后台静默记录用户输入的 a-z 英文字符（支持退格同步及特殊键清空缓存）。
      * 触发快捷键后，自动执行：拦截物理按键 -> 模拟退格删除 -> 模拟按 Shift 切换中英文 -> 模拟逐字敲击重新输入拼音。
   2. GUI 界面 (AppGUI):
      * 使用 Python 内置 tkinter 与 ttk 模块构建，采用蓝白极简风格 (clam 主题)。
      * 顶部嵌入了 32x32 分辨率的高清内嵌 Logo 标头。
      * 支持快捷键录制功能：聚焦输入框后直接按键盘即可修改快捷键（支持修饰键+主键的组合），松手即存。
      * 底部按钮支持状态联动（运行中变红，停止后变蓝）。
   3. 静默与后台管理:
      * 启动后，默认显示主配置界面。
      * 点击右上角关闭(X)时，窗口隐藏至系统右下角托盘继续运行，不退出进程。
      * 托盘支持右键菜单（显示界面、启停监听、彻底退出），基于 pystray 实现。
   4. 配置与日志分离:
      * 参数配置：所有速度延迟参数及开关均提取至 config.json，与应用在同一目录下生成，支持持久化保存与实时热重载。
      * 本地日志：完全剥离了 GUI 的 Console 日志，自动在 exe 同级目录下生成 logs/YYYY-MM-DD.log，方便长期追溯错误。
   5. 打包分发 (PyInstaller):
      * 已适配 PyInstaller 的 sys._MEIPASS 机制。
      * 图片资源 (logo.ico, ChatGPT Image...png) 已经成功打包进入单文件 main.exe 中，实现脱离资源文件夹的独立运行。

  ---

  🔧 最近修复的关键问题
   * 按键粘滞与死锁：修复了在底层钩子回调中使用 time.sleep 导致的系统 KEY_UP 事件丢失问题（引入异步线程 `trigger_fix` 解决）。
   * 输入法引擎忽略：修复了瞬间模拟按键被 Windows 拦截的问题（为模拟 Shift 和拼音敲击加入了模拟人类真实操作的毫秒级缓冲时间）。
   * 闪屏与生命周期冲突：移除了早期导致 Tkinter 与 pystray 结合时界面一闪而过的错误逻辑，利用 after(100, self.show_window)
     确保启动时主界面稳定前置。
   * 打包路径异常：区分了 EXE_DIR（持久化数据目录）与 RES_DIR（临时释放的资源目录），解决了 exe 运行时找不到变量及图片的 NameError。

  ---

  🚀 下一步可能的优化方向 (TODO)
   1. 多屏幕/多 DPI 适配：目前 Tkinter 界面在开启了较高 Windows 缩放比例（如 150%）的屏幕上可能会出现字体轻微模糊，后续可考虑调用
      ctypes.windll.shcore.SetProcessDpiAwareness(1) 进行系统级 DPI 声明。
   2. 输入法 API 切换优化：目前代码中保留了使用 imm32 和 user32 API 进行输入法状态控制的备用逻辑
      (set_ime_chinese_mode)，目前使用的是兜底的“模拟按 Shift”，未来若需支持更复杂的输入法环境，可激活该 API。
   3. 开机自启：由于工具已具备静默托盘能力，下一步可考虑在 GUI 中增加“开机自动启动”的复选框，通过向 Windows 注册表
      (HKCU\Software\Microsoft\Windows\CurrentVersion\Run) 写入路径来实现。