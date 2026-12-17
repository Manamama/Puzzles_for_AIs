---
name: linux-gui-automation
description: >-
  Observe and control a live Linux desktop from an agent shell — GNOME Wayland
  tested on Zorin OS 18.2 (GNOME Shell 46). Full-desktop and active-window
  screenshots via gnome-screenshot, monitor geometry via Mutter DisplayConfig,
  app/window/action inventory via AT-SPI, and real keyboard input (Alt+Tab, F6
  focus cycling, Space/Page_Down scrolling, Ctrl+Shift+Tab, tab switching)
  injected over the session bus through org.gnome.Mutter.RemoteDesktop with no
  portal prompt. Covers the D-Bus control map, focus-verification rules,
  privacy and safety guardrails, and measured dead ends (raw Shell.Screenshot
  and Shell.Eval denied, XWayland grabs dead, absolute pointer needs an active
  ScreenCast stream). Use when asked to look at or drive the actual desktop
  GUI, capture the screen, scroll/click/switch tabs or windows, or automate
  chrome:// pages where browser MCP/CDP cannot reach.
---

# Linux GUI automation — field notes

Tested **2026-12-17** on Zorin OS 18.2 (Ubuntu 24.04 base), **GNOME Shell 46.0
Wayland**, `gnome-screenshot` 41.0, from OpenCode's detached service. The
service inherits the desktop env (`WAYLAND_DISPLAY=wayland-0`, `DISPLAY=:0` as
XWayland, `XDG_RUNTIME_DIR=/run/user/1000`, `DBUS_SESSION_BUS_ADDRESS`) and runs
as the same uid as the desktop user. No password, portal prompt, or root was
needed for any verified operation below.

> **Threat model, in one line:** I am not a sandboxed app; I am a same-uid
> process with your session bus. Wayland's filtering is against untrusted
> clients, not against this. Any skill/MCP/plugin loaded here inherits the same
> power.

## Safety first

- Act only on an explicit user request to look at or drive the desktop.
- Screenshots capture **every monitor** and whatever is visible (chats, tokens,
  private pages). Save under `/tmp/opencode/…` and delete when done unless the
  user asks to keep them.
- **Never send keystrokes blind.** They go to the *active* window. Check the
  active app/window via AT-SPI first; if wrong, `Alt+Tab` to it and re-check.
  Wrong-window typing can hit a terminal, chat box, or live form.
- Scrolling is safe; avoid unrequested destructive shortcuts (`Ctrl+W` closes
  a tab, `Ctrl+Shift+W` closes a window, `Alt+F4` closes a window). On
  `chrome://flags`, toggles and "Reset all" change profile state — only scroll
  unless asked. Flag changes are **browser-global** (all profiles) and only take
  effect after *Relaunch*; never press *Reset all* (it also clears unrelated
  flags such as `ignore-gpu-blocklist`).
- Prefer browser automation (browsermcp / CDP / `browser` namespace — see
  `../opencode-browser/SKILL.md`) for page content/DOM work. Use this skill for
  browser chrome, `chrome://` pages, native dialogs, other desktop apps, and
  cases extensions can't reach (e.g. `chrome://flags`).

## 1. Look: screenshots

```bash
mkdir -p /tmp/opencode/gui-probe
gnome-screenshot -f /tmp/opencode/gui-probe/shot.png     # full desktop, no dialog
gnome-screenshot -w -f /tmp/opencode/gui-probe/win.png   # active window only
identify -format '%wx%h\n' /tmp/opencode/gui-probe/shot.png
```

- Works headlessly from OpenCode's service. `-f` returns exit 0 silently.
- **All monitors are stitched into one image** in logical coordinates. On the
  test machine: LG TV `HDMI-1` 1920×1080 at `(0,0)` above built-in `eDP-1`
  1920×1080 at `(0,1080)` → screenshot is 1920×2160. Crop per monitor:
  `convert shot.png -crop 1920x1080+0+0 +repage tv.png`.
- Read the PNG directly (multimodal) or inspect with `identify`/`compare`.
  Crop before diffing: the non-target monitor (OpenCode TUI) changes constantly.
- `-p` (include pointer), `-d N` (delay), `-c` (clipboard) exist in `--help`;
  cursor visibility with `-p` was not confirmed.
- `gnome-screenshot -a` (area select) needs an interactive mouse drag — not
  usable as a headless call.
- Monitor geometry without guessing:

  ```bash
  gdbus call --session --dest org.gnome.Mutter.DisplayConfig \
    --object-path /org/gnome/Mutter/DisplayConfig \
    --method org.gnome.Mutter.DisplayConfig.GetCurrentState
  ```

  The final tuple lists logical monitors: `(x, y, scale, transform, primary,
  [connector, vendor, product, serial], props)`.

### Screenshot paths that do NOT work

| Attempt | Result |
| --- | --- |
| `gdbus` → `org.gnome.Shell.Screenshot.Screenshot` | `AccessDenied: Screenshot is not allowed` (the `gnome-screenshot` binary is allowed; raw callers aren't) |
| `org.gnome.Shell.Eval '1+1'` | `(false, '')` — Eval disabled |
| `org.gnome.Shell.Introspect.GetWindows` | `AccessDenied: GetWindows is not allowed` |
| `import -display :0 -window root` / X11 root grab | fails (`unable to read X window image 'root'`): `:0` is only XWayland |
| `wmctrl -l` | empty; no EWMH window list on Wayland |

`grim` is wlroots-only; `xdotool`, `ydotool`, `wtype`, `wl-copy`/`wl-paste`
were not installed. XWayland is not a back door.

## 1b. Read text without OCR: select-all + clipboard

For anything that renders real text (`chrome://` WebUI pages, settings, docs,
long URLs), copying the page beats OCR — no misreads, no scrolling, one call.

```bash
# cu_call.py sits next to this file (wraps `computer-use-linux-linux-x64 mcp`)
# 1) put keyboard focus on the page body (a click on a non-input element), then:
python3 cu_call.py press_key '{"window_id":N,"key":"Ctrl+A"}'
python3 cu_call.py press_key '{"window_id":N,"key":"Ctrl+C"}'
xclip -o -selection clipboard
```

- Verified 2026-12-17 on `chrome://contextual-tasks/internals` (Chrome 159,
  `--ozone-platform=wayland`): the whole page text came back, including two very
  long Google URLs, with zero OCR noise.
- `xclip` is installed here; `wl-paste` is not. The Wayland-Chrome ↔ X11
  clipboard bridge is transparent, so `xclip` works even though Chrome is a
  Wayland client.
- **Focus trap:** while a text input has focus (`chrome://flags` "Search flags",
  the settings search box), `Ctrl+A` selects *the input's* content and `Ctrl+C`
  copies only that — you get `glic` instead of the flag list. Clicking a heading
  does not blur the input, and one `Tab` was not enough either. There is no
  reliable unfocus chord; for `chrome://flags` fall back to screenshots + OCR, or
  read the flag catalogue out of the binary/source instead of the page.
- Sanity-check what you got: if the clipboard is suspiciously short or equals
  your last typed query, the copy came from the input, not the page.

## 2. Inspect: AT-SPI (the `uiautomator dump` analogue)

The accessibility bus works from the agent shell (`org.a11y.Bus`, Python
`gi.repository.Atspi`). It exposes app names, frame roles/titles/extents,
actions, and editable-text nodes. Known coverage: `Google Chrome` frames and
window-level actions (not tab strip/web DOM), `terminator`, `org.gnome.Nautilus`
(50 actions), `gnome-shell` (editable nodes), etc.

```python
import gi
gi.require_version('Atspi', '2.0')
from gi.repository import Atspi

d = Atspi.get_desktop(0)
for i in range(d.get_child_count()):
    app = d.get_child_at_index(i)
    for j in range(app.get_child_count() if app else 0):
        w = app.get_child_at_index(j)
        if w and w.get_state_set().contains(Atspi.StateType.ACTIVE):
            ext = w.get_extents(Atspi.CoordType.SCREEN)
            print("ACTIVE:", app.get_name(), "|", w.get_name(),
                  f"{ext.width}x{ext.height}+{ext.x}+{ext.y}")
```

- **Use this to verify focus before sending keys** (note the previous active
  window was `terminator`, not Chrome).
- Frame actions exist (`doDefault`, `showContextMenu`); calling `do_action(0)`
  on a Chrome frame returned `True` **but did not raise/focus it**.
  Semantic button actions / editable-text writes on real controls are available
  in the interface (`do_action`, `EditableText`) but were not exercised here —
  verify effect with a screenshot.
- AT-SPI is shallow on Chrome content and Terminator (panels/fillers only). For
  web UIs use the browser drivers in `../opencode-browser/SKILL.md`.

## 3. Act: keyboard injection via mutter RemoteDesktop

`org.gnome.Mutter.RemoteDesktop` is on the session bus. A same-uid process can
open a session with **no prompt** and inject input; this is the engine under
the RemoteDesktop portal.

```bash
python3 rd.py key alt+tab                       # switch to previous window
python3 rd.py key f6 f6 end                     # sequence of chords/taps
python3 rd.py keysym 0xff57                     # raw X11 keysym
```

`rd.py` lives next to this file; it needs only `python3-gi` (Gio + GLib), which
is present on Ubuntu/GNOME. Each invocation creates a session, calls `Start()`,
sends events, calls `Stop()`, then exits. The session dies with the D-Bus
connection — keep one Gio connection open if sending a timed multi-step script.

Raw D-Bus method map (session object interface
`org.gnome.Mutter.RemoteDesktop.Session`):

- `Start()`, `Stop()` — `Stop()` before `Start()` fails with
  `Failed: Session not started (0)`; harmless.
- `NotifyKeyboardKeysym(u keysym, b state)` ← **verified**
- `NotifyKeyboardKeycode(u keycode, b state)`
- `NotifyPointerMotionRelative(d dx, d dy)`, `NotifyPointerButton(i, b)`,
  `NotifyPointerAxisDiscrete(u axis, i steps)`, `NotifyPointerAxis(dx, dy, flags)`
- `NotifyPointerMotionAbsolute(s stream, d x, d y)` — needs an active
  ScreenCast stream (see §4)
- Clipboard and `ConnectToEIS` methods exist (not tested).

Useful X11 keysyms: `Tab 0xff09`, `Return 0xff0d`, `Escape 0xff1b`,
`Space 0x20`, `End 0xff57`, `Home 0xff50`, `Prior/PageUp 0xff55`,
`Next/PageDown 0xff56`, `Left 0xff51`, `Up 0xff52`, `Right 0xff53`,
`Down 0xff54`, `F6 0xffc3`, modifiers `Shift_L 0xffe1`, `Control_L 0xffe3`,
`Alt_L 0xffe9`, `Super_L 0xffeb`. `rd.py` maps names like `ctrl`, `shift`,
`alt`, `tab`, `f6`, `pagedown`, `0xff57`.

### Tested write recipes

| Goal | What worked |
| --- | --- |
| Focus a window | `Alt+Tab` moved focus from Terminator/OpenCode to Chrome G01 (confirmed with AT-SPI ACTIVE). |
| Scroll a page | After `F6` ×2 moved focus from omnibox into web contents, `Space` ×2 + `Page_Down` scrolled `chrome://flags/` down (verified visually + screenshot diff). |
| Switch tab | `Ctrl+Shift+Tab` moved from `chrome://flags` to the previous tab (title `2 killed as result of drone…` on Liveuamap, Chrome G01). |

### Layered focus gotchas

- **Omnibox steals `End`/arrows.** In Chrome right after navigating, the URL bar
  may still have focus: `End` only moves the URL caret and does not scroll.
  `F6` cycles focus toolbar → bookmarks bar → web contents → toolbar; the page
  gets a visible blue focus ring. Then `Space`/`Page_Down` scroll.
- Verify focus after each focus-changing chord with AT-SPI or a screenshot;
  don't assume a key landed on the page.
- Tab order: `Ctrl+Shift+Tab` / `Ctrl+Tab` moves within the active window only.
  `Ctrl+Page_Up` / `Ctrl+Page_Down` are alternatives. To target a specific tab
  or button by pointer instead, see §4.

## 4. Pointer / mouse status (partially verified)

- `NotifyPointerMotionAbsolute("", x, y)` → `Failed: No screen cast active (0)`.
  Absolute coordinates require an active stream from
  `org.gnome.Mutter.ScreenCast` (methods: `RecordMonitor(connector, props,
  stream_path)`, `RecordWindow`, `RecordArea(x,y,w,h,props,stream_path)`,
  `RecordVirtual`; session `Start()`/`Stop()`).
- Creating ScreenCast/RemoteDesktop sessions via D-Bus succeeded; **starting a
  ScreenCast stream was not tested** (it would create a PipeWire capture and may
  show the GNOME screen-sharing indicator). Treat the mouse path as unverified
  until you deliberately test that.
- `NotifyPointerMotionRelative` + `NotifyPointerAxisDiscrete(0, ±5)` calls
  succeeded without error but produced **no observed page scroll** when aimed
  at `(300,600)` after a relative clamp-to-top-left move; the pointer position
  wasn't independently confirmed. Do not rely on wheel/click injection yet:
  keyboard is the proven path. If pointer is needed, try an active ScreenCast
  stream + absolute motion and verify with a screenshot.
- `xdg-desktop-portal` (`org.freedesktop.portal.Desktop`) exposes Screenshot /
  ScreenCast / RemoteDesktop / InputCapture / Clipboard etc. but portals are
  the consent-mediated path and can pop dialogs on the user's live screen.

## 5. Other session-bus control surfaces (read-only verified unless noted)

| Surface | Status / use |
| --- | --- |
| `org.freedesktop.systemd1` (session) | user units: start/stop/launch apps/timers, no auth (`systemctl --user`) |
| `gsettings` / dconf | read/write desktop settings live (`color-scheme`, theme, wallpaper, input, extension settings). `gsettings get …` verified |
| `org.gnome.Mutter.DisplayConfig` | read monitor layout verified; `ApplyMonitorsConfig` (resolution/arrangement) not tested |
| `org.freedesktop.Notifications` | `Notify` / `CloseNotification` (not sent — avoid surprise toasts) |
| `org.freedesktop.FileManager1`, `org.gnome.Nautilus` | open/select files in the file manager |
| `org.freedesktop.ScreenSaver` / `org.gnome.ScreenSaver` / logind | inhibit/lock session (not tested; can lock the user out of the screen) |
| `org.freedesktop.portal.*` | OpenURI, FileChooser, Notification, Wallpaper, Trash, Screenshot, ScreenCast, RemoteDesktop, Clipboard… many require user consent dialogs |
| `busctl --user list` / `busctl --user introspect` | inventory every service before guessing; introspection is the map |

**Third-party MCPs** exist for this niche — `gnome-desktop-mcp` (GNOME Shell
extension + MCP, 30 tools, needs compositor-level extension), `computer-use-linux`
(agent-sh; AT-SPI trees, screenshots, window targeting, input across desktops),
`gnome-ui-mcp`.

`computer-use-linux` 0.7.72 was installed and tested here (2026-12-17): npm global
at `~/.local`, GNOME Shell extension `computer-use-linux@avifenesh.dev`, MCP
server `computer-use-linux` in OpenCode global config with
`COMPUTER_USE_LINUX_PERSIST_REMOTE_DESKTOP=1`. Verified on Chrome G02
(`chrome://flags/`): `click` on the Search flags box, `type_text("glic")` filtered
the page to Glic flags, and `scroll` moved down the list — all via the GNOME
RemoteDesktop portal, confirmed by `gnome-screenshot` + OCR. Pointer-session
clicks fail if the portal grant shared only some monitors (select every monitor
in the dialog and enable Allow Remote Interaction); separate keyboard sessions
need no monitor selection. AT-SPI exposes only Chrome window chrome, so keep
using screenshots to verify web content. For simple needs, `gnome-screenshot` +
`rd.py` + AT-SPI directly avoids trusting third-party code with full desktop
input/screen access; the MCP is justified when pointer clicks are required.

Practical notes from a long session driving three Chrome windows in one browser
process:

- `activate_window` / `press_key` / `type_text` / `click` all take a `window_id`
  and verify focus before sending; `Ctrl+L`, `Ctrl+T`, `Ctrl+A`, `Ctrl+C`,
  `Enter`, `Tab` are enough to navigate, read and copy pages.
- `click`/`scroll` coordinates are **desktop screenshot pixels** (the 1920×2160
  stitched image here), not window-relative. Read a screenshot, pick a pixel,
  click it.
- The portal token in `~/.local/state/computer-use-linux/remote-desktop-*.token`
  can go stale inside a long-lived MCP process: `press_key` then fails with
  `RemoteDesktop NotifyKeyboardKeysym failed: … Invalid session`. Do not retry
  the whole batch. Spawn a fresh stdio process for the next call instead —
  initialize → `tools/call` → terminate, with the same env
  (`COMPUTER_USE_LINUX_PERSIST_REMOTE_DESKTOP=1`); the persisted token is then
  picked up again and no dialog appears. A ~40-line Python wrapper over the
  `computer-use-linux-linux-x64 mcp` binary is enough, and it also keeps big
  screenshots out of the conversation (drop `content[].data` before printing).

## 6. Portability across Linuxes

- Primary path is **GNOME Wayland + mutter** (Ubuntu 24.04+/Zorin 18 class,
  GNOME 45–49). Check: `busctl --user list | grep -iE 'mutter\.(RemoteDesktop|ScreenCast)'`.
- Need: `gnome-screenshot`, `python3-gi` with Atspi (`gir1.2-atspi-2.0`),
  ImageMagick `identify`/`convert` optional; `gdbus`/`busctl`.
- X11 sessions: use `xdotool`/`wmctrl`/`scrot`/`import` (not installed/tested
  here). KDE/other compositors: different APIs — inspect the session bus.
- Android is separate (`adb screencap`, `adb shell input`, uiautomator); not
  this skill.
- To make this skill active on a Linux box, symlink this directory into
  `~/.config/opencode/skills/linux-gui-automation` (skills in `Puzzles_for_AIs/
  skills/` are not loaded unless symlinked).

## 7. Test log (2026-12-17, Zorin 18.2, GNOME 46, Wayland)

1. `gnome-screenshot -f` captured 1920×2160 (Chrome on TV + OpenCode/dock on
   laptop display), exit 0; `-w` captured active 1920×1024 window.
2. AT-SPI listed 20 desktops apps; active window initially `terminator`.
   `Chrome doDefault` did not raise Chrome.
3. RemoteDesktop `CreateSession` + `Start` succeeded with no prompt;
   `Alt+Tab` raised Chrome G01.
4. `End` only moved omnibox caret; `F6`×2 gave page focus ring; `Space`×2 +
   `Page_Down` scrolled `chrome://flags/` from top to the lower Glic flags
   (TV diff 166 063 px, visual confirmation).
5. `Ctrl+Shift+Tab` switched to the adjacent tab; AT-SPI confirmed
   `Google Chrome | 2 killed as result of drone… – Lubny, Poltava | Liveuamap
   - Google Chrome - G01` and the article rendered.
6. Dead ends measured: raw `Shell.Screenshot` denied, `Shell.Eval` disabled
   `(false, '')`, `Introspect.GetWindows` denied, XWayland root grab failed,
   `NotifyPointerMotionAbsolute` needs a ScreenCast stream, relative+wheel gave
   no scroll. Probe files were deleted after the test.
7. Clipboard read (no OCR) of `chrome://contextual-tasks/internals` returned the
   full panel text in one call; the same recipe on `chrome://flags` returned only
   the filter query because focus stayed in the Search flags input.
8. Three Chrome windows of **one** browser process were mapped to profiles via
   `chrome://version` → `Profile Path` (`Profile 2` = G01, `Profile 3` = G02,
   `Profile 5` = G03); `list_windows` reported a single pid for all three.
9. A long-lived MCP process went stale (`Invalid session` on `press_key`);
   spawning a fresh stdio instance per call with the persisted portal token
   worked with no new consent dialog. Pointer clicks and `Ctrl+L`/`type`/`Enter`
   navigation were used throughout to open and read `chrome://` pages.
