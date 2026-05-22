<div align="center">
  <img src="logo.png" alt="QuickReverse Logo" width="120" />

  # QuickReverse (输入法智能纠错助手)

  *一个轻量、优雅的 Windows 桌面级输入法状态纠错工具。*

  [![Python 3.11](https://img.shields.io/badge/Python-3.11-blue.svg)](https://www.python.org/)
  [![Platform](https://img.shields.io/badge/Platform-Windows-lightgrey.svg)](https://www.microsoft.com/windows/)
  [![License](https://img.shields.io/badge/License-MIT-green.svg)](https://opensource.org/licenses/MIT)
</div>

<br/>

## 📖 痛点与场景 (Why QuickReverse?)

**你是否经常遇到这样的崩溃瞬间？**
正准备在聊天框里大段输出中文，噼里啪啦敲完了一整句话，抬头一看，因为忘记切换中文输入法，屏幕上全是毫无意义的英文字符：
> `nihaoawojinwantidianxiaban` (你好啊我今晚提前下班)

此时你的常规操作：**长按退格键删除 -> 按 Shift 切换输入法 -> 重新敲击拼音 -> 选词上屏**。

**QuickReverse 诞生于此。** 
它会在后台静默记录你的英文字符（无痕、无感），当你发现输错时，只需按下触发快捷键（默认 `Ctrl + \``），工具将自动为你执行：**删除错误英文 -> 切换中文输入法 -> 重新输入拼音** 的全套流程。瞬间纠错，丝滑流畅！

---

## ✨ 核心特性 (Features)

- ⚡ **一键时光倒流**：拦截按键、模拟退格、切换中英文、重打拼音，一气呵成。
- 🎯 **全局底层钩子**：基于低级键盘钩子 (Low-level keyboard hook) 实现，对所有支持标准输入的软件生效（微信、QQ、浏览器、IDE等）。
- 🎨 **极简现代 GUI**：采用深蓝与纯白配色的干净界面，支持图形化快捷键录制功能（按键即录，松手即存）。
- 👻 **静默托盘运行**：关闭主窗口后自动隐藏至系统托盘，毫秒级响应，几乎不占用系统资源。
- ⚙️ **高维自定义**：所有的按键间隔、缓冲延迟均暴露在配置界面中，你可以根据自己电脑的性能和输入法响应速度调出最适合自己的“手感”。
- 📦 **单文件绿色版**：一键打包为独立 `.exe` 文件，无环境依赖，开箱即用。

---

## 🚀 部署与运行教程 (Getting Started)

### 方式一：普通用户（直接运行）
这是最简单的方式，适合不需要修改代码的用户。

1. 进入项目的 `dist` 目录（或在 Releases 页面下载最新版）。
2. 找到 `main.exe`。
3. **右键 -> 以管理员身份运行** 
   > ⚠️ **注意**：由于需要全局监听键盘事件并模拟按键，程序**必须**拥有管理员权限，否则快捷键将无法生效。

### 方式二：开发者（源码编译部署）

#### 1. 环境准备
- 操作系统：Windows 10 / 11
- 语言环境：Python 3.11+
- 开发工具：推荐使用 VS Code 或 PyCharm

#### 2. 拉取与依赖安装
克隆代码到本地并激活虚拟环境：
```bash
# 1. 进入项目目录
cd QuickReverse

# 2. 激活虚拟环境 (项目内置了 .venv)
.\.venv\Scripts\activate

# 3. 如果需要重新安装依赖，可执行：
pip install keyboard pystray pillow pywin32
```

#### 3. 本地运行与调试
```bash
python main.py
```

#### 4. 打包为独立 EXE
项目已提供配置好的 `main.spec` 文件，直接使用 PyInstaller 打包即可，资源（如图标）已自动内嵌：
```bash
pyinstaller main.spec
```
打包成功后，生成的程序位于 `dist/main.exe`。

---

## 📸 图文使用指南 (Usage Guide)

### 1. 主控制面板
启动程序后，会显示主控制面板。在这里你可以进行所有核心配置。

![主界面截图](docs/images/main_gui.png)

- **触发快捷键**：点击输入框，直接在键盘上按下你想要的组合键（如 `Ctrl + Shift + Q`），松手即自动保存。
- **纠错后自动空格上屏**：勾选后，拼音重新打完会自动模拟一次空格，直接将首选词上屏。

### 2. 速度调节 (高阶玩法)
不同电脑和输入法软件（微软拼音、搜狗、微信键盘）对按键的响应速度不同。如果发现“吞字”或“切换中英文失败”，请在下半部分微调延迟：

![配置界面截图](docs/images/settings_gui.png)

- **退格间隔 / 敲击间隔**：数值越小，删除和重打的速度越快（建议 `0.01~0.02`）。
- **切换等待 (DELAY_AFTER_SHIFT)**：这是最重要的参数！系统切换中英文需要时间，如果发现重新打字还是英文，请**适当调大此值**（建议 `0.15~0.25`）。

### 3. 后台托盘与日志
点击窗口右上角的 `X`，程序会隐藏到右下角托盘图标。
- **右键菜单**：支持显示主界面、启停监听、彻底退出。
- **本地日志**：所有的运行状态、报错、缓冲字符都会按日期记录在程序同级的 `logs/` 文件夹下，方便回溯。

---

## 🗺️ 路线图 (Roadmap)

本项目仍在持续迭代中，未来的优化方向：

- [ ] **高 DPI 适配**：引入系统级 API，解决 150% 缩放下的 Tkinter 字体发虚问题。
- [ ] **开机自启动**：在 GUI 中集成开机启动选项（基于注册表 `HKCU\Software\Microsoft\Windows\CurrentVersion\Run`）。
- [ ] **输入法底层 API 切换**：放弃模拟按 `Shift`，改用 `imm32` 和 `user32` API 精准强制控制输入法中英文状态，提高成功率。

---

## 📄 许可证 (License)

本项目采用 [MIT License](LICENSE) 开源协议。欢迎提交 PR、Fork 以及提出 Issue！
