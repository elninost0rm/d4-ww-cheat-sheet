"""WW Cheat Sheet - a compact, always-on-top Whirlwind stat-priority reference.

A small dark overlay that sits at the top-left of the screen (away from the lower-right
inventory in Diablo IV). Press the global hotkey (default F10) to hide it, press it again
to bring it back without taking focus from the game. Minimise it to the taskbar and it
keeps running in the background.

No OCR, no capture, no network: just the scraped Equipment-tab goals from the Maxroll
Whirlwind Barbarian Endgame guide, laid out so you can glance at the slot you are hovering.
"""
from __future__ import annotations

import ctypes
import json
import queue
import sys
import threading
import tkinter as tk
from ctypes import wintypes
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from sheet_data import DATA  # noqa: E402

VERSION = "1.0.0"
CONFIG_PATH = HERE / "config.json"
ICON_PATH = HERE / "assets" / "icon.ico"

# Virtual-key codes + Win32 modifier flags for RegisterHotKey.
HOTKEYS = {
    "F6": (0x75, 0),
    "F7": (0x76, 0),
    "F8": (0x77, 0),
    "F9": (0x78, 0),
    "F10": (0x79, 0),
    "F11": (0x7A, 0),
    "Mouse3": None,  # middle mouse button, handled by a low-level mouse hook instead of RegisterHotKey
    "Ctrl+Alt+D": (0x44, 0x0001 | 0x0002),
    "Ctrl+Shift+D": (0x44, 0x0002 | 0x0004),
}
HOTKEY_LABELS = {"Mouse3": "Middle Mouse"}


def hotkey_display(name: str) -> str:
    return HOTKEY_LABELS.get(name, name)


TK_BINDS = {
    "F6": "<F6>", "F7": "<F7>", "F8": "<F8>", "F9": "<F9>", "F10": "<F10>", "F11": "<F11>",
    "Mouse3": "<Button-2>",
    "Ctrl+Alt+D": "<Control-Alt-d>",
    "Ctrl+Shift+D": "<Control-Shift-d>",
}
DEFAULT_CONFIG = {"hotkey": "F10", "x": 0, "y": 0, "matched": []}

# ----------------------------------------------------------------------------- palette
BG = "#0c0a08"
CARD = "#18130f"
CARD_BORDER = "#2c2219"
DIV = "#2a2018"
HEAD = "#13100d"
TEXT = "#f4ede2"
MUTED = "#b3a190"
FAINT = "#817267"
GOLD = "#e2ae61"
GOLD_BRIGHT = "#f7d99c"
GREEN = "#94d78d"
AMBER = "#edb660"
PURPLE = "#cda5f1"
PURPLE_BG = "#241b2d"
BLUE = "#8ec9ef"
BLUE_BG = "#13212b"
BADGE_DIM = "#241c16"

# "Matched / done" state: a solid green card with pure white text so a slot you are finished with
# is unmistakable at a glance.
MATCH_BG = "#1e7f45"
MATCH_BORDER = "#63d68c"
MATCH_STRIPE = "#a7f7c2"
MATCH_BADGE = "#0d4425"
MATCH_BADGE_DIM = "#176237"
MATCH_TEXT = "#ffffff"

F_UI = "Segoe UI"
F_BOLD = "Segoe UI Semibold"

# One accent per gear piece so the eye can jump straight to the slot being hovered.
ACCENTS = {
    "tuskhelm": "#f2b65e",        # amber
    "chest": "#6fbaec",           # sky
    "gohrs": "#ef7e6c",           # coral
    "tibaults": "#b992f4",        # violet
    "boots": "#7fd58d",           # green
    "amulet": "#57d2c8",          # teal
    "warpath": "#f18bb6",         # pink
    "elementalFate": "#e7a1d9",   # orchid
    "channeling": "#f49b55",      # orange
    "grandfather": "#eac25f",     # gold
    "ramaladni": "#f58d54",       # deep orange
    "heavyHitting": "#f7b66c",    # light orange
}

TARGET_SHORT = {
    "As much as possible": "max",
    "Least important": "least",
}

GLOBAL_SHORT = {
    "Vulnerable Damage Mult": "Vulnerable Mult",
}


# ----------------------------------------------------------------------------- config
def load_config() -> dict:
    cfg = dict(DEFAULT_CONFIG)
    try:
        raw = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            cfg.update(raw)
    except Exception:
        pass
    if cfg.get("hotkey") not in HOTKEYS:
        cfg["hotkey"] = DEFAULT_CONFIG["hotkey"]
    for key in ("x", "y"):
        try:
            cfg[key] = int(cfg[key])
        except Exception:
            cfg[key] = DEFAULT_CONFIG[key]
    if not isinstance(cfg.get("matched"), list):
        cfg["matched"] = []
    cfg["matched"] = [x for x in cfg["matched"] if isinstance(x, str)]
    return cfg


def save_config(cfg: dict) -> None:
    try:
        CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    except Exception:
        pass


# ----------------------------------------------------------------------------- global hotkey
class HotkeyManager:
    """Registers one system-wide hotkey with Win32 RegisterHotKey on its own message loop."""

    def __init__(self, events: queue.Queue):
        self.events = events
        self.thread: threading.Thread | None = None
        self.thread_id: int | None = None
        self.current: str | None = None
        self._mouse_proc = None

    def register(self, name: str) -> None:
        self.unregister()
        if name not in HOTKEYS:
            return
        self.current = name
        self.thread = threading.Thread(target=self._run, args=(name,), daemon=True, name="global-hotkey")
        self.thread.start()

    def unregister(self) -> None:
        tid, self.thread_id = self.thread_id, None
        if tid:
            try:
                ctypes.windll.user32.PostThreadMessageW(tid, 0x0012, 0, 0)  # WM_QUIT
            except Exception:
                pass
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        self.thread = None

    def _run(self, name: str) -> None:
        if HOTKEYS[name] is None:
            self._run_mouse(name)
            return
        vk, mods = HOTKEYS[name]
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self.thread_id = kernel32.GetCurrentThreadId()
        ok = bool(user32.RegisterHotKey(None, 1, mods | 0x4000, vk))  # MOD_NOREPEAT
        self.events.put(("hotkey_reg", (name, ok)))
        if not ok:
            self.thread_id = None
            return
        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == 0x0312:  # WM_HOTKEY
                    self.events.put(("hotkey", name))
        finally:
            user32.UnregisterHotKey(None, 1)
            self.thread_id = None




    def _run_mouse(self, name: str) -> None:
        """Middle-mouse hotkey: a WH_MOUSE_LL hook on its own message loop.

        RegisterHotKey only handles keys, so a low-level mouse hook is used instead. The hook
        posts the same ("hotkey", name) event the keyboard hotkey does and swallows the middle
        click so it cannot also trigger a game/desktop action.
        """
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        self.thread_id = kernel32.GetCurrentThreadId()
        hook_proc_type = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
        user32.SetWindowsHookExW.argtypes = [ctypes.c_int, hook_proc_type, wintypes.HINSTANCE, wintypes.DWORD]
        user32.SetWindowsHookExW.restype = wintypes.HANDLE
        user32.CallNextHookEx.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
        user32.CallNextHookEx.restype = ctypes.c_ssize_t
        user32.UnhookWindowsHookEx.argtypes = [wintypes.HANDLE]
        user32.UnhookWindowsHookEx.restype = wintypes.BOOL

        def proc(code, wparam, lparam):
            if code >= 0 and wparam == 0x0207:  # WM_MBUTTONDOWN: middle button pressed
                self.events.put(("hotkey", name))
                return 1  # consume the click; it is the hotkey, not a game/desktop click
            return user32.CallNextHookEx(None, code, wparam, lparam)

        self._mouse_proc = hook_proc_type(proc)
        kernel32.GetModuleHandleW.argtypes = [wintypes.LPCWSTR]
        kernel32.GetModuleHandleW.restype = ctypes.c_void_p
        hinst = kernel32.GetModuleHandleW(None)
        hook = user32.SetWindowsHookExW(14, self._mouse_proc, hinst, 0)  # WH_MOUSE_LL
        ok = bool(hook)
        self.events.put(("hotkey_reg", (name, ok)))
        if not ok:
            self.thread_id = None
            self._mouse_proc = None
            return
        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                pass  # the hook callback runs while this thread pumps window messages
        finally:
            user32.UnhookWindowsHookEx(hook)
            self._mouse_proc = None
            self.thread_id = None


# ----------------------------------------------------------------------------- system tray
class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", wintypes.DWORD),
        ("Data2", wintypes.WORD),
        ("Data3", wintypes.WORD),
        ("Data4", ctypes.c_ubyte * 8),
    ]


class _NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("hWnd", wintypes.HWND),
        ("uID", wintypes.UINT),
        ("uFlags", wintypes.UINT),
        ("uCallbackMessage", wintypes.UINT),
        ("hIcon", wintypes.HICON),
        ("szTip", wintypes.WCHAR * 128),
        ("dwState", wintypes.DWORD),
        ("dwStateMask", wintypes.DWORD),
        ("szInfo", wintypes.WCHAR * 256),
        ("uTimeoutOrVersion", wintypes.UINT),
        ("szInfoTitle", wintypes.WCHAR * 64),
        ("dwInfoFlags", wintypes.DWORD),
        ("guidItem", _GUID),
        ("hBalloonIcon", wintypes.HICON),
    ]


class _WNDCLASSW(ctypes.Structure):
    pass


_WNDPROC = ctypes.WINFUNCTYPE(ctypes.c_ssize_t, wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM)
_WNDCLASSW._fields_ = [
    ("style", wintypes.UINT),
    ("lpfnWndProc", _WNDPROC),
    ("cbClsExtra", ctypes.c_int),
    ("cbWndExtra", ctypes.c_int),
    ("hInstance", wintypes.HINSTANCE),
    ("hIcon", wintypes.HICON),
    ("hCursor", wintypes.HANDLE),
    ("hbrBackground", wintypes.HBRUSH),
    ("lpszMenuName", wintypes.LPCWSTR),
    ("lpszClassName", wintypes.LPCWSTR),
]


class TrayIcon:
    """Windows notification-area icon with a small menu, on its own message loop.

    Left-click toggles the sheet; right-click offers "Show / hide sheet" and "Quit". The icon
    stays in the tray the whole time the app runs, so a hidden sheet is never invisible/silent.
    """

    WM_TRAY = 0x8000 + 1
    WM_LBUTTONUP = 0x0202
    WM_LBUTTONDBLCLK = 0x0203
    WM_RBUTTONUP = 0x0205

    def __init__(self, events: queue.Queue, icon_path: Path, tooltip: str, toggle_label: str = "Show / hide sheet"):
        self.events = events
        self.icon_path = Path(icon_path)
        self.tooltip = tooltip
        self.toggle_label = toggle_label
        self.thread: threading.Thread | None = None
        self.thread_id: int | None = None
        self.started = threading.Event()
        self.ok = False
        self._hwnd = None
        self._nid = None
        self._proc = None
        self._class_name = "WWCheatSheetTrayClass"

    def start(self) -> None:
        if self.thread and self.thread.is_alive():
            return
        self.thread = threading.Thread(target=self._run, daemon=True, name="tray-icon")
        self.thread.start()

    def stop(self) -> None:
        tid, self.thread_id = self.thread_id, None
        if tid:
            try:
                ctypes.windll.user32.PostThreadMessageW(tid, 0x0012, 0, 0)  # WM_QUIT
            except Exception:
                pass
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=2.0)
        self.thread = None

    def _show_menu(self, hwnd: int) -> None:
        user32 = ctypes.windll.user32
        user32.CreatePopupMenu.restype = wintypes.HMENU
        user32.AppendMenuW.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_size_t, wintypes.LPCWSTR]
        user32.TrackPopupMenu.argtypes = [wintypes.HMENU, wintypes.UINT, ctypes.c_int, ctypes.c_int,
                                          ctypes.c_int, wintypes.HWND, ctypes.c_void_p]
        user32.TrackPopupMenu.restype = ctypes.c_size_t
        user32.DestroyMenu.argtypes = [wintypes.HMENU]
        menu = user32.CreatePopupMenu()
        if not menu:
            return
        try:
            user32.AppendMenuW(menu, 0x0000, 1, self.toggle_label)
            user32.AppendMenuW(menu, 0x0800, 0, None)  # separator
            user32.AppendMenuW(menu, 0x0000, 2, "Quit WW Cheat Sheet")
            pt = wintypes.POINT()
            user32.GetCursorPos(ctypes.byref(pt))
            user32.SetForegroundWindow(hwnd)
            cmd = user32.TrackPopupMenu(menu, 0x0000 | 0x0100 | 0x0002, pt.x, pt.y, 0, hwnd, None)
            user32.PostMessageW(hwnd, 0, 0, 0)
            if cmd == 1:
                self.events.put(("tray_toggle", None))
            elif cmd == 2:
                self.events.put(("tray_quit", None))
        finally:
            user32.DestroyMenu(menu)

    def _run(self) -> None:
        user32 = ctypes.windll.user32
        kernel32 = ctypes.windll.kernel32
        hinst = kernel32.GetModuleHandleW(None)
        self.thread_id = kernel32.GetCurrentThreadId()

        def wndproc(hwnd, msg, wparam, lparam):
            if msg == self.WM_TRAY:
                if lparam in (self.WM_LBUTTONUP, self.WM_LBUTTONDBLCLK):
                    self.events.put(("tray_toggle", None))
                elif lparam == self.WM_RBUTTONUP:
                    self._show_menu(hwnd)
                return 0
            return user32.DefWindowProcW(hwnd, msg, wparam, lparam)

        self._proc = _WNDPROC(wndproc)
        user32.DefWindowProcW.restype = ctypes.c_ssize_t
        user32.DefWindowProcW.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
        wc = _WNDCLASSW()
        wc.lpfnWndProc = self._proc
        wc.hInstance = hinst
        wc.lpszClassName = self._class_name
        user32.RegisterClassW.argtypes = [ctypes.POINTER(_WNDCLASSW)]
        user32.RegisterClassW.restype = wintypes.ATOM
        user32.CreateWindowExW.restype = wintypes.HWND
        user32.CreateWindowExW.argtypes = [
            wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
            ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
            wintypes.HWND, wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p,
        ]
        user32.LoadImageW.restype = wintypes.HANDLE
        user32.LoadImageW.argtypes = [wintypes.HINSTANCE, wintypes.LPCWSTR, wintypes.UINT,
                                      ctypes.c_int, ctypes.c_int, wintypes.UINT]
        shell32 = ctypes.windll.shell32
        shell32.Shell_NotifyIconW.argtypes = [wintypes.DWORD, ctypes.POINTER(_NOTIFYICONDATAW)]
        shell32.Shell_NotifyIconW.restype = wintypes.BOOL
        user32.DestroyWindow.argtypes = [wintypes.HWND]
        user32.UnregisterClassW.argtypes = [wintypes.LPCWSTR, wintypes.HINSTANCE]

        try:
            user32.RegisterClassW(ctypes.byref(wc))
            hwnd = user32.CreateWindowExW(0, self._class_name, "WW Cheat Sheet Tray", 0, 0, 0, 0, 0,
                                          None, None, hinst, None)
            if not hwnd:
                self.started.set()
                return
            self._hwnd = hwnd
            cx = user32.GetSystemMetrics(49)  # SM_CXSMICON
            cy = user32.GetSystemMetrics(50)  # SM_CYSMICON
            hicon = None
            if self.icon_path.exists():
                hicon = user32.LoadImageW(None, str(self.icon_path), 1, cx or 16, cy or 16, 0x0010)  # IMAGE_ICON | LR_LOADFROMFILE
            nid = _NOTIFYICONDATAW()
            nid.cbSize = ctypes.sizeof(_NOTIFYICONDATAW)
            nid.hWnd = hwnd
            nid.uID = 1
            nid.uFlags = 0x0001 | 0x0002 | 0x0004  # NIF_MESSAGE | NIF_ICON | NIF_TIP
            nid.uCallbackMessage = self.WM_TRAY
            nid.hIcon = hicon or 0
            nid.szTip = (self.tooltip or "WW Cheat Sheet")[:127]
            self.ok = bool(shell32.Shell_NotifyIconW(0, ctypes.byref(nid)))  # NIM_ADD
            self._nid = nid
            self.started.set()
            msg = wintypes.MSG()
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                user32.TranslateMessage(ctypes.byref(msg))
                user32.DispatchMessageW(ctypes.byref(msg))
        except Exception:
            self.started.set()
        finally:
            try:
                if self._nid is not None:
                    ctypes.windll.shell32.Shell_NotifyIconW(2, ctypes.byref(self._nid))  # NIM_DELETE
            except Exception:
                pass
            try:
                if self._hwnd:
                    user32.DestroyWindow(self._hwnd)
            except Exception:
                pass
            try:
                user32.UnregisterClassW(self._class_name, hinst)
            except Exception:
                pass
            self._hwnd = None
            self._nid = None
            self.thread_id = None




class TaskbarList:
    """Minimal ITaskbarList wrapper: add/remove this window's taskbar button on demand.

    Hiding via DWM cloak leaves the window classed as a normal app, so Windows keeps its taskbar
    button. DeleteTab() removes that button while the sheet is hidden (tray icon only); AddTab()
    brings it back when the sheet is shown so it can still be minimised to the taskbar.
    """

    _CLSID = _GUID(0x56FDF344, 0xFD6D, 0x11D0, (ctypes.c_ubyte * 8)(0x95, 0x8A, 0x00, 0x60, 0x97, 0xC9, 0xA0, 0x90))
    _IID = _GUID(0x56FDF342, 0xFD6D, 0x11D0, (ctypes.c_ubyte * 8)(0x95, 0x8A, 0x00, 0x60, 0x97, 0xC9, 0xA0, 0x90))

    def __init__(self):
        self.ptr = None
        self._vt = None
        self._punk = None
        try:
            ole32 = ctypes.windll.ole32
            ole32.CoInitializeEx(None, 2)  # COINIT_APARTMENTTHREADED; an existing mode is fine
            ole32.CoCreateInstance.argtypes = [
                ctypes.POINTER(_GUID), ctypes.c_void_p, wintypes.DWORD,
                ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p),
            ]
            ole32.CoCreateInstance.restype = ctypes.c_long
            punk = ctypes.c_void_p()
            hr = ole32.CoCreateInstance(ctypes.byref(self._CLSID), None, 1, ctypes.byref(self._IID), ctypes.byref(punk))
            if hr != 0 or not punk.value:
                return
            self._punk = punk
            self.ptr = punk.value
            self._vt = ctypes.cast(punk, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            hr_init = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(self._vt[3])  # HrInit
            if hr_init(self.ptr) != 0:
                self.ptr = None
                self._vt = None
        except Exception:
            self.ptr = None
            self._vt = None

    def _call(self, index: int, hwnd: int) -> bool:
        if not self.ptr or self._vt is None:
            return False
        try:
            fn = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, wintypes.HWND)(self._vt[index])
            return fn(self.ptr, hwnd) == 0
        except Exception:
            return False

    def add(self, hwnd: int) -> bool:
        return self._call(4, hwnd)  # ITaskbarList::AddTab

    def delete(self, hwnd: int) -> bool:
        return self._call(5, hwnd)  # ITaskbarList::DeleteTab


# ----------------------------------------------------------------------------- app
class CheatSheetApp:
    def __init__(self, root: tk.Tk, show: bool = True):
        self.root = root
        self._start_hidden = not show
        if not show:
            # Tests build the real widget tree (and can even map it off-screen) without the
            # window ever flashing on the desktop.
            self.root.withdraw()
        self.cfg = load_config()
        self.events: queue.Queue = queue.Queue()
        self.hotkeys = HotkeyManager(self.events)
        self.tray = TrayIcon(self.events, ICON_PATH,
                             f"WW Cheat Sheet — {hotkey_display(self.cfg['hotkey'])} shows / hides the sheet",
                             f"Show / hide sheet  ({hotkey_display(self.cfg['hotkey'])})")
        self.taskbar = TaskbarList()
        self.hotkey_ok = False
        self.visible = True
        self._cloaked = False
        self._win32_hidden = False
        self.width = 920
        self.card_frames: list[tk.Frame] = []
        known_ids = {it.get("id") for it in DATA.get("items") or []}
        self.matched = {x for x in self.cfg.get("matched") or [] if x in known_ids}
        self._card_style: dict[str, list] = {}
        self._current_card: str | None = None

        self._setup_window()
        self._build()
        self._finish_geometry()
        self._bind_hotkeys()
        self.hotkeys.register(self.cfg["hotkey"])
        self.tray.start()
        self._poll_id = self.root.after(40, self._poll_events)

    # ------------------------------------------------------------------ window
    def _setup_window(self) -> None:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(1)
        except Exception:
            try:
                ctypes.windll.user32.SetProcessDPIAware()
            except Exception:
                pass
        self.root.title(f"WW Cheat Sheet  ·  {DATA.get('title', 'Whirlwind')} {DATA.get('variant', '')}")
        self.root.configure(bg=BG)
        self.root.resizable(False, False)
        self.root.attributes("-topmost", True)
        try:
            if ICON_PATH.exists():
                self.root.iconbitmap(default=str(ICON_PATH))
        except Exception:
            pass
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.bind("<ButtonRelease-1>", self._remember_position, add="+")

    def _hwnd(self) -> int:
        user32 = ctypes.windll.user32
        child = self.root.winfo_id()
        return int(user32.GetParent(child) or child)

    def _dark_titlebar(self) -> None:
        try:
            hwnd = self._hwnd()
            value = ctypes.c_int(1)
            for attr in (20, 19):  # DWMWA_USE_IMMERSIVE_DARK_MODE (Win11 / Win10 20H1+)
                res = ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, attr, ctypes.byref(value), ctypes.sizeof(value))
                if res == 0:
                    break
        except Exception:
            pass

    def _finish_geometry(self) -> None:
        self.root.update_idletasks()
        h = self.outer.winfo_reqheight() + 18
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        x = min(max(0, self.cfg["x"]), max(0, sw - self.width))
        y = min(max(0, self.cfg["y"]), max(0, sh - h - 60))
        self.height = h
        self.root.geometry(f"{self.width}x{h}+{x}+{y}")
        self.root.update_idletasks()
        self.root.update()
        self._dark_titlebar()

    def _remember_position(self, _event=None) -> None:
        try:
            if self.root.state() == "normal":
                self.cfg["x"] = int(self.root.winfo_x())
                self.cfg["y"] = int(self.root.winfo_y())
        except Exception:
            pass

    # ------------------------------------------------------------------ layout
    def _build(self) -> None:
        self.outer = tk.Frame(self.root, bg=BG)
        self.outer.pack(fill="both", expand=True, padx=10, pady=(7, 9))
        self._build_header()
        self._build_global()
        self._build_columns()
        self._build_footer()

    def _build_header(self) -> None:
        hdr = tk.Frame(self.outer, bg=BG)
        hdr.pack(fill="x", pady=(0, 7))
        left = tk.Frame(hdr, bg=BG)
        left.pack(side="left")
        tk.Label(left, text="WW CHEAT SHEET", bg=BG, fg=GOLD_BRIGHT, font=(F_BOLD, 13)).pack(side="left")
        tk.Label(left, text=f"   {DATA.get('title', 'Whirlwind')} · {DATA.get('variant', 'Endgame')} · {DATA.get('season', '')}",
                 bg=BG, fg=MUTED, font=(F_UI, 8)).pack(side="left", pady=(4, 0))
        self.key_btn = tk.Button(
            hdr, text=f"Hide/Show  {hotkey_display(self.cfg['hotkey'])}  ▾", command=self._open_hotkey_menu,
            bg=HEAD, fg=GOLD, activebackground=CARD_BORDER, activeforeground=GOLD_BRIGHT,
            relief="flat", bd=0, highlightthickness=1, highlightbackground=CARD_BORDER,
            padx=9, pady=3, cursor="hand2", font=(F_BOLD, 8),
        )
        self.key_btn.pack(side="right")
        self._style_button(self.key_btn)

    def _style_button(self, btn: tk.Button) -> None:
        btn.bind("<Enter>", lambda e: btn.configure(bg=CARD_BORDER))
        btn.bind("<Leave>", lambda e: btn.configure(bg=HEAD))

    def _build_global(self) -> None:
        card = tk.Frame(self.outer, bg=CARD, highlightbackground=CARD_BORDER, highlightthickness=1)
        card.pack(fill="x", pady=(0, 8))
        body = tk.Frame(card, bg=CARD)
        body.pack(fill="x", padx=10, pady=(6, 8))

        head = tk.Frame(body, bg=CARD)
        head.pack(fill="x", pady=(0, 3))
        tk.Label(head, text="GLOBAL STAT PRIORITIES  ·  ANY SLOT", bg=CARD, fg=GOLD, font=(F_BOLD, 8)).pack(side="left")
        tk.Label(head, text="aim for these totals on the character sheet", bg=CARD, fg=FAINT,
                 font=(F_UI, 8)).pack(side="right")

        grid = tk.Frame(body, bg=CARD)
        grid.pack(fill="x")
        priorities = DATA.get("priorities") or []
        for i, p in enumerate(priorities):
            cell = tk.Frame(grid, bg=CARD)
            cell.grid(row=i // 3, column=i % 3, sticky="w", padx=(0, 12), pady=0)
            tk.Label(cell, text=str(p.get("rank", "")), bg=BLUE_BG, fg=BLUE, font=(F_BOLD, 8),
                     width=2, bd=0, pady=0, highlightthickness=0).pack(side="left")
            name = GLOBAL_SHORT.get(p.get("short", ""), p.get("short") or p.get("name", ""))
            color = TEXT if (p.get("rank") or 99) <= 7 else MUTED
            tk.Label(cell, text=name, bg=CARD, fg=color, font=(F_UI, 8), bd=0, pady=0).pack(side="left", padx=(6, 5))
            target = p.get("target") or ""
            target = TARGET_SHORT.get(target, target)
            if target:
                tcolor = GREEN if (p.get("rank") or 99) <= 7 else FAINT
                tk.Label(cell, text=target, bg=CARD, fg=tcolor, font=(F_BOLD, 8), bd=0, pady=0).pack(side="left")

    def _build_columns(self) -> None:
        cols = tk.Frame(self.outer, bg=BG)
        cols.pack(fill="both", expand=True)
        for i in range(3):
            cols.grid_columnconfigure(i, weight=1, uniform="col")
        columns = []
        for i in range(3):
            frame = tk.Frame(cols, bg=BG)
            frame.grid(row=0, column=i, sticky="nsew", padx=(0, 5) if i == 0 else ((5, 0) if i == 2 else 5))
            columns.append(frame)

        items = {it["id"]: it for it in DATA.get("items") or []}
        layout = [
            ["tuskhelm", "chest", "gohrs", "tibaults"],                    # armor (top)
            ["boots", "amulet", "warpath", "elementalFate"],               # boots + jewelry
            ["channeling", "grandfather", "ramaladni", "heavyHitting"],    # weapons
        ]
        for col, ids in zip(columns, layout):
            for item_id in ids:
                if item_id in items:
                    self._card(col, items[item_id])

    def _reg(self, widget, normal: dict, done: dict):
        """Remember a card widget's normal and matched colours and make it clickable."""
        try:
            widget.configure(**normal)
        except Exception:
            pass
        if self._current_card is not None:
            self._card_style[self._current_card].append((widget, normal, done))
            widget.bind("<Button-1>", lambda _e, i=self._current_card: self.toggle_matched(i))
        try:
            widget.configure(cursor="hand2")
        except Exception:
            pass
        return widget

    def _card(self, parent: tk.Frame, item: dict) -> None:
        iid = item.get("id")
        accent = ACCENTS.get(iid, GOLD)
        self._current_card = iid
        self._card_style[iid] = []
        outer = tk.Frame(parent, bg=CARD, highlightbackground=CARD_BORDER, highlightthickness=1)
        outer.pack(fill="x", pady=(0, 5))
        self.card_frames.append(outer)
        self._reg(outer, {"bg": CARD, "highlightbackground": CARD_BORDER},
                         {"bg": MATCH_BG, "highlightbackground": MATCH_BORDER})
        stripe = tk.Frame(outer, bg=accent, width=4)
        stripe.pack(side="left", fill="y")
        self._reg(stripe, {"bg": accent}, {"bg": MATCH_STRIPE})
        body = tk.Frame(outer, bg=CARD)
        body.pack(side="left", fill="x", expand=True, padx=(7, 7), pady=(3, 4))
        self._reg(body, {"bg": CARD}, {"bg": MATCH_BG})

        head = tk.Frame(body, bg=CARD)
        head.pack(fill="x", pady=(0, 1))
        self._reg(head, {"bg": CARD}, {"bg": MATCH_BG})
        slot_lbl = tk.Label(head, text=item.get("slot", ""), font=(F_BOLD, 9),
                            bd=0, pady=0, highlightthickness=0)
        slot_lbl.pack(side="left")
        self._reg(slot_lbl, {"bg": CARD, "fg": accent}, {"bg": MATCH_BG, "fg": MATCH_TEXT})
        name_lbl = tk.Label(head, text="  " + item.get("name", ""), font=(F_UI, 8), bd=0, pady=0)
        name_lbl.pack(side="left")
        self._reg(name_lbl, {"bg": CARD, "fg": FAINT}, {"bg": MATCH_BG, "fg": MATCH_TEXT})
        if item.get("mythicOrder"):
            myth = tk.Label(head, text=f"MYTHIC #{item['mythicOrder']}", font=(F_BOLD, 7), padx=4, pady=0, bd=0)
            myth.pack(side="right")
            self._reg(myth, {"bg": PURPLE_BG, "fg": PURPLE}, {"bg": MATCH_BADGE, "fg": MATCH_TEXT})

        for row in item.get("rows") or []:
            self._row(body, row, accent)

        temper = item.get("temper")
        if temper:
            trow = tk.Frame(body, bg=CARD)
            trow.pack(fill="x", pady=(2, 0))
            self._reg(trow, {"bg": CARD}, {"bg": MATCH_BG})
            tbadge = tk.Label(trow, text="T", font=(F_BOLD, 7), width=2,
                              bd=0, pady=0, highlightthickness=0)
            tbadge.pack(side="left")
            self._reg(tbadge, {"bg": "#2a1f10", "fg": AMBER}, {"bg": MATCH_BADGE, "fg": MATCH_TEXT})
            tlabel = tk.Label(trow, text=f"Temper: {temper.get('label', '')}", font=(F_UI, 8),
                              anchor="w", bd=0, pady=0)
            tlabel.pack(side="left", padx=(6, 0))
            self._reg(tlabel, {"bg": CARD, "fg": AMBER}, {"bg": MATCH_BG, "fg": MATCH_TEXT})

        self._current_card = None
        if iid in self.matched:
            self._apply_matched(iid, True)

    def _row(self, parent: tk.Frame, row: dict, accent: str) -> None:
        unique = bool(row.get("unique"))
        rank = row.get("rank")
        top4 = isinstance(rank, int) and rank <= 4 and not unique
        r = tk.Frame(parent, bg=CARD)
        r.pack(fill="x")
        self._reg(r, {"bg": CARD}, {"bg": MATCH_BG})
        if unique:
            badge, bfg, bbg = "★", PURPLE, PURPLE_BG
        elif top4:
            badge, bfg, bbg = str(rank), "#0c0a08", accent
        else:
            badge, bfg, bbg = str(rank), FAINT, BADGE_DIM
        badge_lbl = tk.Label(r, text=badge, font=(F_BOLD, 7), width=2,
                             bd=0, pady=0, highlightthickness=0)
        badge_lbl.pack(side="left")
        self._reg(badge_lbl, {"bg": bbg, "fg": bfg},
                  {"bg": MATCH_BADGE if (top4 or unique) else MATCH_BADGE_DIM, "fg": MATCH_TEXT})
        if top4:
            label_fg = TEXT
        elif unique:
            label_fg = PURPLE
        else:
            label_fg = MUTED
        label = tk.Label(r, text=row.get("label", ""), font=(F_UI, 8), anchor="w",
                         bd=0, pady=0)
        label.pack(side="left", padx=(6, 0))
        self._reg(label, {"bg": CARD, "fg": label_fg}, {"bg": MATCH_BG, "fg": MATCH_TEXT})
        if row.get("mw"):
            # Masterwork marker: a small boxed capital M directly after the stat name.
            mcol = accent if top4 else MUTED
            mw = tk.Label(r, text="M", font=(F_BOLD, 7), padx=2, pady=0, bd=0,
                          highlightthickness=1, highlightbackground=mcol, highlightcolor=mcol)
            mw.pack(side="left", padx=(4, 0))
            self._reg(mw, {"bg": CARD, "fg": mcol, "highlightbackground": mcol, "highlightcolor": mcol},
                      {"bg": MATCH_BG, "fg": MATCH_TEXT,
                       "highlightbackground": MATCH_TEXT, "highlightcolor": MATCH_TEXT})

    def _apply_matched(self, iid: str, on: bool) -> None:
        for widget, normal, done in self._card_style.get(iid, []):
            try:
                widget.configure(**(done if on else normal))
            except Exception:
                pass

    def toggle_matched(self, iid: str) -> None:
        """Click a card: mark that slot as matching every recommendation (persisted), or clear it."""
        if iid not in self._card_style:
            return
        on = iid not in self.matched
        if on:
            self.matched.add(iid)
        else:
            self.matched.discard(iid)
        self.cfg["matched"] = sorted(self.matched)
        save_config(self.cfg)
        self._apply_matched(iid, on)

    def _build_footer(self) -> None:
        foot = tk.Frame(self.outer, bg=BG)
        foot.pack(fill="x", pady=(3, 0))
        self.status = tk.Label(foot, text="", bg=BG, fg=FAINT, font=(F_UI, 8), anchor="w")
        self.status.pack(side="left")
        tk.Label(foot, text="✓ = matched  ·  M = masterwork  ·  ★ unique  ·  T temper",
                 bg=BG, fg=FAINT, font=(F_UI, 8)).pack(side="right")
        self._update_status()

    def _update_status(self) -> None:
        hk = hotkey_display(self.cfg.get("hotkey", "F10"))
        if self.hotkey_ok:
            self.status.configure(text=f"{hk} show/hide  ·  click a card to mark it matched  ·  — minimize to taskbar",
                                  fg=FAINT)
        else:
            self.status.configure(text=f"{hk} is busy in another app — click the key button to pick another",
                                  fg=AMBER)

    # ------------------------------------------------------------------ hotkeys + visibility
    def _bind_hotkeys(self) -> None:
        for name, seq in TK_BINDS.items():
            self.root.bind(seq, lambda e, n=name: self._local_toggle(n))
        self.root.bind("<Escape>", lambda e: self.hide_sheet())

    def _local_toggle(self, name: str) -> None:
        # Win32 delivers the global hotkey while registered. This local fallback keeps the key
        # working when another app owns the global registration and this window is focused.
        if name == self.cfg.get("hotkey") and not self.hotkey_ok:
            self.toggle()

    def _open_hotkey_menu(self) -> None:
        menu = tk.Menu(self.root, tearoff=0, bg=CARD, fg=TEXT, activebackground=CARD_BORDER,
                       activeforeground=GOLD_BRIGHT, bd=1, relief="solid", font=(F_UI, 9))
        var = tk.StringVar(value=self.cfg.get("hotkey"))
        for name in HOTKEYS:
            label = hotkey_display(name) + ("   (current)" if name == self.cfg.get("hotkey") else "")
            menu.add_radiobutton(label=label, variable=var, value=name,
                                 command=lambda n=name: self.change_hotkey(n))
        menu.tk_popup(self.key_btn.winfo_rootx(), self.key_btn.winfo_rooty() + self.key_btn.winfo_height())

    def change_hotkey(self, name: str) -> None:
        if name not in HOTKEYS:
            return
        self.cfg["hotkey"] = name
        save_config(self.cfg)
        disp = hotkey_display(name)
        self.key_btn.configure(text=f"Hide/Show  {disp}  ▾")
        self.tray.toggle_label = f"Show / hide sheet  ({disp})"
        self.tray.tooltip = f"WW Cheat Sheet — {disp} shows / hides the sheet"
        self.hotkeys.register(name)
        self._update_status()

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "hotkey":
                    self.toggle()
                elif kind == "tray_toggle":
                    self.toggle()
                elif kind == "tray_quit":
                    self.on_close()
                elif kind == "hotkey_reg":
                    _name, ok = payload
                    self.hotkey_ok = bool(ok)
                    self._update_status()
        except queue.Empty:
            pass
        self._poll_id = self.root.after(35, self._poll_events)

    def _is_showing(self) -> bool:
        try:
            user32 = ctypes.windll.user32
            hwnd = self._hwnd()
            if self._cloaked or self._win32_hidden:
                return False
            return bool(user32.IsWindowVisible(hwnd)) and not bool(user32.IsIconic(hwnd))
        except Exception:
            return self.visible

    def toggle(self) -> None:
        if self._is_showing():
            self.hide_sheet()
        else:
            self.show_sheet()

    def _set_cloaked(self, on: bool) -> bool:
        """DWM cloak: makes the window invisible and click-through without destroying its painted
        surface, so uncloaking is instant and does not flash white like hide/show does."""
        try:
            value = ctypes.c_int(1 if on else 0)
            res = ctypes.windll.dwmapi.DwmSetWindowAttribute(self._hwnd(), 13, ctypes.byref(value),
                                                              ctypes.sizeof(value))
            return res == 0
        except Exception:
            return False

    def _is_foreground(self) -> bool:
        try:
            return ctypes.windll.user32.GetForegroundWindow() == self._hwnd()
        except Exception:
            return False

    def _focus_fallback(self) -> int:
        """Pick a window to hand focus to when the sheet is hidden while it is the active window."""
        user32 = ctypes.windll.user32
        mine = self._hwnd()
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
        def cb(h, _l):
            if h != mine and user32.IsWindowVisible(h) and not user32.IsIconic(h):
                buf = ctypes.create_unicode_buffer(256)
                user32.GetWindowTextW(h, buf, 256)
                if "diablo" in buf.value.lower():
                    found.append(h)
            return True

        try:
            user32.EnumWindows(cb, 0)
        except Exception:
            pass
        if found:
            return found[0]
        try:
            h = user32.GetWindow(mine, 2)  # GW_HWNDNEXT: next window below ours in z-order
            for _ in range(64):
                if not h:
                    break
                cls = ctypes.create_unicode_buffer(128)
                user32.GetClassNameW(h, cls, 128)
                if (h != mine and user32.IsWindowVisible(h) and not user32.IsIconic(h)
                        and cls.value != "WWCheatSheetTrayClass"):
                    buf = ctypes.create_unicode_buffer(256)
                    user32.GetWindowTextW(h, buf, 256)
                    if buf.value:
                        return h
                h = user32.GetWindow(h, 2)
        except Exception:
            pass
        return 0

    def _handoff_focus(self) -> None:
        try:
            user32 = ctypes.windll.user32
            if user32.GetForegroundWindow() != self._hwnd():
                return
            target = self._focus_fallback()
            if not target:
                return
            user32.SetForegroundWindow(target)
            if user32.GetForegroundWindow() == self._hwnd():
                # Foreground lock: a synthetic Alt tap unlocks SetForegroundWindow.
                user32.keybd_event(0x12, 0, 0, 0)
                user32.SetForegroundWindow(target)
                user32.keybd_event(0x12, 0, 2, 0)
        except Exception:
            pass

    def hide_sheet(self) -> None:
        hwnd = self._hwnd()
        if self._cloaked or self._win32_hidden:
            self.visible = False
            return
        was_foreground = self._is_foreground()
        if self._set_cloaked(True):
            # The painted surface stays intact, so showing again is a single DWM uncloak instead
            # of a full Tk repaint (which used to flash white for a moment).
            self._cloaked = True
            self._win32_hidden = False
            self.taskbar.delete(hwnd)  # tray icon only while hidden: drop the taskbar button
            if was_foreground:
                self._handoff_focus()
        else:
            # Fallback for systems without DWM composition.
            try:
                ctypes.windll.user32.ShowWindow(hwnd, 0)  # SW_HIDE
                self.root.update_idletasks()
            except Exception:
                self.root.withdraw()
            self._cloaked = False
            self._win32_hidden = True
            self.taskbar.delete(hwnd)
        self.visible = False

    def show_sheet(self) -> None:
        # Uncloak / restore without activating the sheet, so the game keeps keyboard focus while
        # the sheet sits on top.
        try:
            user32 = ctypes.windll.user32
            hwnd = self._hwnd()
            if self._win32_hidden or user32.IsIconic(hwnd):
                user32.ShowWindow(hwnd, 4)  # SW_SHOWNOACTIVATE restores minimized without focus
            if self._cloaked:
                self._set_cloaked(False)
                self._cloaked = False
            self._win32_hidden = False
            self.taskbar.add(hwnd)  # taskbar button returns with the visible sheet
            user32.SetWindowPos(hwnd, -1, 0, 0, 0, 0, 0x0001 | 0x0002 | 0x0010)  # TOPMOST, NOSIZE|NOMOVE|NOACTIVATE
            self.root.update_idletasks()
        except Exception:
            self.root.deiconify()
            self.root.attributes("-topmost", True)
            self.root.lift()
        self.visible = True

    # ------------------------------------------------------------------ shutdown
    def on_close(self) -> None:
        try:
            if getattr(self, "_poll_id", None):
                self.root.after_cancel(self._poll_id)
                self._poll_id = None
        except Exception:
            pass
        try:
            self._remember_position()
            save_config(self.cfg)
        except Exception:
            pass
        try:
            self.hotkeys.unregister()
        except Exception:
            pass
        try:
            self.tray.stop()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass


def main() -> int:
    root = tk.Tk()
    app = CheatSheetApp(root)
    app_ref = app  # keep a reference for the lifetime of the main loop
    _ = app_ref
    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
