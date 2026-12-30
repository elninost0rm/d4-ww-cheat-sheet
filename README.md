# WW Cheat Sheet

A tiny always-on-top **cheat sheet** for the Whirlwind Barbarian (Endgame, Season 16). It shows the
stat priorities from the Maxroll guide on one compact, colour-coded panel so you can glance at the
slot you are hovering in Diablo IV instead of alt-tabbing to the guide.

No OCR, no screen capture, no network, no Node, no Tesseract — just the goals, laid out for your
eyes.

![WW Cheat Sheet layout](docs/screenshot.png)

## How to use it

- Double-click **`WW Cheat Sheet`** on the desktop, or run **`start_cheatsheet.bat`**.
- It opens anchored at **0,0 — the very top-left corner of the screen**, pinned above other
  windows, clear of the lower-right inventory and character panels in Diablo IV.
- Hover an item in game, look at the matching card, press the hotkey when you are done.
- **Click a card** when your equipped item in that slot already has every recommendation shown —
  the whole card turns **solid green with white text** so you know at a glance that slot is done
  and you are only hunting bigger rolls / greater affixes. Click it again to clear the mark. The
  marked slots are saved to `config.json` (`"matched": [...]`) and come back on the next launch.
- **F10** (default, configurable) hides the sheet. Press **F10** again to bring it back. It comes
  back **without taking focus from the game**, so Diablo IV stays active and your character keeps
  moving/attacking only as before.
- **A tray icon stays in the Windows notification area the whole time the app is running** — even
  while the sheet is hidden, so you always know it is there.
  - **Left-click** the tray icon: show / hide the sheet (same as F10).
  - **Right-click** the tray icon: menu with **Show / hide sheet** and **Quit WW Cheat Sheet**.
  - Hover the tray icon: tooltip reminds you which key toggles the sheet.
- **While hidden with F10 the tray icon is the only entry**: the taskbar button is removed too, so
  you do not get a second, useless taskbar button for a sheet you cannot see. Showing the sheet
  again brings its taskbar button back.
- **Minimise** it to the taskbar with the normal title-bar button while the sheet is visible — it
  keeps running in the background, and F10 or the tray icon still brings it back.
- **Drag** it by the title bar if you want it somewhere else; the position is remembered from then
  on (delete `config.json` to snap back to 0,0 on the next launch).
- **Close** (X) quits and removes the tray icon. There is no background process left behind.
- Click **Hide/Show  F10 ▾** in the top-right of the sheet to pick another hotkey: F6–F11,
  **Middle Mouse**, Ctrl+Alt+D or Ctrl+Shift+D. The choice is saved to `config.json` next to the
  app and the tray menu label updates to match (e.g. `Show / hide sheet (Middle Mouse)`).
- **Middle Mouse** is registered with a low-level mouse hook (`WH_MOUSE_LL`) rather than a
  keyboard hotkey, because Windows' `RegisterHotKey` only handles keys. The middle click is
  **consumed** while it is the active hotkey, so it toggles the sheet instead of also triggering
  anything in the game or on the desktop. `Hide/Show  Middle Mouse ▾` shows in the header when
  selected.

## Why showing it is instant

The sheet is painted once. Hiding via F10 **cloaks** the window with the Windows Desktop Window
Manager (`DwmSetWindowAttribute` `DWMWA_CLOAK`) instead of unmapping it. The painted surface stays
intact, so pressing F10 again is a single uncloak: the sheet is back in the same frame, with no
white erase/repaint flash and no focus change. A cloaked window is click-through and out of
Alt-Tab / the taskbar's window list while hidden.

Because a cloaked window still counts as a normal app window, the scanner also calls
`ITaskbarList::DeleteTab` when hiding, which removes the taskbar button outright — so a hidden
sheet is **only** the tray icon. `ITaskbarList::AddTab` puts the taskbar button back when the sheet
is shown again (so minimise-to-taskbar still works when it is visible).

If the sheet happened to be the active window when you hide it (for example right after dragging
it), focus is handed to Diablo IV if it is open, otherwise to the next window in the z-order. On
systems without DWM composition it falls back to the old Win32 hide/show.

## What is on the sheet

### Global Stat Priorities (any slot)

Nine character-level targets, in the guide's order:

| # | Priority | Target |
| --- | --- | --- |
| 1 | Cooldown Reduction | 60% |
| 2 | Critical Strike Chance | 100% |
| 3 | Attack Speed | 67.2%+ |
| 4 | Maximum Resource | 200+ |
| 5 | Skill Ranks | 35+ |
| 6 | Critical Strike Damage Multiplier | as much as possible |
| 7 | Vulnerable Damage Multiplier | as much as possible |
| 8 | Physical / All Damage Multiplier | least important |
| 9 | Strength | 2500+ |

### Per-piece priorities

Each piece on the Equipment tab gets its own colour-coded card. The numbered rows 1–4 are the
guide's **needed** stats for that slot; a small boxed **M** sits directly after the stat the guide
marks as its masterwork priority. Rows 5+ are
secondary/dimmed. `★` is the item's unique effect. `T` is the recommended temper.

| Slot | Guide item | 1–4 (top four) | 5+ / unique | Temper (T) |
| --- | --- | --- | --- | --- |
| **Helm** | Tuskhelm of Joritz | Cooldown Reduction [M], Maximum Resource, Strength, Maximum Life | Unique Effect | Armor |
| **Chest** | Heavenly Strength | Maximum Resource [M], Strength, Maximum Life, Armor | — | Maximum Life |
| **Gloves** | Gohr's Grips | Critical Strike Chance, Vulnerable Damage Mult [M], Crit Damage Mult, Ranks to Whirlwind | Unique Effect | Critical Strike Damage |
| **Pants** | Tibault's Will | Strength [M], Maximum Life, Armor, Fury Regeneration | Physical Resistance, Unique Effect | Maximum Life |
| **Boots** | Earthstriker's | Strength [M], Movement Speed, Fury Regeneration, Maximum Life | — | Movement Speed |
| **Amulet** | Crushing | Cooldown Reduction, Vulnerable Damage Mult [M], Critical Strike Chance, Crit Damage Mult | Physical Damage Mult, Strength | Cooldown Reduction |
| **Left Ring** | Warpath | Cooldown Reduction [M], Vulnerable Damage Mult, Crit Damage Mult, Attack Speed | — | Cooldown Reduction |
| **Right Ring** | Elemental Fate | Cooldown Reduction [M], Vulnerable Damage Mult, Crit Damage Mult, Attack Speed | Strength | Cooldown Reduction |
| **2H Mace** | Channeling | Crit Damage Mult [M], Weapon Damage, Strength, Maximum Life | — | Critical Strike Chance |
| **2H Sword** | The Grandfather | Critical Strike Chance [M], Strength, Maximum Life, Crit Damage Mult | Unique Effect | Critical Strike Chance |
| **Main Hand** | Ramaladni's | Crit Damage Mult [M], Maximum Resource, Strength, Maximum Life | Physical Damage Mult, All Damage Mult, Unique Effect | Critical Strike Chance |
| **Off Hand** | Heavy Hitting | Crit Damage Mult [M], Strength, Maximum Life, Physical Damage Mult | — | Critical Strike Chance |

The sheet does not print the global list again on each card: **any** of the nine global priorities
counts anywhere, and the numbered card adds what that slot wants on top (Maximum Life, Armor, Fury
Regeneration, Movement Speed, Weapon Damage…). That is why Maximum Life — a top-four roll on 8 of
the 12 pieces — appears on most cards even though it is not a global priority.

### Reading it at a glance

- Each card has its own **accent colour** (left bar, slot name, numbered badges) so you can jump
  straight to the slot you are hovering: Helm amber, Chest sky, Gloves coral, Pants violet, Boots
  green, Amulet teal, Left Ring pink, Right Ring orchid, weapons orange/gold.
- **Bright rows with coloured number badges** = the top four you want on that piece.
- **Dim grey rows** = listed lower (#5+) or the unique effect — nice to have, not the target.
- **A small boxed `M` directly after a stat** = that stat is the guide's masterwork priority for
  this piece.
- **Amber `T` row** = what to put in the tempered slot.
- **Purple `MYTHIC #n`** = one of the four Mythic priority items (1 Gohr's, 2 Ramaladni's,
  3 Tuskhelm, 4 Tibault's).
- **Solid green card with white text** = you clicked it, meaning that slot is matched/done; you
  are only looking for better numbers or greater affixes there. Click again to return it to normal.
- **A hand cursor** over every card shows it is clickable. The footer legend (`✓ = matched`)
  reminds you what the green means.

## Files

| File | Purpose |
| --- | --- |
| `cheatsheet.py` | The Tk overlay: layout, global hotkey, tray icon, taskbar-button handling, hide/show, minimise, config. |
| `sheet_data.py` | The scraped guide snapshot as plain data: 9 global priorities + 12 Equipment-tab pieces. |
| `start_cheatsheet.bat` | Double-click launcher (uses `pythonw`, no console window). |
| `assets/icon.ico` | Window / shortcut icon. |
| `tests/test_cheatsheet.py` | Data and layout regression checks. |
| `config.json` | Created at runtime: chosen hotkey, window position and the `matched` slot ids. |

Requirements: Python 3.12 with tkinter (bundled on Windows). Nothing else.

### Tests

```powershell
cd "C:\WW Cheat Sheet"
python tests/test_cheatsheet.py
```

Covers the 12 guide pieces, nine global priorities, top-four rows, boxed M masterwork markers,
tempers, Mythic order, the
cumulative Maximum Life count (8 of 12), per-piece accent colours, config defaults (F10, anchored
at 0,0) and repair, tray icon registration / hotkey label sync / clean stop, and a layout smoke
test (12 cards, 920 px wide, compact height, hotkey button present). The hide/show check asserts
the window is cloaked (no repaint flash) and that hiding removes the taskbar button
(`ITaskbarList::DeleteTab`) while showing adds it back. The matched test clicks a card, checks the
solid green style and white text, toggles it off, and reopens the app to confirm `config.json`
persists the marked slot. The Middle Mouse check registers the hook, drives its callback to toggle
the sheet (asserting the click is consumed and the hook is released), and switches back to F10.
All window-based tests park the window far off-screen or keep it withdrawn, so running the suite
never pops anything up.

## Data source

- Maxroll: <https://maxroll.gg/d4/build-guides/whirlwind-barbarian-guide>
- *Whirlwind Barbarian Endgame Build Guide for Diablo IV Season 16 – Tyrael's Gambit* by AoinoMiku,
  updated 2026-12-30.
- Taken from the **Equipment → Stat Priorities** section: the nine global priorities, plus each
  Equipment-tab item's numbered Stat Priority list and its tooltip (the stats the guide's own
  selected item shows). `sheet_data.py` keeps the labels shortened for the sheet.
- If Maxroll changes the build, edit `sheet_data.py` (every entry is a plain list of rows, temper
  label and name) or regenerate it from the updated profile.

## Notes and limits

- The sheet shows the **guide's goals**, not your character. You still compare by eye; it does not
  read your tooltips or totals.
- It is pinned on top while visible; if a fullscreen game hides it, use Windowed (Borderless) or
  make sure the sheet was shown with F10 after the game gained focus.
- The guide snapshot is frozen to the date above.
