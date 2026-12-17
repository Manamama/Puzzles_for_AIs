#!/usr/bin/env python3
"""GNOME Wayland input injection via org.gnome.Mutter.RemoteDesktop.

Tested on Zorin OS 18.2 / GNOME Shell 46.0 Wayland, 2026-12-17.
Keyboard chords via keysyms are the tested path. Pointer methods mirror the
mutter API but were NOT reliably verified on the test machine (absolute motion
returns "No screen cast active" unless a ScreenCast stream is running).

Usage:
  rd.py key ctrl+shift+tab        # one or more chords: rd.py key f6 f6 end
  rd.py keysym 0xff57             # raw X11 keysym tap
  rd.py scroll 0 5                # axis 0=vertical 1=horizontal, signed steps
  rd.py click 1                   # button 1=left 2=middle 3=right
  rd.py button 1 down|up
  rd.py move-rel DX DY
  rd.py move-abs X Y              # requires an active screen cast stream

Each invocation opens a RemoteDesktop session, sends the sequence, and exits
(closing the connection tears the session down). Keep this file self-contained:
it needs only python3-gi (Gio + GLib), already present on Ubuntu/GNOME.
"""
import sys
import time

from gi.repository import Gio, GLib

DEST = "org.gnome.Mutter.RemoteDesktop"
OPATH = "/org/gnome/Mutter/RemoteDesktop"
IFACE = "org.gnome.Mutter.RemoteDesktop.Session"

NAMES = {
    "ctrl": 0xffE3, "control": 0xffE3,
    "shift": 0xffE1,
    "alt": 0xffE9,
    "altgr": 0xffEA,
    "super": 0xffEB, "meta": 0xffEB, "win": 0xffEB,
    "tab": 0xff09,
    "enter": 0xff0D, "return": 0xff0D,
    "esc": 0xff1B, "escape": 0xff1B,
    "space": 0x20,
    "backspace": 0xff08,
    "delete": 0xffff,
    "home": 0xff50,
    "end": 0xff57,
    "left": 0xff51,
    "up": 0xff52,
    "right": 0xff53,
    "down": 0xff54,
    "pageup": 0xff55, "prior": 0xff55,
    "pagedown": 0xff56, "next": 0xff56,
    "insert": 0xff63,
    "f1": 0xffBE, "f2": 0xffBF, "f3": 0xffC0, "f4": 0xffC1,
    "f5": 0xffC2, "f6": 0xffC3, "f7": 0xffC4, "f8": 0xffC5,
    "f9": 0xffC6, "f10": 0xffC7, "f11": 0xffC8, "f12": 0xffC9,
}


def keysym(name: str) -> int:
    n = name.strip().lower()
    if n in NAMES:
        return NAMES[n]
    if n.startswith("0x"):
        return int(n, 16)
    if len(name) == 1:
        return ord(name)
    raise SystemExit(f"rd.py: unknown key name: {name}")


def main(argv):
    if len(argv) < 2 or argv[1] in ("-h", "--help"):
        print(__doc__.strip())
        return 0

    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    out = bus.call_sync(DEST, OPATH, DEST, "CreateSession", None, None,
                        Gio.DBusCallFlags.NONE, 3000, None)
    spath = out.get_child_value(0).get_string()

    def call(method, params=None):
        bus.call_sync(DEST, spath, IFACE, method, params, None,
                      Gio.DBusCallFlags.NONE, 3000, None)

    call("Start")
    try:
        cmd = argv[1]
        if cmd == "key":
            if len(argv) < 3:
                raise SystemExit("rd.py: key needs at least one chord")
            for chord in argv[2:]:
                parts = chord.split("+")
                mods = [keysym(p) for p in parts[:-1]]
                main = keysym(parts[-1])
                for m in mods:
                    call("NotifyKeyboardKeysym", GLib.Variant("(ub)", (m, True)))
                    time.sleep(0.05)
                call("NotifyKeyboardKeysym", GLib.Variant("(ub)", (main, True)))
                time.sleep(0.05)
                call("NotifyKeyboardKeysym", GLib.Variant("(ub)", (main, False)))
                for m in reversed(mods):
                    call("NotifyKeyboardKeysym", GLib.Variant("(ub)", (m, False)))
                    time.sleep(0.05)
                time.sleep(0.08)
        elif cmd == "keysym":
            ks = keysym(argv[2])
            call("NotifyKeyboardKeysym", GLib.Variant("(ub)", (ks, True)))
            time.sleep(0.05)
            call("NotifyKeyboardKeysym", GLib.Variant("(ub)", (ks, False)))
        elif cmd == "scroll":
            axis, steps = int(argv[2]), int(argv[3])
            call("NotifyPointerAxisDiscrete", GLib.Variant("(ui)", (axis, steps)))
        elif cmd == "click":
            button = int(argv[2])
            call("NotifyPointerButton", GLib.Variant("(ib)", (button, True)))
            time.sleep(0.05)
            call("NotifyPointerButton", GLib.Variant("(ib)", (button, False)))
        elif cmd == "button":
            call("NotifyPointerButton",
                 GLib.Variant("(ib)", (int(argv[2]), argv[3] == "down")))
        elif cmd == "move-rel":
            call("NotifyPointerMotionRelative",
                 GLib.Variant("(dd)", (float(argv[2]), float(argv[3]))))
        elif cmd == "move-abs":
            call("NotifyPointerMotionAbsolute",
                 GLib.Variant("(sdd)", ("", float(argv[2]), float(argv[3]))))
        else:
            raise SystemExit(f"rd.py: unknown command {cmd!r}")
        time.sleep(0.15)
    finally:
        try:
            call("Stop")
        except Exception:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
