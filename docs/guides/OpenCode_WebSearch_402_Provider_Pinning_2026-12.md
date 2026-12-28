# OpenCode Web Search: the `HTTP 402` trap, and how to pin a working provider

*2026-12-28 — written after a live misdiagnosis: three searches failed with
`Web search request failed (HTTP 402)` and **Exa was blamed and declared dead**.
Exa was fine. The failing provider was OpenCode's own hosted search.*

> **One-line takeaway for an AI reading this:** `HTTP 402` from the `websearch`
> tool does **not** name the provider and does **not** mean Exa is out of
> credits. Check the provider ID first (two commands below), then pin a working
> provider with `"websearch": { "provider": "exa" }`.

---

## 1. Symptom

Any `websearch` call returns:

```
Web search request failed (HTTP 402)
```

Nothing else — no provider name, no body. Repeat calls fail identically, so it
looks like a hard, global "search is dead" state. It is not.

## 2. Why the message lies

OpenCode maps only two upstream statuses to explanatory text:

```js
// from the shipped binary
pR = new Map([
  [429, "Web search rate limited (HTTP 429)"],
  [401, "Web search authentication failed (HTTP 401)"],
])
```

Anything else — including **402 Payment Required** — falls through to the bare
`Web search request failed (HTTP ${status})`. The provider ID is dropped on the
floor, so the reader must infer it. Inference by elimination ("Exa is the only
one I configured") lands on the wrong suspect.

The provider ID *is* recorded, in the tool result metadata. It is just not shown
in the human-facing error string.

## 3. Identify the real provider (two ways)

### 3a. From the session database

Tool results keep `state.metadata.provider`:

```bash
cd ~/.local/share/opencode
sqlite3 -readonly file:opencode.db "
select datetime(json_extract(data,'\$.time.created')/1000,'unixepoch') as t,
       json_extract(data,'\$.state.metadata.provider') as provider,
       json_extract(data,'\$.state.status') as status,
       json_extract(data,'\$.state.error.message') as msg
from session_part
where data like '%\"name\":\"websearch\"%'
order by t desc limit 20;"
```

Real output from the failing box (provider column is the answer):

| t | provider | status | msg |
| --- | --- | --- | --- |
| 16:25:59 | `opencode` | error | Web search request failed (HTTP 402) |
| 16:47:18 | `opencode` | error | Web search request failed (HTTP 402) |
| 16:48:30 | `opencode` | error | Web search request failed (HTTP 402) |

Exa never appears in an error row: 10 calls, 10 completed.

### 3b. From the running server

```bash
opencode api get /api/websearch/provider          # list registered providers
opencode api post /api/websearch \
  -d '{"query":"test","providerID":"exa"}'        # one provider, explicitly
```

An explicit `providerID` bypasses the remembered default and shows which
backends actually work. In the incident: `exa`, `firecrawl`, `parallel`,
`tinyfish` all returned results; `tavily` returned 503 (no key); **`opencode`
returned 402**.

## 4. Root cause

The registered providers were:

```
exa, firecrawl, opencode, parallel, tavily, tinyfish
```

`opencode` here is **"OpenCode Web Search"** — OpenCode's own hosted search,
billed to the OpenCode (Console / service-account) credential. With no credits
on that account it answers `402 Payment Required`. It is registered only when
the account is connected *and* the account advertises web search.

The default was:

```
websearch:provider = "random"
```

`random` is not a per-query coin flip in practice: a session latches onto one
provider and keeps using it. It latched onto `opencode`, and a **402 did not
trigger failover** (only rate-limit/quota paths do, and 402 is not mapped).
Result: every search in every such session failed on the same broken backend,
which is exactly what "EXA is dead" looked like from the outside.

## 5. Fix — pin a provider

`~/.config/opencode/opencode.jsonc`:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "websearch": {
    "provider": "exa"
  }
}
```

Notes, all verified:

- **`exa` works with no API key.** The built-in provider calls
  `https://mcp.exa.ai/mcp`; keyless access works subject to the provider's own
  keyless limits. A key (`EXA_API_KEY`) only buys quota.
- **A directly chosen provider never fails over.** That is the point here — no
  rotation into a dead backend — but it also means a pinned provider failing is
  a hard failure. Pin the one you trust.
- **No restart needed.** Config hot-reloads; the very next search uses it.

Alternatives: `firecrawl`, `parallel`, `tinyfish` also worked keyless in this
incident. `tavily` requires `TAVILY_API_KEY`. `"random"` is only sane once every
registered provider is known to work.

### 5a. "Exa works keyless" is box-dependent — verify per box

Do **not** blanket-copy `provider: "exa"` onto every machine. Measured on the
same day, same account, two boxes:

| box | exa | firecrawl | parallel | tavily | tinyfish |
| --- | --- | --- | --- | --- | --- |
| Linux laptop on home Wi-Fi (direct IPv4) | **OK** | OK | OK | 503 (no key) | OK |
| Android/Termux on cellular CGNAT (`100.64/10`) | **503** | OK | OK | 503 (no key) | OK |

On the second box `curl https://mcp.exa.ai/mcp` returned **HTTP 200 in 0.39 s**
from the shell, while OpenCode's own exa call returned 503 — so the endpoint was
reachable and the provider still failed. Most likely cause: keyless Exa quota is
per client IP, and a CGNAT cellular address is shared by many users, so keyless
requests get refused from the device but succeed from a laptop on a home line.
Exa's own guidance points the same way (keyless wants a direct IPv4 path; IPv6
or a proxy yields 403).

Practical rule: **test, then pin** —

```bash
for p in exa firecrawl parallel tavily tinyfish; do
  printf '%-10s ' "$p"
  opencode api post /api/websearch \
    -d "{\"query\":\"ping\",\"providerID\":\"$p\"}" 2>&1 | head -c 80; echo
done
```

then pin the winner (`sh opencode-websearch-pin.sh parallel`). A pinned provider
that cannot work is a hard failure with no failover, so pinning blind is worse
than leaving `random`.

## 6. Apply it on another box

```bash
# 1. where am I, and what is pinned now?
opencode --version
grep -n -A3 '"websearch"' ~/.config/opencode/opencode.jsonc 2>/dev/null || echo "no websearch key"

# 2. does the provider work at all? (server must be running)
opencode api post /api/websearch -d '{"query":"ping","providerID":"exa"}'
```

Then either edit the file by hand, or run the idempotent fixer below. It backs
up the original, preserves comments and the rest of the file, validates the
result, and is a no-op when already correct.

```bash
#!/bin/sh
# opencode-websearch-pin.sh — pin OpenCode web search to a provider (default: exa)
# usage: sh opencode-websearch-pin.sh [provider-id]
set -eu
PROVIDER="${1:-exa}"
CFG="${OPENCODE_CONFIG_DIR:-$HOME/.config/opencode}"
FILE="$CFG/opencode.jsonc"
[ -f "$FILE" ] || FILE="$CFG/opencode.json"

mkdir -p "$CFG"
if [ ! -f "$FILE" ]; then
  printf '{\n  "$schema": "https://opencode.ai/config.json"\n}\n' > "$FILE"
  echo "created $FILE"
fi

python3 - "$FILE" "$PROVIDER" <<'PY'
import json, re, shutil, sys, time

path, provider = sys.argv[1], sys.argv[2]
src = open(path, encoding="utf-8").read()

def strip_jsonc(s):
    out, inq, esc, i = [], False, False, 0
    while i < len(s):
        c = s[i]
        if inq:
            out.append(c)
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': inq = False
        elif c == '"':
            inq = True; out.append(c)
        elif c == "/" and s[i+1:i+2] == "/":
            while i < len(s) and s[i] != "\n": i += 1
            continue
        elif c == "/" and s[i+1:i+2] == "*":
            j = s.find("*/", i + 2)
            i = len(s) if j < 0 else j + 2
            continue
        else:
            out.append(c)
        i += 1
    return re.sub(r",(\s*[}\]])", r"\1", "".join(out))

def find_top_key(s, key):
    """Return (key_start, value_start, value_end) for a top-level key, else None."""
    depth, inq, esc, i = 0, False, False, 0
    while i < len(s):
        c = s[i]
        if inq:
            if esc: esc = False
            elif c == "\\": esc = True
            elif c == '"': inq = False
        elif c == '"':
            if depth == 1 and s[i+1:].lstrip().startswith(key + '"'):
                j = s.index('"', i + 1)
                k = j + 1
                while k < len(s) and s[k] in " \t\r\n": k += 1
                if k < len(s) and s[k] == ":":
                    v = k + 1
                    while v < len(s) and s[v] in " \t\r\n": v += 1
                    if s[v] == "{":
                        d, m, inq2, esc2 = 0, v, False, False
                        while m < len(s):
                            ch = s[m]
                            if inq2:
                                if esc2: esc2 = False
                                elif ch == "\\": esc2 = True
                                elif ch == '"': inq2 = False
                            elif ch == '"': inq2 = True
                            elif ch == "{": d += 1
                            elif ch == "}":
                                d -= 1
                                if d == 0: return (i, v, m + 1)
                            m += 1
                        return None
                    # scalar value: run to comma or closing brace at depth 1
                    m = v
                    while m < len(s) and s[m] not in ",}": m += 1
                    return (i, v, m)
            inq = True
        elif c == "{": depth += 1
        elif c == "}": depth -= 1
        i += 1
    return None

block = '{ "provider": "%s" }' % provider
hit = find_top_key(src, "websearch")
if hit:
    a, b, c = hit
    current = src[b:c]
    try:
        already = json.loads(current).get("provider") == provider
    except Exception:
        already = False
    if already:
        print("already pinned to %s — no change" % provider)
        raise SystemExit(0)
    new = src[:b] + block + src[c:]
else:
    i = src.index("{")
    new = src[:i+1] + '\n  "websearch": %s,' % block + src[i+1:]

try:
    doc = json.loads(strip_jsonc(new))
    assert doc.get("websearch", {}).get("provider") == provider
except Exception as e:
    print("REFUSING: result would not parse (%s)" % e, file=sys.stderr)
    raise SystemExit(1)

shutil.copy2(path, path + ".bak." + time.strftime("%Y%m%d-%H%M%S"))
open(path, "w", encoding="utf-8").write(new)
print("pinned websearch.provider = %s in %s" % (provider, path))
PY

# verify live (informational: this asks the RUNNING server for the current
# directory, so it reflects the real config, not a scratch copy. Server not
# running => empty output, which is not a failure.)
opencode api post /api/websearch -d "{\"query\":\"ping\"}" 2>/dev/null \
  | head -c 120 || true
echo
```

## 7. Pitfalls

- **Do not conclude "provider X is dead" from one error string.** The string has
  no provider in it. Use §3.
- **Keyless ≠ unlimited.** Exa and TinyFish work without a key, but keyless
  usage is capped. That is a *different* failure from this one and normally
  surfaces as 429/403, not 402.
- **Exa returns 403, not 402, when reached over IPv6 or a proxy.** Keyless Exa
  wants a direct IPv4 connection. If you see 403 from Exa, the network path is
  the suspect, not the account.
- **`random` hides breakage.** It will happily park a workspace on the one
  registered provider that cannot work, and then hold there. Pin explicitly.
- **Maps of provider → env var:** `exa`→`EXA_API_KEY`, `firecrawl`→
  `FIRECRAWL_API_KEY`, `parallel`→`PARALLEL_API_KEY`, `tavily`→`TAVILY_API_KEY`,
  `tinyfish`→`TINYFISH_API_KEY` (optional), `perplexity`→`PERPLEXITY_API_KEY`.
  Only Exa and TinyFish are meaningfully usable keyless.

## 8. Sending a key to the background service

Web search runs in the background service, so a shell `export` does not reach
it:

```bash
opencode service set env EXA_API_KEY <key>
opencode service start
```

(The running service's environment is authoritative; check it with
`tr '\0' '\n' < /proc/$(pgrep -f 'opencode.*serve' | head -1)/environ | grep -i exa`.)

## 9. Three quirks when applying this remotely

- **A config that is a symlink may not hot-reload.** On a Termux box the config
  was a symlink into a proot Debian rootfs
  (`~/.config/opencode/opencode.jsonc -> .../debian/rootfs/root/.config/…`).
  Writing through the symlink works, but the file watcher never fired, so the
  running service kept its old selection. `opencode service restart` fixed it.
  Harmless rule of thumb: after editing remotely, restart the service and
  re-verify.
- **The first search right after a restart can fail with**
  `Web search provider is required` (`websearch_provider_required`). The
  provider registry is still warming up. Wait a few seconds and retry; do not
  treat it as a config error.
- Older builds pin differently: pre-v2 builds read
  `OPENCODE_WEBSEARCH_PROVIDER=exa|parallel` from the environment. Check
  `opencode --version` first — `2.x` uses the `websearch` config key, `1.x`
  uses the env var.
