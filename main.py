import os
import sys
import json
import time
import logging
import threading
import datetime
import ctypes
from ctypes import wintypes
import tkinter as tk
from tkinter import ttk, messagebox

import keyboard
import pystray
from pystray import MenuItem as item

# =========================
# 路径解析 & 日志配置
# =========================
# 判断是否为打包后的 exe 运行环境
if getattr(sys, 'frozen', False):
    # 打包运行时的执行目录 (放置 config.json 和 logs)
    EXE_DIR = os.path.dirname(sys.executable)
    # 打包运行时解压资源的临时目录 (寻找内嵌的图标等)
    RES_DIR = sys._MEIPASS
else:
    # 源码运行时的目录
    EXE_DIR = os.path.dirname(os.path.abspath(__file__))
    RES_DIR = EXE_DIR

CONFIG_FILE = os.path.join(EXE_DIR, "config.json")
LOG_DIR = os.path.join(EXE_DIR, "logs")

# 确保 logs 文件夹存在
os.makedirs(LOG_DIR, exist_ok=True)

# 按日期生成日志文件名
log_filename = os.path.join(LOG_DIR, f"{datetime.date.today().strftime('%Y-%m-%d')}.log")

logger = logging.getLogger()
logger.setLevel(logging.DEBUG)
formatter = logging.Formatter('%(asctime)s [%(levelname)s] %(message)s', datefmt='%H:%M:%S')

# 清除已有的处理器
for h in logger.handlers[:]:
    logger.removeHandler(h)

# 写入文件的 Handler
file_handler = logging.FileHandler(log_filename, encoding="utf-8")
file_handler.setFormatter(formatter)
logger.addHandler(file_handler)

# 源码模式下保留控制台输出，打包模式下隐藏
if not getattr(sys, 'frozen', False):
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)


# =========================
# 默认配置
# =========================
DEFAULT_CONFIG = {
    "FIX_HOTKEY": "ctrl+`",
    "SAFETY_EXIT_HOTKEY": "f1",
    "AUTO_COMMIT_WITH_SPACE": False,
    "DELAY_AFTER_RELEASE": 0.02,
    "DELAY_BACKSPACE_EACH": 0.01,
    "DELAY_AFTER_DELETE": 0.05,
    "DELAY_SHIFT_HOLD": 0.03,
    "DELAY_AFTER_SHIFT": 0.15,
    "DELAY_TYPE_EACH": 0.02,
    "DELAY_AFTER_TYPE": 0.05,
}

VALID_CHARS = set("abcdefghijklmnopqrstuvwxyz")
MAX_BUFFER_LEN = 40

# =========================
# Windows IME 控制 (备用 API)
# =========================
user32 = ctypes.WinDLL("user32", use_last_error=True)
imm32 = ctypes.WinDLL("imm32", use_last_error=True)

WM_IME_CONTROL = 0x0283
IMC_GETOPENSTATUS = 0x0005
IMC_SETOPENSTATUS = 0x0006

user32.GetForegroundWindow.restype = wintypes.HWND
imm32.ImmGetDefaultIMEWnd.argtypes = [wintypes.HWND]
imm32.ImmGetDefaultIMEWnd.restype = wintypes.HWND

user32.SendMessageW.argtypes = [
    wintypes.HWND,
    wintypes.UINT,
    wintypes.WPARAM,
    wintypes.LPARAM,
]
user32.SendMessageW.restype = wintypes.LPARAM


# =========================
# 核心逻辑 (后台线程运行)
# =========================
class CorrectorCore:
    def __init__(self):
        self.config = DEFAULT_CONFIG.copy()
        self.load_config()
        
        self.recent_text = ""
        self.is_fixing = False
        self.is_running = False

    def load_config(self):
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    loaded = json.load(f)
                    self.config.update(loaded)
            except Exception as e:
                logging.error(f"读取配置失败: {e}")

    def save_config(self):
        try:
            with open(CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            logging.info("配置已保存")
        except Exception as e:
            logging.error(f"保存配置失败: {e}")

    def clear_buffer(self):
        if self.recent_text:
            logging.debug(f"清空缓存 (原内容: '{self.recent_text}')")
        self.recent_text = ""

    def record_char(self, ch: str):
        if self.is_fixing: return
        if (keyboard.is_pressed("ctrl") or keyboard.is_pressed("alt") or keyboard.is_pressed("windows")):
            return

        ch = ch.lower()
        if ch not in VALID_CHARS: return

        self.recent_text += ch
        if len(self.recent_text) > MAX_BUFFER_LEN:
            self.recent_text = self.recent_text[-MAX_BUFFER_LEN:]
            
        logging.debug(f"记录字符: '{ch}', 缓存: '{self.recent_text}'")

    def on_key_event(self, event):
        if event.event_type != "down": return
        name = event.name
        if not name: return

        if len(name) == 1 and name.lower() in VALID_CHARS:
            self.record_char(name)
            return

        if name == "backspace":
            if self.recent_text:
                self.recent_text = self.recent_text[:-1]
                logging.debug(f"触发退格，缓存: '{self.recent_text}'")
            return

        if name in ["space", "enter", "tab", "esc", "escape", "up", "down", "left", "right"]:
            if self.recent_text:
                logging.debug(f"触发中断键 '{name}'")
                self.clear_buffer()
            return

    def fix_pinyin_input(self):
        if self.is_fixing: return
        text = self.recent_text
        if not text or len(text) < 2: return

        self.is_fixing = True
        try:
            logging.info(f"开始纠错：'{text}'")
            
            # 等待物理按键松开
            wait_count = 0
            keys_to_check = self.config["FIX_HOTKEY"].split("+")
            while wait_count < 200:
                is_pressed = any(keyboard.is_pressed(k) for k in keys_to_check if k != '')
                if not is_pressed:
                    break
                time.sleep(0.01)
                wait_count += 1
                
            time.sleep(self.config["DELAY_AFTER_RELEASE"])

            # 删除
            for _ in range(len(text)):
                keyboard.press_and_release("backspace")
                time.sleep(self.config["DELAY_BACKSPACE_EACH"])
            time.sleep(self.config["DELAY_AFTER_DELETE"])

            # 切换输入法 (Shift)
            keyboard.press("shift")
            time.sleep(self.config["DELAY_SHIFT_HOLD"])
            keyboard.release("shift")
            time.sleep(self.config["DELAY_AFTER_SHIFT"])

            # 重新打字
            for char in text:
                keyboard.press_and_release(char)
                time.sleep(self.config["DELAY_TYPE_EACH"])
            time.sleep(self.config["DELAY_AFTER_TYPE"])

            # 上屏
            if self.config["AUTO_COMMIT_WITH_SPACE"]:
                keyboard.press_and_release("space")

            self.clear_buffer()
        finally:
            self.is_fixing = False
            logging.info("纠错完成")

    def trigger_fix(self):
        threading.Thread(target=self.fix_pinyin_input, daemon=True).start()

    def emergency_exit(self):
        logging.warning("!!! 触发紧急保险 !!!")
        for mod in ["ctrl", "alt", "shift", "windows"]:
            try: keyboard.release(mod)
            except: pass
        self.stop()
        os._exit(0)

    def start(self):
        if self.is_running: return
        try:
            keyboard.hook(self.on_key_event)
            keyboard.add_hotkey(self.config["FIX_HOTKEY"], self.trigger_fix, suppress=True)
            keyboard.add_hotkey(self.config["SAFETY_EXIT_HOTKEY"], self.emergency_exit, suppress=True)
            self.is_running = True
            logging.info(f"工具已启动，监听快捷键: {self.config['FIX_HOTKEY']}")
            return True
        except Exception as e:
            logging.error(f"启动失败 (建议用管理员权限运行): {e}")
            return False

    def stop(self):
        if not self.is_running: return
        keyboard.unhook_all()
        self.is_running = False
        logging.info("已停止监听。")


# =========================
# GUI 界面
# =========================
class AppGUI(tk.Tk):
    def __init__(self, core: CorrectorCore):
        super().__init__()
        
        self.core = core
        self.title("QuickReverse - 输入法纠错")
        
        # === 快捷键录制状态 ===
        self.recording_var = None
        self.current_pressed = set()
        self.record_hook = None
        
        # === 主题颜色配置 ===
        self.bg_color = "#f4f7fc"      # 浅蓝灰背景
        self.fg_color = "#2c3e50"      # 深灰蓝文字
        self.accent_color = "#1868D8"  # 主题蓝（取自图标）
        
        self.configure(bg=self.bg_color)
        
        # 调整尺寸，增加顶部 Header 空间
        self.geometry("340x510")
        self.resizable(False, False)
        
        # 设置窗口系统图标
        ico_path = os.path.join(RES_DIR, "logo.ico")
        png_path = os.path.join(RES_DIR, "ChatGPT Image May 21, 2026, 03_47_37 PM.png")
        
        try:
            from PIL import Image, ImageTk
            if os.path.exists(png_path):
                img = Image.open(png_path).resize((64, 64), Image.Resampling.LANCZOS)
                self.tk_icon = ImageTk.PhotoImage(img)
                self.iconphoto(True, self.tk_icon)
            elif os.path.exists(ico_path):
                self.iconbitmap(ico_path)
        except Exception as e:
            logging.error(f"加载系统图标失败: {e}")
            if os.path.exists(ico_path):
                self.iconbitmap(ico_path)

        # 居中显示
        self.update_idletasks()
        width = self.winfo_width()
        frm_width = self.winfo_rootx() - self.winfo_x()
        win_width = width + 2 * frm_width
        height = self.winfo_height()
        title_bar_height = self.winfo_rooty() - self.winfo_y()
        win_height = height + title_bar_height + frm_width
        x = self.winfo_screenwidth() // 2 - win_width // 2
        y = self.winfo_screenheight() // 2 - win_height // 2
        self.geometry('{}x{}+{}+{}'.format(width, height, x, y))

        # === 深度定制主题样式 ===
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")

        # 基础样式
        style.configure(".", background=self.bg_color, foreground=self.fg_color, font=("Microsoft YaHei", 9))
        
        # 框架样式
        style.configure("TLabelframe", background=self.bg_color, borderwidth=1, bordercolor="#dcdde1")
        style.configure("TLabelframe.Label", font=("Microsoft YaHei", 10, "bold"), foreground=self.accent_color, background=self.bg_color)
        
        # 输入框和复选框
        style.configure("TEntry", fieldbackground="#ffffff", bordercolor="#dcdde1")
        style.map("TEntry", fieldbackground=[("readonly", "#ffffff")])
        
        # 录制时的特殊高亮输入框样式
        style.configure("Recording.TEntry", fieldbackground="#dff9fb")
        style.map("Recording.TEntry", fieldbackground=[("readonly", "#dff9fb")], foreground=[("readonly", "#eb4d4b")])
        
        style.configure("TCheckbutton", background=self.bg_color, font=("Microsoft YaHei", 9))
        
        # 按钮样式
        style.configure("Accent.TButton", font=("Microsoft YaHei", 10, "bold"), background=self.accent_color, foreground="white", borderwidth=0, focuscolor=self.accent_color)
        style.map("Accent.TButton", background=[("active", "#145ab5")])
        
        # 红色警告按钮样式 (停止监听)
        self.danger_color = "#e74c3c"
        style.configure("Danger.TButton", font=("Microsoft YaHei", 10, "bold"), background=self.danger_color, foreground="white", borderwidth=0, focuscolor=self.danger_color)
        style.map("Danger.TButton", background=[("active", "#c0392b")])

        self.setup_ui()
        self.protocol("WM_DELETE_WINDOW", self.hide_window)
        
        # 默认启动后台监听
        self.core.start()
        self.update_toggle_btn_state()
            
        self.init_tray()
        
        # 确保初始化完成后主动把窗口弹出来并获取焦点
        self.after(100, self.show_window)

    def update_toggle_btn_state(self):
        """根据核心状态更新按钮的文字和颜色"""
        if self.core.is_running:
            self.btn_toggle.config(text="停止监听", style="Danger.TButton")
        else:
            self.btn_toggle.config(text="启动监听", style="Accent.TButton")

    def init_tray(self):
        png_path = os.path.join(RES_DIR, "ChatGPT Image May 21, 2026, 03_47_37 PM.png")
        if os.path.exists(png_path):
            from PIL import Image
            image = Image.open(png_path)
        else:
            from PIL import Image
            image = Image.new('RGB', (64, 64), color=(41, 128, 185))

        menu = (
            item('显示主界面', self.show_window, default=True),
            item(lambda text: '停止监听' if self.core.is_running else '启动监听', self.toggle_from_tray),
            item('退出', self.quit_app)
        )
        self.tray_icon = pystray.Icon("QuickReverse", image, "输入法纠错助手", menu)
        threading.Thread(target=self.tray_icon.run, daemon=True).start()

    def hide_window(self):
        self.withdraw()

    def show_window(self, icon=None, item=None):
        self.after(0, self.deiconify)
        self.after(0, self.lift)
        self.after(0, self.focus_force)

    def toggle_from_tray(self, icon, item):
        self.after(0, self.toggle_running)

    def quit_app(self, icon=None, item=None):
        if hasattr(self, 'tray_icon'):
            self.tray_icon.stop()
        self.core.stop()
        self.after(0, self.destroy)
        os._exit(0)

    def start_recording(self, var, entry_widget):
        if self.recording_var is not None:
            self.stop_recording()
            
        self.recording_var = var
        self.current_pressed = set()
        
        entry_widget.configure(style="Recording.TEntry")
        var.set("请按键...")
        
        try:
            # 开始拦截全局键盘事件
            self.record_hook = keyboard.hook(self._on_key_record, suppress=True)
        except Exception as e:
            logging.error(f"录制快捷键失败: {e}")
            
    def stop_recording(self, entry_widget=None):
        if self.record_hook:
            try:
                keyboard.unhook(self.record_hook)
            except: pass
            self.record_hook = None
            
        self.recording_var = None
        self.current_pressed.clear()
        
        if entry_widget:
            entry_widget.configure(style="TEntry")
            
    def _on_key_record(self, event):
        if not self.recording_var:
            return
            
        name = event.name
        if not name: return
        
        # 归一化修饰键
        if 'ctrl' in name: name = 'ctrl'
        elif 'alt' in name: name = 'alt'
        elif 'shift' in name: name = 'shift'
        elif 'windows' in name: name = 'windows'
            
        if event.event_type == 'down':
            self.current_pressed.add(name)
            
            mods = [k for k in self.current_pressed if k in ('ctrl', 'alt', 'shift', 'windows')]
            others = [k for k in self.current_pressed if k not in ('ctrl', 'alt', 'shift', 'windows')]
            
            order = {'ctrl':1, 'alt':2, 'shift':3, 'windows':4}
            mods.sort(key=lambda k: order.get(k, 5))
            
            hotkey_str = "+".join(mods + others)
            self.after(0, lambda: self.recording_var.set(hotkey_str))
            
        elif event.event_type == 'up':
            if name in self.current_pressed:
                self.current_pressed.remove(name)
                
            if len(self.current_pressed) == 0:
                final_str = self.recording_var.get()
                
                # 安全解绑
                self.after(0, self.stop_recording)
                self.after(0, self.focus_set) # 移走焦点，结束编辑状态
                
                # 自动保存并生效
                if final_str and final_str != "请按键...":
                    self.after(100, self.save_settings)

    def setup_ui(self):
        # --- 顶部 Header 区域 ---
        header_frame = tk.Frame(self, bg=self.bg_color)
        header_frame.pack(fill=tk.X, padx=15, pady=(15, 5))
        
        try:
            from PIL import Image, ImageTk
            png_path = os.path.join(RES_DIR, "ChatGPT Image May 21, 2026, 03_47_37 PM.png")
            if os.path.exists(png_path):
                # 响应要求：将 Logo 缩小为 32x32 像素
                logo_img = Image.open(png_path).resize((32, 32), Image.Resampling.LANCZOS)
                self.header_logo = ImageTk.PhotoImage(logo_img)
                tk.Label(header_frame, image=self.header_logo, bg=self.bg_color).pack(side=tk.LEFT, padx=(0, 5))
        except Exception as e:
            pass
            
        title_frame = tk.Frame(header_frame, bg=self.bg_color)
        title_frame.pack(side=tk.LEFT, padx=5, fill=tk.BOTH, expand=True)
        
        tk.Label(title_frame, text="QuickReverse", font=("Arial", 14, "bold"), bg=self.bg_color, fg=self.accent_color).pack(anchor=tk.W)
        tk.Label(title_frame, text="输入法智能纠错助手", font=("Microsoft YaHei", 8), bg=self.bg_color, fg="#7f8c8d").pack(anchor=tk.W)


        # --- 主体配置区域 ---
        main_frame = tk.Frame(self, bg=self.bg_color)
        main_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=5)

        # 1. 基础设置
        basic_lf = ttk.LabelFrame(main_frame, text=" 基础设置 ")
        basic_lf.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(basic_lf, text="触发快捷键:").grid(row=0, column=0, padx=5, pady=5, sticky=tk.E)
        self.var_hotkey = tk.StringVar(value=self.core.config["FIX_HOTKEY"])
        # 改为 readonly 状态，防止直接打字
        self.entry_hotkey = ttk.Entry(basic_lf, textvariable=self.var_hotkey, width=15, state="readonly", cursor="hand2")
        self.entry_hotkey.grid(row=0, column=1, padx=5, pady=5, sticky=tk.W)
        self.entry_hotkey.bind("<FocusIn>", lambda e: self.start_recording(self.var_hotkey, self.entry_hotkey))
        self.entry_hotkey.bind("<FocusOut>", lambda e: self.stop_recording(self.entry_hotkey))

        ttk.Label(basic_lf, text="紧急停止键:").grid(row=1, column=0, padx=5, pady=5, sticky=tk.E)
        self.var_safety = tk.StringVar(value=self.core.config["SAFETY_EXIT_HOTKEY"])
        self.entry_safety = ttk.Entry(basic_lf, textvariable=self.var_safety, width=15, state="readonly", cursor="hand2")
        self.entry_safety.grid(row=1, column=1, padx=5, pady=5, sticky=tk.W)
        self.entry_safety.bind("<FocusIn>", lambda e: self.start_recording(self.var_safety, self.entry_safety))
        self.entry_safety.bind("<FocusOut>", lambda e: self.stop_recording(self.entry_safety))

        self.var_auto_space = tk.BooleanVar(value=self.core.config["AUTO_COMMIT_WITH_SPACE"])
        ttk.Checkbutton(basic_lf, text="纠错后自动按空格上屏", variable=self.var_auto_space).grid(row=2, column=0, columnspan=2, padx=5, pady=5, sticky=tk.W)

        # 2. 速度调节
        speed_lf = ttk.LabelFrame(main_frame, text=" 速度调节 (单位：秒) ")
        speed_lf.pack(fill=tk.X, pady=(0, 10))

        self.speed_vars = {}
        speed_params = [
            ("DELAY_AFTER_RELEASE", "松手缓冲:"),
            ("DELAY_BACKSPACE_EACH", "退格间隔:"),
            ("DELAY_AFTER_DELETE", "删后缓冲:"),
            ("DELAY_SHIFT_HOLD", "Shift按压:"),
            ("DELAY_AFTER_SHIFT", "切换等待:"),
            ("DELAY_TYPE_EACH", "敲击间隔:"),
            ("DELAY_AFTER_TYPE", "末尾缓冲:")
        ]

        for i, (key, label) in enumerate(speed_params):
            ttk.Label(speed_lf, text=label).grid(row=i, column=0, padx=15, pady=3, sticky=tk.E)
            var = tk.DoubleVar(value=self.core.config[key])
            self.speed_vars[key] = var
            ttk.Entry(speed_lf, textvariable=var, width=10).grid(row=i, column=1, padx=5, pady=3, sticky=tk.W)

        # 3. 控制按钮
        ctrl_frame = tk.Frame(main_frame, bg=self.bg_color)
        ctrl_frame.pack(fill=tk.X, pady=10)

        self.btn_save = ttk.Button(ctrl_frame, text="保存配置", command=self.save_settings, style="Accent.TButton")
        self.btn_save.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))

        self.btn_toggle = ttk.Button(ctrl_frame, text="启动监听", command=self.toggle_running, style="Accent.TButton")
        self.btn_toggle.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(5, 0))

    def save_settings(self):
        try:
            self.core.config["FIX_HOTKEY"] = self.var_hotkey.get()
            self.core.config["SAFETY_EXIT_HOTKEY"] = self.var_safety.get()
            self.core.config["AUTO_COMMIT_WITH_SPACE"] = self.var_auto_space.get()
            
            for key, var in self.speed_vars.items():
                self.core.config[key] = var.get()

            self.core.save_config()
            
            # 如果正在运行，静默热重启生效
            if self.core.is_running:
                self.core.stop()
                self.core.start()
        except Exception as e:
            messagebox.showerror("错误", f"保存配置时出错: {e}")

    def toggle_running(self):
        if self.core.is_running:
            self.core.stop()
            self.btn_toggle.config(text="启动监听")
        else:
            success = self.core.start()
            if success:
                self.btn_toggle.config(text="停止监听")
            else:
                messagebox.showerror("权限不足", "启动监听失败，请确保以管理员身份运行此程序。")
        
        # 刷新托盘菜单状态
        if hasattr(self, 'tray_icon') and getattr(self.tray_icon, 'visible', False):
            self.tray_icon.update_menu()

def main():
    core = CorrectorCore()
    app = AppGUI(core)
    app.mainloop()


if __name__ == "__main__":
    main()