"""Regression checks for WW Cheat Sheet.

Run from the project folder with:  python tests/test_cheatsheet.py
The data checks need no display; the layout smoke test opens a hidden Tk window briefly.
"""
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import cheatsheet  # noqa: E402
from sheet_data import DATA  # noqa: E402

passed = 0


def test(name, fn):
    global passed
    try:
        fn()
        passed += 1
        print("  ok  " + name)
    except Exception as exc:  # noqa: BLE001
        print(f"FAIL  {name}\n      {exc}")
        raise


def make_offscreen_app():
    """Build the real app on a window parked far off-screen so tests never pop up or flash."""
    import tkinter as tk

    root = tk.Tk()
    app = cheatsheet.CheatSheetApp(root, show=False)
    root.geometry(f"{app.width}x{app.height}+-4000+-4000")
    root.deiconify()
    root.update()
    return root, app


def check_data():
    items = DATA["items"]
    priorities = DATA["priorities"]
    assert len(priorities) == 9, len(priorities)
    assert [p["rank"] for p in priorities] == list(range(1, 10))
    assert [p["short"] for p in priorities] == [
        "Cooldown Reduction", "Crit Chance", "Attack Speed", "Max Resource", "Skill Ranks",
        "Crit Damage Mult", "Vulnerable Mult", "Phys / All Mult", "Strength",
    ]
    assert len(items) == 12, len(items)
    for it in items:
        assert it["id"] and it["slot"] and it["name"], it
        rows = it["rows"]
        numbered = [r for r in rows if not r.get("unique")]
        assert [r["rank"] for r in numbered[:4]] == [1, 2, 3, 4], (it["id"], numbered)
        assert all(r["label"] for r in rows), it["id"]
        assert it["temper"] and it["temper"]["label"], it["id"]
        assert sum(1 for r in rows if r.get("mw")) == 1, (it["id"], "one masterworked stat per piece")
    mythics = {it["id"]: it["mythicOrder"] for it in items if it.get("mythicOrder")}
    assert mythics == {"gohrs": 1, "ramaladni": 2, "tuskhelm": 3, "tibaults": 4}, mythics


def check_life_is_shared_across_slots():
    # Maximum Life is a top-four roll on most guide pieces even though it is not a global priority.
    life_top4 = []
    for it in DATA["items"]:
        for row in it["rows"]:
            if row["label"] == "Maximum Life" and not row.get("unique") and row["rank"] <= 4:
                life_top4.append(it["id"])
    assert len(life_top4) == 8, life_top4
    assert all("Life" not in p["short"] for p in DATA["priorities"]), "Life is not one of the nine global priorities"


def check_accents():
    for it in DATA["items"]:
        color = cheatsheet.ACCENTS.get(it["id"])
        assert color and len(color) == 7 and color.startswith("#"), (it["id"], color)
    assert len(set(cheatsheet.ACCENTS.values())) == 12, "each piece should have its own accent colour"


def check_config_defaults():
    old = cheatsheet.CONFIG_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cheatsheet.CONFIG_PATH = Path(tmp) / "config.json"
            cfg = cheatsheet.load_config()
            assert cfg["hotkey"] == "F10", cfg
            assert cfg["x"] == 0 and cfg["y"] == 0, "the sheet should anchor to the top-left corner on launch"
            assert cfg["matched"] == [], cfg
            cfg["hotkey"] = "F8"
            cfg["x"] = 300
            cheatsheet.save_config(cfg)
            again = cheatsheet.load_config()
            assert again["hotkey"] == "F8" and again["x"] == 300, again
            matched_cfg = cheatsheet.load_config()
            assert matched_cfg["matched"] == [], matched_cfg
            (Path(tmp) / "config.json").write_text('{"hotkey": "NotAKey", "matched": "nope"}', encoding="utf-8")
            fixed = cheatsheet.load_config()
            assert fixed["hotkey"] == "F10" and fixed["matched"] == [], fixed
    finally:
        cheatsheet.CONFIG_PATH = old


def check_tray_icon():
    import tkinter as tk

    old = cheatsheet.CONFIG_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cheatsheet.CONFIG_PATH = Path(tmp) / "config.json"
            root = tk.Tk()
            root.withdraw()
            try:
                app = cheatsheet.CheatSheetApp(root, show=False)
                assert app.tray.started.wait(4), "tray icon thread should start"
                assert app.tray.ok, "Shell_NotifyIcon should register the tray icon"
                label = app.tray.toggle_label
                assert "F10" in label, label
                app.change_hotkey("F9")
                assert "F9" in app.tray.toggle_label and "F9" in app.tray.tooltip, app.tray.toggle_label
                app.on_close()
                assert app.tray.thread is None, "tray icon thread should stop on close"
            finally:
                try:
                    root.destroy()
                except Exception:
                    pass
    finally:
        cheatsheet.CONFIG_PATH = old


def check_layout_smoke():
    import tkinter as tk

    old = cheatsheet.CONFIG_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cheatsheet.CONFIG_PATH = Path(tmp) / "config.json"
            root = tk.Tk()
            root.withdraw()
            try:
                app = cheatsheet.CheatSheetApp(root, show=False)
                root.update_idletasks()
                assert len(app.card_frames) == 12, len(app.card_frames)
                assert app.width == 920, app.width
                assert 560 <= app.height <= 700, f"sheet height {app.height} should stay compact"
                assert app.key_btn.cget("text").startswith("Hide/Show  F10"), app.key_btn.cget("text")
                # Every card shows exactly one boxed "M" masterwork marker next to its stat,
                # and no far-right arrow markers remain.
                for iid, styles in app._card_style.items():
                    texts = [w.cget("text") for w, _n, _d in styles if isinstance(w, tk.Label)]
                    assert texts.count("M") == 1, (iid, texts.count("M"))
                    assert "↑" not in texts, iid
                app.on_close()
            finally:
                try:
                    root.destroy()
                except Exception:
                    pass
    finally:
        cheatsheet.CONFIG_PATH = old


def check_hide_show_is_instant_cloak():
    import tkinter as tk

    old = cheatsheet.CONFIG_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cheatsheet.CONFIG_PATH = Path(tmp) / "config.json"
            root, app = make_offscreen_app()
            try:
                assert app._is_showing(), "sheet should start visible (off-screen in tests)"
                calls = []
                orig_add, orig_delete = app.taskbar.add, app.taskbar.delete
                app.taskbar.add = lambda hwnd: (calls.append("add"), orig_add(hwnd))[1]
                app.taskbar.delete = lambda hwnd: (calls.append("delete"), orig_delete(hwnd))[1]
                app.hide_sheet()
                root.update()
                assert not app._is_showing(), "hidden sheet should not count as showing"
                assert app._cloaked, "hide should use DWM cloaking so the painted surface survives"
                assert "delete" in calls, "hiding should remove the taskbar button (tray icon only)"
                app.show_sheet()
                root.update()
                assert app._is_showing() and not app._cloaked, "show should simply uncloak"
                assert calls[-1] == "add", "showing should bring the taskbar button back"
                assert app.taskbar.ptr is not None, "ITaskbarList should be available on Windows"
                app.on_close()
            finally:
                try:
                    root.destroy()
                except Exception:
                    pass
    finally:
        cheatsheet.CONFIG_PATH = old


def check_matched_toggle_and_persistence():
    import json
    import tkinter as tk

    old = cheatsheet.CONFIG_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cheatsheet.CONFIG_PATH = cfg_path
            root, app = make_offscreen_app()
            try:
                # A real click on a label inside the Gloves card marks the card matched.
                label = next(w for w, n, d in app._card_style["gohrs"]
                             if isinstance(w, tk.Label) and w.cget("text") == "Critical Strike Chance")
                label.event_generate("<Button-1>")
                root.update()
                assert app.matched == {"gohrs"}, app.matched
                outer = app.card_frames[2]
                assert outer.cget("bg") == cheatsheet.MATCH_BG, outer.cget("bg")
                assert label.cget("fg") == cheatsheet.MATCH_TEXT, label.cget("fg")
                saved = json.loads(cfg_path.read_text(encoding="utf-8"))
                assert saved["matched"] == ["gohrs"], saved
                app.toggle_matched("tuskhelm")
                root.update()
                app.toggle_matched("gohrs")  # clicking again clears it
                root.update()
                assert app.matched == {"tuskhelm"}, app.matched
                assert app.card_frames[2].cget("bg") == cheatsheet.CARD, "cleared card returns to the dark style"
                app.on_close()
            finally:
                try:
                    root.destroy()
                except Exception:
                    pass
            # Reopen the app on the same config: the matched slot persists and is drawn green.
            root2, app2 = make_offscreen_app()
            try:
                assert app2.matched == {"tuskhelm"}, app2.matched
                first_card = app2.card_frames[0]
                assert first_card.cget("bg") == cheatsheet.MATCH_BG, "restored card should start matched"
                app2.on_close()
            finally:
                try:
                    root2.destroy()
                except Exception:
                    pass
    finally:
        cheatsheet.CONFIG_PATH = old


def check_masterwork_markers():
    import tkinter as tk

    old = cheatsheet.CONFIG_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cheatsheet.CONFIG_PATH = Path(tmp) / "config.json"
            root = tk.Tk()
            root.withdraw()
            try:
                app = cheatsheet.CheatSheetApp(root, show=False)
                root.update_idletasks()
                for iid, styles in app._card_style.items():
                    labels = [w for w, _n, _d in styles if isinstance(w, tk.Label)]
                    m_widgets = [w for w in labels if w.cget("text") == "M"]
                    assert len(m_widgets) == 1, (iid, len(m_widgets))
                    marker = m_widgets[0]
                    assert int(marker.cget("highlightthickness")) == 1, "M sits inside a square border"
                    assert str(marker.pack_info().get("side")) == "left", "M is packed next to the stat"
                    assert all(w.cget("text") != "↑" for w in labels), "old far-right arrow must be gone"
                # On Gloves the M belongs directly after Vulnerable Damage Mult.
                labels = [w for w, _n, _d in app._card_style["gohrs"] if isinstance(w, tk.Label)]
                texts = [w.cget("text") for w in labels]
                idx = texts.index("Vulnerable Damage Mult")
                assert texts[idx + 1] == "M", texts[idx:idx + 3]
                app.on_close()
            finally:
                try:
                    root.destroy()
                except Exception:
                    pass
    finally:
        cheatsheet.CONFIG_PATH = old


def check_mouse3_hotkey():
    import json
    import time

    old = cheatsheet.CONFIG_PATH
    try:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cheatsheet.CONFIG_PATH = cfg_path
            assert "Mouse3" in cheatsheet.HOTKEYS, "middle mouse must be a hotkey option"
            assert cheatsheet.hotkey_display("Mouse3") == "Middle Mouse"
            root, app = make_offscreen_app()
            try:
                def wait_for(pred, timeout=4.0):
                    end = time.time() + timeout
                    while time.time() < end:
                        root.update()
                        time.sleep(0.01)
                        if pred():
                            return True
                    return False

                app.change_hotkey("Mouse3")
                assert wait_for(lambda: app.hotkey_ok and app.hotkeys._mouse_proc is not None), \
                    "the WH_MOUSE_LL hook should register"
                assert app.cfg["hotkey"] == "Mouse3"
                assert "Middle Mouse" in app.key_btn.cget("text")
                assert "Middle Mouse" in app.tray.toggle_label and "Middle Mouse" in app.tray.tooltip
                assert json.loads(cfg_path.read_text(encoding="utf-8"))["hotkey"] == "Mouse3"
                # Drive the hook callback directly (no synthetic global mouse input): a middle
                # button press (WM_MBUTTONDOWN) is swallowed and toggles the sheet.
                showing = app._is_showing()
                assert app.hotkeys._mouse_proc(0, 0x0207, 0) == 1, "the middle click should be consumed"
                assert wait_for(lambda: app._is_showing() != showing), "middle click should hide/show the sheet"
                showing = app._is_showing()
                app.hotkeys._mouse_proc(0, 0x0207, 0)
                assert wait_for(lambda: app._is_showing() != showing), "second middle click should toggle back"
                # Non-middle mouse messages pass through untouched (CallNextHookEx result).
                assert app.hotkeys._mouse_proc(0, 0x0200, 0) == 0, "other mouse messages pass through"
                app.change_hotkey("F10")
                assert wait_for(lambda: app.hotkey_ok), "keyboard hotkey should register again"
                assert app.hotkeys._mouse_proc is None, "mouse hook should be released"
                app.on_close()
            finally:
                try:
                    root.destroy()
                except Exception:
                    pass
    finally:
        cheatsheet.CONFIG_PATH = old


def main():
    print("WW Cheat Sheet")
    test("data holds 9 global priorities and 12 guide pieces with top four, unique and temper rows", check_data)
    test("Maximum Life is a top-four roll on 8 of 12 pieces", check_life_is_shared_across_slots)
    test("every piece has its own accent colour", check_accents)
    test("config defaults to F10, anchors to 0,0, and repairs invalid values", check_config_defaults)
    test("tray icon registers on start, follows hotkey changes and stops on close", check_tray_icon)
    test("the window builds 12 cards, stays compact and shows the hotkey button", check_layout_smoke)
    test("hide/show cloaks (no white flash) and drops/restores the taskbar button", check_hide_show_is_instant_cloak)
    test("clicking a card marks it matched (solid green), toggles off, and persists in config", check_matched_toggle_and_persistence)
    test("every card has one boxed M masterwork marker next to its stat (no far-right arrows)", check_masterwork_markers)
    test("middle mouse is a hotkey option: low-level hook toggles, consumes the click, releases cleanly", check_mouse3_hotkey)
    print(f"\n{passed} checks passed.")


if __name__ == "__main__":
    main()
