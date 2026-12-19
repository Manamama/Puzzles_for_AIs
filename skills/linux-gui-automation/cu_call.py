#!/usr/bin/env python3
"""Call one computer-use-linux MCP tool from a short-lived stdio server process.

Why this exists: the long-lived MCP instance inside a client can lose its
RemoteDesktop portal session ("NotifyKeyboardKeysym failed: ... Invalid session")
after hours of use, and retrying the batch does not help. A fresh process re-reads
the persisted portal token (COMPUTER_USE_LINUX_PERSIST_REMOTE_DESKTOP=1), so the
next call succeeds with no consent dialog. It also keeps screenshots out of the
conversation: base64 image blocks are replaced with "<omitted>".

Usage:
    python3 cu_call.py press_key '{"window_id":123,"key":"Ctrl+L"}'
    python3 cu_call.py type_text '{"window_id":123,"text":"chrome://version"}'
    python3 cu_call.py screenshot '{"window_id":123,"format":"png"}'
    python3 cu_call.py list_windows '{}'

Prints one JSON-RPC envelope on stdout; server diagnostics go to stderr.
Resolves `computer-use-linux` from PATH; set COMPUTER_USE_LINUX_BIN to override.
"""
import json
import os
import shutil
import subprocess
import sys
import threading


def find_binary():
    override = os.environ.get("COMPUTER_USE_LINUX_BIN")
    if override:
        return override
    found = shutil.which("computer-use-linux")
    if found:
        return found
    fallback = os.path.expanduser(
        "~/.local/lib/node_modules/@avifen/computer-use-linux/npm/bin/"
        "computer-use-linux-linux-x64"
    )
    if os.path.exists(fallback):
        return fallback
    raise SystemExit(
        "cu_call.py: computer-use-linux not found on PATH; "
        "set COMPUTER_USE_LINUX_BIN or install it."
    )


def main():
    tool = sys.argv[1]
    args = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
    timeout = float(sys.argv[3]) if len(sys.argv) > 3 else 45.0

    binary = find_binary()
    env = os.environ.copy()
    env.setdefault("COMPUTER_USE_LINUX_PERSIST_REMOTE_DESKTOP", "1")
    bindir = os.path.dirname(binary)
    for var, name in (
        ("COMPUTER_USE_LINUX_INDICATOR_BIN", "computer-use-linux-indicator"),
        ("COMPUTER_USE_LINUX_COSMIC_HELPER", "computer-use-linux-cosmic"),
    ):
        candidate = os.path.join(bindir, name)
        if var not in env and os.path.exists(candidate):
            env[var] = candidate

    proc = subprocess.Popen(
        [binary, "mcp"], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, bufsize=1, env=env,
    )
    stderr_lines = []

    def drain():
        try:
            for line in proc.stderr:
                stderr_lines.append(line)
        except Exception:
            pass

    threading.Thread(target=drain, daemon=True).start()

    def send(obj):
        proc.stdin.write(json.dumps(obj) + "\n")
        proc.stdin.flush()

    holder, done = {}, threading.Event()

    def reader():
        try:
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    msg = json.loads(line)
                except Exception:
                    continue
                if msg.get("id") == 2:
                    holder["msg"] = msg
                    done.set()
                    return
        except Exception as exc:                     # pragma: no cover
            holder["reader_error"] = repr(exc)
            done.set()

    threading.Thread(target=reader, daemon=True).start()
    try:
        send({"jsonrpc": "2.0", "id": 1, "method": "initialize",
              "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                         "clientInfo": {"name": "cu-call", "version": "1.0"}}})
        send({"jsonrpc": "2.0", "method": "notifications/initialized"})
        send({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
              "params": {"name": tool, "arguments": args}})
        done.wait(timeout)
    finally:
        try:
            proc.terminate()
            proc.wait(timeout=3)
        except Exception:
            proc.kill()

    if "msg" not in holder:
        print(json.dumps({"error": "timeout/no response", "details": holder}))
    else:
        msg = holder["msg"]
        result = msg.get("result")
        if isinstance(result, dict):
            for block in result.get("content") or []:
                if isinstance(block, dict) and block.get("type") == "image":
                    block["data"] = "<omitted>"   # keep transcripts small
        print(json.dumps(msg, ensure_ascii=False))
    if stderr_lines:
        sys.stderr.write("".join(stderr_lines))


if __name__ == "__main__":
    main()
