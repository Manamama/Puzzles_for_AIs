---
name: linux-gui-automation
description: >-
  Observe and control the live Linux desktop (GNOME Wayland first) from an agent
  shell or OpenCode: computer-use-linux MCP/CLI screenshots, window targeting,
  clicks and typing, AT-SPI inspection, clipboard text extraction, and focus
  safety rules. Use to look at or drive the actual desktop GUI, click/type in
  native apps or browser chrome, switch tabs/windows, or automate pages where
  browser DOM automation cannot reach.
---

# Linux GUI automation

The agent is a same-uid process with the user's session bus and display. This is
not a sandbox: any skill/MCP/plugin loaded here has the user's desktop power.

## Safety

- Act only on an explicit user request to look at or drive the desktop.
- Never send keystrokes blind. They go to the active window; verify focus with
  `list_windows` / `focused_window` or one screenshot first. Wrong-window typing
  can hit a terminal, chat, or live form.
- Screenshots capture every monitor and whatever is visible. Save probe images
  under `/tmp/opencode/…` and delete them when done unless asked to keep them.
- Avoid unrequested destructive shortcuts (`Ctrl+W`, `Ctrl+Shift+W`, `Alt+F4`).
  On `chrome://flags`, only scroll unless asked; flag changes are browser-global
  and need Relaunch, and "Reset all" clears unrelated flags too.
- Prefer browser DOM/CDP automation for page content. Use this skill for native
  apps, browser chrome, `chrome://` pages, and pointer-only interactions.

## Golden path (easiest route)

1. **State first:** call `list_windows` (or `computer-use-linux windows`). Note
   the target `window_id`, its **bounds**, and focus state.
2. **One screenshot:** call `screenshot` or `get_app_state`; read the returned
   image directly and pick the pixel you need.
3. **Act once:** call `click` / `press_key` / `type_text` with the target
   `window_id` and desktop capture coordinates.
4. **Verify cheaply:** use `list_windows` title/URL or one `screenshot_after`.
   Do not enter a screenshot loop.

Rules that prevent most mistakes:

- **Coordinates are desktop screenshot pixels, not window-relative.** Re-check
  `list_windows` bounds after `activate_window`, tiling, or split-screen changes.
- **One screenshot per decision.** The screenshot is already directly readable;
  do not build an ImageMagick crop/OCR/VLM pipeline for visible text. Use the
  clipboard for bulk text instead.
- **If a click reports `ok:true` but nothing changes:** re-check bounds/focus,
  then click once more with corrected coordinates. Do not repeat captures or
  write automation around a single click.
- Prefer `delivery:"background"` on GNOME when you want the user's mouse pointer
  left alone; the tool reports whether it moved keyboard focus.

## Screenshots and reading text

```bash
# Optional/native path when gnome-screenshot is installed
gnome-screenshot -f /tmp/opencode/gui-probe/shot.png

# computer-use-linux CLI metadata; MCP tools return the image directly
computer-use-linux screenshot
```

- The `computer-use-linux` MCP `screenshot` / `get_app_state` tools work via
  `xdg-desktop-portal` and are the default when available.
- All monitors are stitched into one logical-coordinate image on multi-monitor
  setups. Crop per monitor only for inspection; `convert shot.png -crop WxH+X+Y`.
- **Read page text without OCR:** click a non-input page area, then
  `press_key` `Ctrl+A`, `press_key` `Ctrl+C`, and read
  `xclip -o -selection clipboard` (or `wl-paste`). Verify the clipboard is not
  just a search box's content; a focused input traps `Ctrl+A`. This works from
  Chrome Wayland to X11 clipboard via the transparent bridge.

## computer-use-linux (primary GUI driver)

MCP tools configured in OpenCode (plain PATH command, no hardcoded node/nvm
path):

```bash
opencode mcp add --global computer-use-linux -- computer-use-linux mcp
```

Useful tools: `doctor`, `list_windows`, `focused_window`, `activate_window`,
`screenshot`, `get_app_state`, `list_apps`, `click`, `drag`, `scroll`,
`press_key`, `type_text`, `set_value`, `perform_action`, `run_batch`.

CLI equivalents: `computer-use-linux {doctor,setup,setup-window-targeting,apps,
state,windows,screenshot}`.

### Input routes on GNOME Wayland

- **Clicks:** default focused click uses the `/dev/uinput` absolute pointer;
  `delivery:"background"` uses the `gnome-pen` virtual pen. Both need no portal
  consent when `/dev/uinput` is writable (user in `input` group).
- **Window control:** GNOME Shell extension
  `computer-use-linux@avifenesh.dev` over D-Bus (same-uid, no prompt).
- **Screenshots:** `xdg-desktop-portal` Screenshot or `gnome-screenshot`.
- **RemoteDesktop portal is NOT required.** It is a fallback route: it asks for
  authorization and can race the user's own mouse/typing. Prefer uinput/pen
  routes; do not treat a missing portal prompt as an error or assume the route
  from configuration. Read `message` / `route` in each tool result.
  `COMPUTER_USE_LINUX_PERSIST_REMOTE_DESKTOP=1` only affects the portal fallback.
- For window-targeted background clicks, the point must be inside the reported
  window bounds; otherwise the result is `ok:false` ("outside window_id ...
  spans ..."). Off-screen/gap points may be clamped or refused.

### Focus, keyboard, and Chrome

- `activate_window` gets focus; verify with `focused_window` or `list_windows`.
- `press_key` takes chords (`Ctrl+L`, `Ctrl+T`, `Ctrl+A`, `Ctrl+C`, `Enter`,
  `Tab`, `Ctrl+Page_Up/Down`); `type_text` enters literal text.
- In Chrome, `F6` cycles toolbar → bookmarks → web contents. Omnibox can keep
  focus and swallow `End`/arrows until page focus is established.
- AT-SPI exposes Chrome window chrome only, not web DOM. Use screenshots +
  clipboard for page content or a real browser automation driver when available.

### Stale MCP process fallback

A long-lived MCP session can go stale (`Invalid session`). Do not replay a
whole batch blindly. Use a fresh stdio process via the bundled helper:

```bash
python3 cu_call.py list_windows '{}'
python3 cu_call.py press_key '{"window_id":123,"key":"Ctrl+L"}'
```

`cu_call.py` resolves `computer-use-linux` from `PATH` (or
`COMPUTER_USE_LINUX_BIN`) and replies with one JSON-RPC envelope; image payloads
are elided to keep transcripts small. If the MCP client has the server live,
call its tools directly instead.

## Inspecting apps and session surfaces

- `computer-use-linux apps` / `state [APP]` or MCP `get_app_state` gives the
  AT-SPI tree, actions, editable nodes and extents. `focused_window` verifies
  active-window focus before typing.
- Other verified session-bus surfaces:
  - `systemctl --user` for user units/timers.
  - `gsettings get/set` for live desktop settings.
  - `org.gnome.Mutter.DisplayConfig` (`gdbus`) for monitor geometry.
  - `org.freedesktop.portal.*` is consent-mediated; avoid surprise dialogs.
- Security note: raw Shell Screenshot/Eval/GetWindows D-Bus calls are denied on
  modern GNOME; XWayland root grabs and `wmctrl` do not see Wayland windows.
  Use the extension/portal paths above.

## Files and portability

- `cu_call.py` — fresh-stdio MCP fallback (resolves `computer-use-linux` from
  PATH; no absolute environment assumptions).
- `rd.py` — legacy direct Mutter RemoteDesktop keyboard injector; use only if
  `computer-use-linux` is unavailable and avoiding RemoteDesktop is impossible.

Portability notes: primary path is GNOME Wayland + `computer-use-linux` +
`python3-gi` AT-SPI + clipboard (`xclip`/`wl-paste`). On X11 use
`xdotool`/`wmctrl`/`scrot`; on other Wayland compositors inspect the session-bus
capabilities. `gnome-screenshot` and `xclip`/`wl-paste` may or may not be
installed; check with `command -v` before relying on them.
