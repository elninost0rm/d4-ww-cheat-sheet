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
    "Ctrl+Alt+D": (0x44, 0x0001 | 0x0002),
    "Ctrl+Shift+D": (0x44, 0x0002 | 0x0004),
}
TK_BINDS = {
    "F6": "<F6>", "F7": "<F7>", "F8": "<F8>", "F9": "<F9>", "F10": "<F10>", "F11": "<F11>",
    "Ctrl+Alt+D": "<Control-Alt-d>",
    "Ctrl+Shift+D": "<Control-Shift-d>",
}
DEFAULT_CONFIG = {"hotkey": "F10", "x": 12, "y": 12}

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


# ----------------------------------------------------------------------------- app
class CheatSheetApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.cfg = load_config()
        self.events: queue.Queue = queue.Queue()
        self.hotkeys = HotkeyManager(self.events)
        self.hotkey_ok = False
        self.visible = True
        self.width = 920
        self.card_frames: list[tk.Frame] = []

        self._setup_window()
        self._build()
        self._finish_geometry()
        self._bind_hotkeys()
        self.hotkeys.register(self.cfg["hotkey"])
        self.root.after(40, self._poll_events)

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
            hdr, text=f"Hide/Show  {self.cfg['hotkey']}  ▾", command=self._open_hotkey_menu,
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

    def _card(self, parent: tk.Frame, item: dict) -> None:
        accent = ACCENTS.get(item.get("id"), GOLD)
        outer = tk.Frame(parent, bg=CARD, highlightbackground=CARD_BORDER, highlightthickness=1)
        outer.pack(fill="x", pady=(0, 5))
        self.card_frames.append(outer)
        tk.Frame(outer, bg=accent, width=4).pack(side="left", fill="y")
        body = tk.Frame(outer, bg=CARD)
        body.pack(side="left", fill="x", expand=True, padx=(7, 7), pady=(3, 4))

        head = tk.Frame(body, bg=CARD)
        head.pack(fill="x", pady=(0, 1))
        tk.Label(head, text=item.get("slot", ""), bg=CARD, fg=accent, font=(F_BOLD, 9),
                 bd=0, pady=0, highlightthickness=0).pack(side="left")
        tk.Label(head, text="  " + item.get("name", ""), bg=CARD, fg=FAINT, font=(F_UI, 8),
                 bd=0, pady=0).pack(side="left")
        if item.get("mythicOrder"):
            tk.Label(head, text=f"MYTHIC #{item['mythicOrder']}", bg=PURPLE_BG, fg=PURPLE,
                     font=(F_BOLD, 7), padx=4, pady=0, bd=0).pack(side="right")

        for row in item.get("rows") or []:
            self._row(body, row, accent)

        temper = item.get("temper")
        if temper:
            trow = tk.Frame(body, bg=CARD)
            trow.pack(fill="x", pady=(2, 0))
            tk.Label(trow, text="T", bg="#2a1f10", fg=AMBER, font=(F_BOLD, 7), width=2,
                     bd=0, pady=0, highlightthickness=0).pack(side="left")
            tk.Label(trow, text=f"Temper: {temper.get('label', '')}", bg=CARD, fg=AMBER,
                     font=(F_UI, 8), anchor="w", bd=0, pady=0).pack(side="left", padx=(6, 0))

    def _row(self, parent: tk.Frame, row: dict, accent: str) -> None:
        unique = bool(row.get("unique"))
        rank = row.get("rank")
        top4 = isinstance(rank, int) and rank <= 4 and not unique
        r = tk.Frame(parent, bg=CARD)
        r.pack(fill="x")
        if unique:
            badge, bfg, bbg = "★", PURPLE, PURPLE_BG
        elif top4:
            badge, bfg, bbg = str(rank), "#0c0a08", accent
        else:
            badge, bfg, bbg = str(rank), FAINT, BADGE_DIM
        tk.Label(r, text=badge, bg=bbg, fg=bfg, font=(F_BOLD, 7), width=2,
                 bd=0, pady=0, highlightthickness=0).pack(side="left")
        if top4:
            label_fg = TEXT
        elif unique:
            label_fg = PURPLE
        else:
            label_fg = MUTED
        tk.Label(r, text=row.get("label", ""), bg=CARD, fg=label_fg, font=(F_UI, 8), anchor="w",
                 bd=0, pady=0).pack(side="left", padx=(6, 0))
        if row.get("mw"):
            tk.Label(r, text="↑", bg=CARD, fg=accent if top4 else MUTED, font=(F_BOLD, 8),
                     bd=0, pady=0).pack(side="right", padx=(0, 2))

    def _build_footer(self) -> None:
        foot = tk.Frame(self.outer, bg=BG)
        foot.pack(fill="x", pady=(3, 0))
        self.status = tk.Label(foot, text="", bg=BG, fg=FAINT, font=(F_UI, 8), anchor="w")
        self.status.pack(side="left")
        tk.Label(foot, text="↑ masterwork priority   ·   ★ unique effect   ·   T temper target",
                 bg=BG, fg=FAINT, font=(F_UI, 8)).pack(side="right")
        self._update_status()

    def _update_status(self) -> None:
        hk = self.cfg.get("hotkey", "F10")
        if self.hotkey_ok:
            self.status.configure(text=f"{hk} hides / shows this sheet without leaving the game   ·   — minimizes to taskbar",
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
            label = name + ("   (current)" if name == self.cfg.get("hotkey") else "")
            menu.add_radiobutton(label=label, variable=var, value=name,
                                 command=lambda n=name: self.change_hotkey(n))
        menu.tk_popup(self.key_btn.winfo_rootx(), self.key_btn.winfo_rooty() + self.key_btn.winfo_height())

    def change_hotkey(self, name: str) -> None:
        if name not in HOTKEYS:
            return
        self.cfg["hotkey"] = name
        save_config(self.cfg)
        self.key_btn.configure(text=f"Hide/Show  {name}  ▾")
        self.hotkeys.register(name)
        self._update_status()

    def _poll_events(self) -> None:
        try:
            while True:
                kind, payload = self.events.get_nowait()
                if kind == "hotkey":
                    self.toggle()
                elif kind == "hotkey_reg":
                    _name, ok = payload
                    self.hotkey_ok = bool(ok)
                    self._update_status()
        except queue.Empty:
            pass
        self.root.after(35, self._poll_events)

    def _is_showing(self) -> bool:
        try:
            user32 = ctypes.windll.user32
            hwnd = self._hwnd()
            return bool(user32.IsWindowVisible(hwnd)) and not bool(user32.IsIconic(hwnd))
        except Exception:
            return self.visible

    def toggle(self) -> None:
        if self._is_showing():
            self.hide_sheet()
        else:
            self.show_sheet()

    def hide_sheet(self) -> None:
        # Win32 SW_HIDE: the window disappears from the screen without touching the taskbar or
        # stealing focus from Diablo IV.
        try:
            ctypes.windll.user32.ShowWindow(self._hwnd(), 0)  # SW_HIDE
            self.root.update_idletasks()
        except Exception:
            self.root.withdraw()
        self.visible = False

    def show_sheet(self) -> None:
        # SW_SHOWNOACTIVATE brings the sheet back (also from minimized) without activating it, so
        # the game keeps keyboard focus while the sheet sits on top.
        try:
            user32 = ctypes.windll.user32
            hwnd = self._hwnd()
            user32.ShowWindow(hwnd, 4)  # SW_SHOWNOACTIVATE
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
            self._remember_position()
            save_config(self.cfg)
        except Exception:
            pass
        try:
            self.hotkeys.unregister()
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
