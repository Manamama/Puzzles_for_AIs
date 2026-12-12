---
name: google-colab-cli-tradecraft
description: Field-tested tricks, pitfalls, and error-handling logic for operating Google's official `colab` CLI (google-colab-cli) from a script or shell — beyond the built-in `colab skill` basics. Use this whenever creating, reusing, or troubleshooting a `colab` session (colab new/sessions/status/stop/exec/drivemount), writing a bash wrapper around the CLI, or diagnosing a colab-cli error (503 Service Unavailable, 412/TooManyAssignmentsError, HTTP 429 on the SSH door, a `[?]` ghost session, a drivemount 404, or a `zmq.backend.cython` ImportError on `colab` itself). Also load it when *every* session shows `[?]`, or when `colab ssh -s NAME` / `colab exec -s NAME` behaves oddly because `sessions.json` was truncated by two concurrent invocations — in that state `colab ssh` silently rents a new VM instead of reattaching. Load this before adding any retry loop, poll, or wait logic around a `colab` command — several of its failure modes look retryable but are not, and this skill exists specifically to prevent looping around a wall that a loop cannot fix. Also load it when a session needs Google Drive (the `colab drivemount` consent flow, which is human-in-the-loop), or when the CLI is driven from a non-interactive agent shell where an interactive door (`colab ssh`, `colab repl`) would block forever. Also load it when porting anything off `colab console`, which google-colab-cli 0.8.0 removed. Also load it before planning a GPU / ML experiment on Colab (model install, `pip wheel` vs git+URL, OOM-by-arithmetic pre-flight, dtype vs GPU kernel support, driver-vs-CLI choice, smoke test, no-polling fire-and-forget with `/usr/bin/time -v`). Also load it when one machine must hold several Google accounts and you need to switch which one `colab` (and `colab_me`) acts as, or when a per-account profile suddenly cannot open `colab ssh`.
---

# Google Colab CLI Tradecraft

Use `colab skill | glow`  or `colab readme`  to learn the official basics first — this skill assumes that base knowledge and covers what it doesn't.

version 3.2.0
# 3.2.0  2026-12-12  Keyring reality: since 0.7.6 the OAuth token is one OS-keyring entry
#                    (service `google-colab-cli`, user `oauth_token`), per-USER not per-HOME,
#                    so the HOME-per-profile selector cannot switch accounts; label vs
#                    attributes; supported switching = `colab logout` or `--auth=adc` with
#                    `GOOGLE_APPLICATION_CREDENTIALS`; `colab_me` 2.6.0 parks accounts under
#                    `google-colab-cli-<email>` and swaps (park-before-delete).
#                    Also: `colab ssh --force` (0.8.1) is upstream's own version of the
#                    `!pkill -f "^sshd: root"` ritual — same kernel channel, same effect.
# 3.1.0  2026-11-27  SUPERSEDED by 3.2.0: multi-account `HOME=~/.config/colab-cli/G0N`.
#                    That only ever moved sessions.json; it never changed the token. Kept
#                    for the two observations that still hold: `--config` relocates only
#                    sessions.json, and `colab ssh` needs a key in the *effective* `~/.ssh`.
# 3.0.0  2026-11-23  google-colab-cli 0.8.0: `colab console` removed (history + migration table),
#                    one-SSH-session-per-runtime / 429 / ControlMaster section, `colab_me` wrapper
#                    updated (no port-forward, `colab ssh` + reattach loop), exec `--timeout` default,
#                    `--identity` pubkey derivation, cosmetic BrokenPipeError at logout.
# 2.9.0  (previous)

## Authentication

Try:

```bash
colab whoami
```

If you get a `DefaultCredentialsError`, set up authentication. Two main options:

1. **Browser flow** (easiest for interactive use):

```bash
colab --auth=oauth2 whoami
```

2. **Application Default Credentials (ADC)** — better for scripts/automation:

Follow the official guide: https://cloud.google.com/docs/authentication/external/set-up-adc

Or quick try:

```bash
gcloud auth application-default login
colab --auth=adc whoami
```

## Several Google Accounts: One Live Token, Keyed by Email (verified 2026-12-12)

Since **PR #182** (merged 2026-10-29, first shipped in **0.7.6**) the OAuth2 token lives in
the OS keyring under **hard-coded names**:

| what | value | follows `$HOME`? |
|---|---|---|
| vault | OS keyring (GNOME Keyring / macOS Keychain / Windows Credential Locker) | **no** — per user |
| service | `google-colab-cli` (`auth.py:60`, module constant, no flag/env) | no |
| username | `oauth_token` | no |
| fallback vault (no SecretService) | `~/.local/share/python_keyring/keyring_pass.cfg`, plaintext | yes |
| legacy token file | `~/.config/colab-cli/token.json` — read only when the keyring holds *nothing*, then migrated in and `rm`'d | yes |
| sessions / history / settings | `~/.config/colab-cli/{sessions.json,history/,colab.log,settings.json}` | yes |

Consequences, all measured on a GNOME/SecretService desktop:

- **`HOME=~/.config/colab-cli/G0N colab …` no longer selects an account.** Generation 3.1.0
  of this skill claimed it did; that held only for the plaintext file backend. On a desktop
  every profile reads the same entry, so `G01`, `G02`, `G03` all report one email.
- **`--config FILE` moves `sessions.json` only** (0.8.1 also forwards it into the `colab ssh`
  ProxyCommand child). Three `--config` files still show one identity — run that three-way
  `colab --config … whoami` before believing any profile story.
- **The label is not the key.** A SecretService item is `attributes` (the index: `service`,
  `username`, `application=Python keyring library`) + `label` (display only) + `secret`.
  Lookups are `search_items({service, username})`, so renaming the label changes nothing,
  and two items sharing the attributes cannot coexist meaningfully — `create_item(...,
  replace=True)` on write, first match on read. Any per-account scheme has to vary the
  service string, the username, or the backend.
- **`HOME=…` also relocates Python's user site-packages**: a `pip --user` install of
  google-colab-cli vanishes from the profile (`ModuleNotFoundError: No module named
  'colab_cli'`). If you isolate state via HOME anyway, pin `PYTHONUSERBASE`, and give the
  profile an `.ssh` or `colab ssh` exits 2 (`no SSH public key found in ~/.ssh/`).

### The two supported ways to have a second account

1. **`colab logout`, then sign in again.** Upstream's answer (README: *"sign out or switch
   accounts"*, PR #266). One live token by design; the previous token is deleted, so switching
   back costs another browser round-trip.
2. **`--auth=adc` with one ADC file per account.** Google's own mechanism, and the only one
   that is per-process rather than per-user:

   ```bash
   # once per account: its own gcloud config dir => its own ADC file
   CLOUDSDK_CONFIG=~/.config/colab-cli/gcloud-work \
     gcloud auth application-default login \
       --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory

   # then anywhere, nothing shared to protect:
   GOOGLE_APPLICATION_CREDENTIALS=~/.config/colab-cli/gcloud-work/application_default_credentials.json \
     colab --auth=adc whoami
   ```

   `GOOGLE_APPLICATION_CREDENTIALS` is the **first** entry in ADC's search order, so it
   overrides `~/.config/gcloud/application_default_credentials.json` without touching it.
   ADC is per-user, *not* per `gcloud config configuration`, which is why the login step
   needs its own `CLOUDSDK_CONFIG` instead of `gcloud config configurations activate`.

### What `colab_me` does instead (keyring swap, wrapper 2.6.0+)

`Ubuntu_Scripts_1/utils/colab_exec_wrapper.sh` implements option 1 without the re-login: it
keeps exactly one **live** token (what `colab` demands) and parks the rest under
`google-colab-cli-<email>`, which the CLI never queries.

```bash
colab_me                        # keep whatever is live
colab_me other@gmail.com        # park the live token, promote that account
colab_me other@gmail.com gpu    # same, GPU session
```

The invariant and the order that protects it:

- exactly **one** item may carry `service=google-colab-cli` + `username=oauth_token`; parked
  ones differ in `service` (`google-colab-cli-someone@gmail.com`) and are invisible;
- **park before delete** — the parked copy is the only remaining copy of the outgoing
  account's refresh token (access tokens expire hourly and are re-minted from it);
- refuse to switch when the live token's owner is unknown (`colab whoami` unreachable) or the
  keyring is unreadable: "no email" and "no keyring" must never be read as "no token", which
  is how a careless swap silently discards an account;
- parked names are **emails**, never `G01`-style nicknames — the address is the only identity
  the CLI can report, so a nickname would never match a parked entry (the wrapper rejects one
  with exit 64 rather than silently re-prompting for a login every run).

Deliberately accepted trade-offs: `sessions.json` stays shared, so a runtime created under one
account shows up under another as `[?]` and blocks `colab new` with 412 (see the 412 section);
and `colab logout` now deletes only the live entry — parked accounts survive it. The legacy
`token.json` path is still useful once per account: with the live slot empty, drop a saved
token there and the next run migrates it into the live entry, which the wrapper then parks
under that email on the following switch.

**Stop the session before switching accounts.** A runtime belongs to the account that created
it, but `sessions.json` maps the *name* to an endpoint+token and is shared. Switch accounts
with a live runtime and the next command resolves `session_1_gpu` to the previous account's
VM: the backend answers 401/404, the CLI prints `Session '…' appears to be lost. Cleaning
up.` and deletes the local record — while the VM keeps running and keeps holding *that*
account's concurrent-session quota. That is the `[?]` ghost, now one account removed from
where you can see it. Either `colab stop -s NAME` first, or create per-account names
(`colab_me a@gmail.com` + `--config` per account) so the names never collide.

## Core Commands

- `colab new [-s name] [--gpu T4|L4|A100|...]`: Create session
- `colab sessions`: List sessions + short aliases
- `colab exec`: Run code (best with piped stdin)
- `colab run script.py`: One-shot fresh VM
- `colab stop -s alias`: Release session
- `colab ssh -s name`: Interactive shell over SSH — the replacement for `colab console`; `-- CMD …` runs one command and returns its exit status; `--proxy-mode` makes it an OpenSSH ProxyCommand
- `colab repl -s name`: Interactive Python REPL on the VM (kernel door — does not use the SSH slot)
- `colab log -s name [-t TYPE] [-o file]`: Structured history, incl. `drive_auth_needed`
- **`colab console` no longer exists** (removed in 0.8.0 → `No such command 'console'`); see "History: `colab console`" below

## Best Way to Run Multi-Line Commands

```bash
cat <<'EOF' | colab exec
!date
!uname -a
!pip install -q whisperx

import datetime
print("[remote]", datetime.datetime.now().isoformat())
import whisperx
print("whisperx imported successfully")
print("Version:", whisperx.__version__)
EOF
```

- Use `<<'EOF'` (single quotes) to avoid quoting problems.
- Put shell commands with `!`
- Put Python code directly.
- **`!` lines do not share shell variables.** Each `!` command runs in its own
  subshell, so `P=/some/path` on one line is *empty* on the next (and exported
  `PATH`/`HOME` vanish too). `rm -rf "$P"/lib/node_modules/x` then silently
  targets `/lib/node_modules/x` and reports success. Set the variable on **every**
  `!` line that uses it, or do the whole job in one `!bash -c '…'`.

## For an Agent: `colab exec` or `colab ssh -- CMD`, Never an Interactive Door

- **Interactive doors block forever in a non-interactive shell.** `colab ssh -s NAME` with
  no command, `colab repl -s NAME`, and the removed `colab console` all wait on a human on
  a tty. They do not "fail" — they hang. Use the two non-interactive doors below.
- **`colab exec`** with piped stdin is the kernel-door entry point (see "Best Way to Run
  Multi-Line Commands" above). `colab new` is already synchronous, so
  `colab new … && printf '…' | colab exec -s NAME` is the whole recipe — no readiness poll.
  It runs Python, accepts `!shell` lines, and does **not** consume the runtime's SSH slot.
- **`colab ssh -s NAME -- CMD`** is the shell-door entry point: one command, then it
  returns, no tty needed. Output is byte-exact when piped and the exit status is the
  command's own (`echo '!false' | colab exec` exits 0; `colab ssh -- false` exits 1). It
  *does* take the SSH slot, which is single per runtime on the free tier — see the 429
  section.

Minimal GPU recipe, start to finish:

```bash
colab sessions                         # quota check: stop stale sessions first (see the 412 section)
colab new --gpu T4 -s session_1_gpu    # synchronous; prints "[colab] Session READY." or exits non-zero
printf '!nvidia-smi\n' | colab exec -s session_1_gpu
```

### The `colab_me` wrapper alias — and its trap for agents

A convenience alias may exist in `Ubuntu_Scripts_1/utils/aliases3.sh`:

```bash
alias colab_me="bash ~/Downloads/GitHub/Ubuntu_Scripts_1/utils/colab_exec_wrapper.sh"
```

Select the account with an address argument (wrapper 2.6.0+): `colab_me someone@gmail.com
[gpu]` parks the live keyring token and promotes that account; a bare `colab_me` keeps
whatever is live (see "Several Google Accounts" above). The old
`HOME=~/.config/colab-cli/G03 colab_me gpu` prefix does **not** change the account on a
desktop with an OS keyring.

`colab_me gpu` reuses a session named **`session_1_gpu`** if it is listed (a `colab sessions`
grep decides this; `colab new` on a live session exits 1 with "Allocation refused
(precondition failed)"), creates it with `colab new -s session_1_gpu --gpu T4` otherwise,
mounts Drive, sources `setup/colab_paths_add.sh` through `colab exec`, and finally opens
**`colab ssh -s session_1_gpu`**.

Since wrapper 2.4.6 (2026-11-23) it **no longer opens the `ssh -N -L 8014:…` tunnel** it
used to start and forget. That forward only ever served CrispASR (`ai_ml/crispasr_colab.sh`
opens its own ControlMaster tunnel), and it spent the runtime's single SSH session before
the shell could use it — i.e. it was the 429 described below, not a helper. Console's
departure is what made the leftover visible: console rode the kernel door, so two doors
could coexist; ssh cannot.

Traps:

- The last step is **interactive**: `COLAB_NO_SHELL=1 colab_me gpu` stops after the
  session/Drive/setup steps, and the wrapper refuses to open a shell when stdin is not a
  tty — so an agent no longer hangs on it.
- After a dropped transport (`colab ssh` exits 255) it **re-attaches in a loop**;
  `exit`/Ctrl-D (0) leaves it; anything else stops with a hint.
- It hits the interactive Drive-consent prompt **once**, not twice (as of wrapper v2.4.3):
  the first `colab drivemount` triggers consent, the second is the deliberate warm-up
  repeat (see the drivemount section below). Notes claiming "blocks twice" predate that.
- It calls `colab drivemount … 2>/dev/null` twice, so the consent URL survives only
  because the CLI prints it to **stdout**, never stderr. Don't "tidy" that redirection.
- Feeding `stdin` from `/dev/null` does **not** skip the consent requirement; it only
  answers "Press Enter" with EOF, so the mount fails immediately. The wrapper then
  `exit`s on the second failed `drivemount` — which is why an agent can run the wrapper
  headlessly to surface the URL, yet still cannot complete a mount alone.
- Shell aliases are **not** loaded in non-interactive shells, so `colab_me` may not even
  exist in an agent's shell. Invoke the script path directly if needed; never assume the
  alias is present.

## The Two Doors: `exec` (kernel) and `ssh` (shell)

Both are non-interactive, both land on the same VM with the same `/content`.

```bash
# kernel door — python, with `!shell` lines allowed
printf 'import sys\nprint(sys.version)\n!ls /content\n' | colab exec -s NAME

# shell door — one command, then the bridge closes
ssh -o ProxyCommand="colab ssh --proxy-mode -s NAME" root@localhost \
  'hostname; uname -sr; ls -a /content'
```

- `colab ssh --proxy-mode` is an OpenSSH `ProxyCommand` bridge (WebSocket-stdio), not a
  replacement for `ssh`: you still run the real `ssh` client and hand it a command.
- `--identity` is optional — it defaults to the first of `~/.ssh/id_ed25519.pub`, then
  `~/.ssh/id_ecdsa.pub`, and only selects which public key is sent in the
  `X-Colab-Ssh-Pubkey` header. It is resolved by **deriving** the public key with
  `ssh-keygen -y -f <key>`, so the **private** key must exist at that path or the command
  dies with `[colab] --identity …: file not found.` (older builds tolerated a `.pub`-only
  reference). RSA keys are refused server-side; ed25519/ecdsa only. Create one with
  `ssh-keygen -t ed25519 -N '' -f ~/.ssh/id_ed25519`.
- A file written over ssh is immediately visible to the kernel through `colab exec`, and
  vice versa (verified both directions with a probe file). One filesystem, two doors.
- `df -h /content/drive` reports the **Drive quota** (e.g. 15 GB with most of it used),
  not the VM's local disk. Don't read it as free space on the runtime.
- The third door, `echo 'cmd' | colab console -s NAME`, **no longer exists** (0.8.0). Its
  jobs split up: `colab ssh -s NAME -- CMD` for a scripted shell command (byte-exact when
  piped, real exit status), `colab repl -s NAME` for a scripted Python session, and
  `printf '!cmd\n' | colab exec -s NAME` when ssh cannot work.

## History: `colab console` Is Gone (0.8.0) — What It Was, and Why

`colab console` was **removed in google-colab-cli 0.8.0**: PR #205, merged 2026-11-10,
"refactor: remove `colab console` in favour of `colab ssh`"; 16 files, **+65 / −633**,
deleting `src/colab_cli/console.py` (197 lines), `tests/test_console.py` (261) and
`integration/repro_piped_console/test.sh` (96). Older notes — including earlier revisions
of this skill — call it "raw bash shell"; on 0.8.0 it answers `No such command 'console'`.

**What it actually was.** Not a terminal, a simulation of one: a WebSocket to the
`/colab/tty` backend, which runs **bash wrapped in tmux**, sending raw frames the client
wrote straight to stdout (`sys.stdout.buffer.write(data["data"])`, ANSI included). The
rest was hand-rolled:

- terminal size pushed by the client on resize (`send_terminal_size`);
- **no exit status** — the socket simply closed;
- piped-stdin EOF sent `exit\n` and then **slept 0.5 s** hoping tmux's teardown had flushed
  (`PIPED_EOF_GRACE_SECONDS`; the comment admits "lowering it risks truncating tail output");
- tmux swallowed Ctrl-D as a literal character, so bash could not be EOF'd normally.

**Why the maintainers dropped it.**

1. **It hung.** Issue #89, "console hangs": hangs and sudden closes, reported with programs
   like GeminiCLI. Collaborator `sethtroisi`: *"Use `colab ssh` instead it's slightly better
   and more reliant to network packet loss."*
2. **It blocked a prerequisite.** `colab ssh -s NAME -- CMD` (#195) had to land first: it
   replaces the shipped `colab-operator` skill's piping into console **and keeps the exit
   status**, which the kernel door cannot — `echo '!false' | colab exec` still exits 0.
3. **Portability debt.** Console is where the `termios`/pty imports lived; the whole Windows
   crash family (#78, #100, #135, the "lazy console imports" PRs) orbited it. Deleting it
   removed a disproportionate share of the cross-platform surface.
4. **Duplication.** `colab ssh` (0.7.0) already gave a real pty, real signals, real exit
   status, and network resilience. Two shell doors, one of them fake.
5. **It was breaking**, so it shipped in a major version (0.8.0) — the occasion to pay the
   debt in one go, docs and the shipped skill included.

**Migration table.**

| you used | use now |
| --- | --- |
| `colab console -s NAME` (interactive bash) | `colab ssh -s NAME` |
| `colab console` + Ctrl+B (you were already inside tmux) | `colab ssh -s NAME -- tmux new -A -s main` |
| `echo 'cmd' \| colab console -s NAME` | `colab ssh -s NAME -- CMD` (byte-exact when piped, real exit status) |
| scripting where ssh cannot work (no key/client, ssh slot busy) | `printf '!cmd\n' \| colab exec -s NAME --timeout N` (kernel door; exit status lost) |

**The tmux part is the real loss and the real fix.** Console's convenience was mostly that
it *was already inside tmux*; `colab ssh` drops you into a plain login shell, so Ctrl+B is
inert until you start tmux yourself. tmux **is** installed on the current runtime (Ubuntu
24.04, tmux 3.4, verified 2026-11-23), and a tmux session on the VM outlives the
connection — `colab ssh -s NAME -- tmux new -A -s main` is new-or-attach in one command,
which is the durable form of "resume after a drop".

## One SSH Session Per Runtime — the 429 Wall, and ControlMaster

Colab limits **concurrent SSH sessions per runtime**, server-side, by plan (1 on the free
tier; the CLI's own reporting caps at 5). Every SSH-door use counts, **including
`colab ssh --proxy-mode`**, which is a ProxyCommand *bridge* and not a mere helper. So these
collide:

- a background `ssh -N -L PORT:127.0.0.1:PORT -o ProxyCommand="colab ssh --proxy-mode …"` tunnel,
- `colab ssh -s NAME` for the shell,
- a `crispasr_colab.sh`-style `ensure_master` tunnel.

Whichever arrives second gets:

```
[colab] Already-active SSH session (HTTP 429): another `colab ssh` is connected to this runtime.
```

(or, when the body carries a limit, "SSH session limit reached (HTTP 429): N of N …").

**The slot is released by killing the local process**, not by waiting. A bridge whose
terminal died but whose process lives holds the runtime for as long as it lives — that is
how a "stale" 429 outlasts the run that caused it. Find it with:

```bash
ps -eo pid,args | grep -F 'colab ssh --proxy-mode -s NAME' | grep -v grep
```

**Two halves, two fixes.** The 429 has a local half and a remote one, and they need
different tools:

| where the stale session lives | fix |
|---|---|
| a local process still holds the slot (frozen terminal, orphaned bridge) | kill it: the `ps … grep -F 'colab ssh --proxy-mode -s NAME'` probe above |
| the *client* died and nothing local holds it (Termux killed, phone rebooted, laptop slept) | `colab ssh --force -s NAME` |

`--force` arrived in **0.8.1** — the same release as the SSH 403 fix, so a wrapper that
already demands >= 0.8.1 can rely on it. It is *not* a retry loop and not a reconnect: it
runs `pkill -P $(pgrep -o -x sshd)` on the VM over the **kernel** channel
(`ColabRuntime.execute_code`, the transport `colab exec` uses, so it needs no SSH slot)
before the connection attempt. Children of the oldest `sshd` = every per-connection session;
the listener itself survives, which is why it is safer than the hand-rolled
`echo '!pkill -f "^sshd: root"' | colab exec` (that pattern also matches `root [priv]`
monitors, and needs `set +H` beforehand or bash history-expands the `!`). It is wired into
all three modes — interactive, `-- CMD` and `--proxy-mode` — so it frees a slot held by a
dead tunnel too.

| CLI | stale-slot recipe |
|---|---|
| >= 0.8.1 | `colab ssh --force -s NAME` (or `colab ssh -s NAME --force -- tmux`) |
| <= 0.8.0 | `set +H` then `echo '!pkill -f "^sshd: root"' \| colab exec` |

**One session, many channels.** Start the tunnel as an OpenSSH ControlMaster and open
shells as channels over it (verified on Termux, OpenSSH 10.6):

```bash
SOCK="${TMPDIR:-/tmp}/colab-NAME.sock"
ssh -M -S "$SOCK" -N -L 8014:127.0.0.1:8014 \
  -o ProxyCommand="colab ssh --proxy-mode -s NAME" \
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ExitOnForwardFailure=yes \
  root@localhost &
ssh -S "$SOCK" root@localhost                # interactive bash — no new Colab session
ssh -S "$SOCK" root@localhost 'nvidia-smi'   # one-shot
ssh -S "$SOCK" -O exit root@localhost        # close the tunnel, free the slot
```

`ssh -S` channels cost nothing against the limit. Equally valid: put `-L` on the
*interactive* ssh and drop `-N`, so one connection is both tunnel and shell.

**`BrokenPipeError` at logout is cosmetic.** On exit you may see

```
Exception ignored while flushing sys.stdout:
BrokenPipeError: [Errno 32] Broken pipe
```

It comes from the `--proxy-mode` helper, whose stdout is the pipe into `ssh`: after `ssh`
exits, Python's shutdown flush of that dead pipe raises EPIPE. The `except OSError` in its
write loop does not cover the interpreter's final flush. Harmless — the session had already
ended cleanly; `colab ssh 2>/dev/null` hides it (along with the linker/keyring noise).

## Timing Note

`time` around the command only measures the fast **local** part. Real remote execution time appears in the printed timestamps.

## Common Pitfalls & Lessons

- Short aliases (e.g. `c5a54b`) from `colab sessions` work best with `-s`.
- `colab run` needs a `.py` file — use `colab exec` for piped code.
- Sessions with `[?]` can be hard to re-attach.
- Always stop unused sessions with `colab stop`.
- **`colab exec --timeout` is a *silence* budget, not a runtime budget, and defaults to
  30 s.** A step that prints nothing for 30 s aborts with `TimeoutError: Timeout waiting
  for output: no message from the kernel for 30s`. This bites precisely the useful case:
  a setup line that writes into the FUSE-mounted Drive `$HOME` (`pip config set`, npm, git)
  can go quiet for a minute. Pass `--timeout 900` (or `0` for no limit).
- **`colab ssh --identity` must point at an existing private key** — see "The Two Doors".
- **A bare `colab exec` with no `-s`** picks the only active session and errors if there
  are several; naming it explicitly is cheaper than debugging the guess.
- **`colab ssh` returns 255 when the transport drops** and 0 on `exit`/Ctrl-D, so a
  reattach loop can key on 255 — but only for an interactive tty; agents should use
  `-- CMD` instead.

## `colab new` Is Already Synchronous — Don't Build a Readiness Poll

`colab new` blocks until the backend has actually finished assigning the VM. It only
returns once it has printed `[colab] Session READY.`, and it exits non-zero if
assignment fails. There is no separate "created but not yet ready" state to wait out.

Do **not** invent a poll loop, a sleep-and-retry-`colab status` check, or a dummy `colab exec` heartbeat to "wait for the session to come up." That's solving a problem
that doesn't exist and just adds latency and false-negative risk. The correct pattern
is the plain shell default:

```bash
set -euo pipefail   # -e: abort the script the instant any command exits non-zero
colab new --gpu T4 -s my_session
# reaching this line already means the session is ready — proceed directly
```

or equivalently, inline: `colab new --gpu T4 -s my_session && <next command>`.
Either one is just "check the exit code," nothing more elaborate is needed.

## Two Different Failure Shapes for `colab new` — Don't Treat Them the Same

`colab new` can fail for two structurally different reasons. Telling them apart
matters, because only one of them is helped by retrying:

1. **Transient backend error — `503 Service Unavailable`.** Google's assign endpoint was momentarily overloaded. This *can* legitimately be
   retried (with a short backoff) and will often succeed a few seconds later.

2. **`412 Precondition Failed` → `TooManyAssignmentsError`.** This means the account has already hit its concurrent-runtime quota — there is
   an existing active session (yours or leftover from an earlier run) still holding
   an assignment. **Retrying does nothing** — the condition won't clear on its own,
   no matter how long you wait or how many times you ask. The quota is enforced
   per-account by Colab's backend and applies uniformly across CPU/GPU/TPU — a CPU
   session and a GPU session both count as "1" against the same limit, so switching
   hardware type does not sidestep it. The known-tier ceiling has been reported as
   1 concurrent session on the free tier and up to 3 on Colab Pro, but Google does
   not publish or guarantee an exact number — treat it as "small and account-tied,"
   not as a fixed constant to hardcode.
   
   The fix is to free the quota, not to wait: check `colab sessions` before creating
   a new one, and `colab stop` anything already listed there (especially anything
   left over from a previous run of your own script that didn't clean up after
   itself). A robust wrapper should default to this defensively — stop stale
   sessions first — rather than assuming the account starts clean.

Practical takeaway: on a `colab new` failure, look at *which* error it is before
deciding what to do. A bare retry loop that doesn't distinguish the two will spin
uselessly forever against a `412`, while correctly recovering from a `503`.

## Don't Confuse a Script Syntax Error With a Runtime Error

If a `.sh` wrapper aborts partway through with something like `unexpected EOF while looking for matching` after an apparently unrelated Colab
error upstream, don't assume the two are connected. Run `bash -n script.sh` first
to check pure syntax in isolation — a stray quote, an unclosed heredoc, or a leftover
character from editing can produce a parse-time error that has nothing to do with
whatever Colab-side failure happened earlier in the same run, even though they show
up in the same terminal output and look causally linked.

## If `colab`/`jupyter_kernel_client` Fails to Import (`zmq.backend.cython` errors)

If invoking `colab` itself throws `ImportError: cannot import name '_device' from partially initialized module 'zmq.backend.cython'`, this is not a bug in `google-colab-cli`. It happens when an
old `pyzmq` (pre-26.x) was already present on the machine from unrelated prior work
(commonly pulled in by `ipykernel`) before `google-colab-cli` was installed — pip
only upgrades a dependency if the currently installed version fails its declared
lower bound, so a pre-existing old `pyzmq` silently satisfies `jupyter_client`'s loose `pyzmq>=25.0` constraint without actually being ABI-compatible with it. This is
environment-specific, not reproducible on a clean install. Fix: `pip install --user --no-cache-dir --upgrade jupyter_client` (its own dependency resolution will pull a
compatible `pyzmq`). Don't chase `zmq` (no underscore) — that's an unrelated
placeholder package on PyPI, not `pyzmq`.

## The Golden Rule: A Loop Cannot Manufacture a Resource That Doesn't Exist

The single most important instinct to suppress: when a command fails, the reflex to
wrap it in a bigger retry loop, a longer sleep, or more attempts is only valid if the
underlying blocker is genuinely time-bound (see the `503` case above). It is **not**
valid for every failure, and applying it universally is the same failure mode as
"if `sudo` didn't work, `sudo` harder" — adding force to a problem that isn't about
force. Before adding *any* retry/wait logic, first identify: is the blocking
condition something that resolves on its own with time, or is it a hard external
state (quota, capacity, permissions, config) that no amount of asking again will
change? If it's the latter, looping just burns time and produces misleading log
noise ("failed 40 times!") around what is really a single, simple, unretryable fact.
The sections below are two concrete instances of this.

## Ghost Sessions — `[?]` Entries the CLI Can't Manage Anymore

A session can end up in a state where `colab sessions` still lists it (with a `[?]`
in place of its name) but `colab stop`, `colab ssh`, `colab exec`, etc. all say
`No active sessions found`. This happens when the CLI's *local* session cache
(`~/.config/colab-cli/sessions.json`) and Colab's *backend* assignment state
diverge — typically after the CLI itself detects a broken connection
(`Session 'X' appears to be lost (404/401). Cleaning up.`) and wipes its local
record of the session, while the backend still has the VM assigned to your account.
`colab sessions` queries the backend directly, so it keeps showing the orphan;
`colab stop`/`colab ssh` resolve against the local cache, which is now empty —
hence the contradictory-looking output.

**There is currently no CLI command to fix this** (no `colab adopt`/reattach
command exists yet as of this writing — it's an open feature request,
see `googlecolab/google-colab-cli` discussion #49). Don't loop `colab stop`,
don't retry `colab sessions`, don't try `-s [?]` — none of it will work, because the
local state the commands need simply isn't there anymore.

**The actual fix:** open `https://colab.research.google.com` in a browser → Runtime
→ Manage sessions, and terminate the orphaned runtime from there. That UI reads
from the same backend `colab sessions` does, independent of the CLI's local cache,
and terminating it there frees the concurrent-session quota immediately.

## When *Every* Session Shows `[?]` — Truncated `sessions.json` and the Silent Re-Create Trap

The single-ghost case above has a sibling that looks similar and is considerably worse.
If `colab sessions` lists **all** your runtimes as `[?]`, the local cache has not lost one
entry — it has lost everything:

```bash
ls -l ~/.config/colab-cli/sessions.json     # 0 bytes == empty, not "no sessions"
```

Cause: two `colab` processes writing that file at the same time. The write is not atomic,
so a `colab sessions` / `colab stop` / `colab log` issued while another `colab`
invocation is still alive (a long `colab exec` inside a wrapper, another terminal,
another agent) can leave the file truncated to zero. Nothing is recoverable from the CLI,
and Google has no idea about your names: a name is only a local nickname for
`endpoint + url + token`.

The dangerous part is what `-s NAME` means in that state:

| command | with a live local record | with `sessions.json` empty |
| --- | --- | --- |
| `colab exec -s NAME` | attaches to the existing kernel | `Session 'NAME' not found`, exits non-zero |
| `colab console -s NAME` *(gone in 0.8.0)* | — | — |
| `colab stop -s NAME` | stops that runtime | not found |
| `colab ssh -s NAME` | attaches to the existing runtime | **silently creates a NEW runtime** under that name (its own help: "`-s NAME` creates the session if missing") |

So `colab ssh` can look like a successful reattach while you are in fact sitting on a
brand-new VM with no Drive. Tell them apart in one command:

```bash
ssh -o ProxyCommand="colab ssh --proxy-mode -s NAME" root@localhost \
  'hostname; ls -a /content'
```

A bare `/content` (only `sample_data`, no `drive`, none of your files) means you were
rented a fresh machine, not reconnected; `hostname` differing between runs is the same
signal. The old runtime is now another `[?]` orphan, still holding quota and still
holding whatever Drive consent it had — consent belongs to the runtime, not the name, so
it does not transfer.

**Prevention:** never run two `colab` commands concurrently from different terminals or
agents — not even the harmless-looking `colab sessions` next to a long `colab exec`.
Serialise them, or give each run its own state file with the global `--config <path>`
flag. Check `ls -l sessions.json` whenever names behave strangely.

**Recovery:** none from the CLI, same as the single-ghost case. Terminate the orphans at
`https://colab.research.google.com` → Runtime → Manage sessions; any surviving local
record stays usable, all orphaned ones are lost.

## `colab drivemount` Failing Once Right After (Re)Connecting Is Expected

The very first `colab drivemount` (or any `colab exec`-based automation) call
against a session that was just created, or reconnected to after being idle, can
throw a `404` on `.../api/kernels` while the remote kernel-gateway wakes up. A
second call immediately after typically succeeds. This is a known warm-up quirk,
not a bug to retry-loop around — one deliberate second attempt is the fix, not a
`while` loop:

```bash
colab drivemount -s "$SESSION_NAME" || true   # expected first-call 404 while gateway wakes; second call is the real one
colab drivemount -s "$SESSION_NAME"
```

Two structurally different reasons make that first call not finish, and they need
different responses — tell them apart with `colab log -s NAME -t drive_auth_needed`:

| what you see | meaning | response |
| --- | --- | --- |
| `404` on `…/api/kernels` | kernel gateway still waking | one more identical call |
| a `drive_auth_needed` event plus `Press Enter after you have granted access…` | this runtime has no Drive consent yet | hand the URL over, wait for the click, then call again |

Both can occur in the same run, in either order (consent first, then a 404 on the retry),
and neither is helped by a `while` loop.

`|| true` is preferable here to toggling `set +e`/`set -e` around the line: it's
scoped to exactly the one command that's allowed to fail, so a script running under
`set -e` still aborts loudly on any *other*, unexpected failure.

## Two Auths, Not One — and the Drive-consent Gate Is Human-in-the-Loop

`colab` involves two independent kinds of authorization, and an AI agent can complete only the first:

1. **CLI login** — `colab whoami`, via the OAuth/ADC flows in the Authentication section above.
   Machine-doable.
2. **Google Drive consent** — triggered the first time `colab drivemount` (or anything needing
   `/content/drive`) runs against a session. The CLI prints an
   `https://accounts.google.com/o/oauth2/v2/auth?…` URL and then blocks on:
   `Press Enter after you have granted access…`

The second is a **human-in-the-loop consent**: it needs a browser plus the account owner's
approval, so an agent **cannot** satisfy it alone. The correct agent behaviour is to
**surface the URL and stop**, let the human grant access and press Enter, then continue —
*not* to wrap `drivemount` in a retry loop. This is the "Golden Rule" failure shape again: the
blocker is a missing human action, not a transient error, so retrying manufactures nothing but
latency and misleading log noise ("failed 40 times" around a prompt waiting for a person).

**What the "Press Enter" actually reads: nothing that matters.** `automation.py` opens
`/dev/tty`, calls `readline()`, and discards the result (falling back to
`sys.stdin.readline()`, then `input()`, when there is no tty). Pasting the `4/0AUn6Hd-…`
code that Google sometimes displays and pressing Enter on an empty line are therefore
indistinguishable to the CLI. The browser approval is what grants Drive; the prompt is
only an acknowledgement that you are finished.

**Whether Google shows that copy-a-code page depends on the browser, not the CLI.** The
request is `response_type=none+gsession`: a browser that already holds a
`colab.research.google.com` session completes the round-trip silently, while a cold or
incognito browser falls back to showing a code. Both end in the same server-side grant —
don't read the difference as nondeterminism.

**No tty at all skips the gate rather than blocking.** In an agent shell, `open("/dev/tty")`
raises `OSError` (`No such device or address`), the fallback read gets EOF, and execution
continues immediately. The mount then fails — but a wrapper that exits on that failure
never reaches its interactive shell (`colab ssh`), so an agent can safely trigger the flow
just to harvest the URL. It still cannot complete a mount on its own.

Consequences worth remembering:

- The consent URL is **ephemeral** (note `redirect_uri=…/authorize-for-drive-credentials-ephem`)
  — per-session and time-limited, so a stale URL is useless; regenerate before handing it over.
- **Stopping a session drops the Drive mount**, and the next session needs Drive re-consented.
  So don't stop sessions casually "to be tidy" while the workflow still needs Drive — `colab
  stop` frees the concurrent-session slot but costs you the Drive authorization.
- **Consent belongs to the runtime, not the name.** A runtime the CLI has lost keeps its
  grant on Google's side but is unreachable by name; a fresh runtime created under the old
  name starts unconsented, so Drive must be approved again minutes after the first approval.

## `503 Service Unavailable` on `colab new --gpu ...` Is Often NOT Transient — It Can Mean "No GPU Capacity, Full Stop"

This is the most important failure shape to get right, because it looks identical
to the genuinely transient `503` case (same error text, same status code) but
requires the opposite response.

**Symptom:** `colab new --gpu T4 -s NAME` repeatedly throws
`ColabRequestError: ... Service Unavailable`, even after waiting a minute or more
between tries, even with a fully clean session state (`colab sessions` confirms
nothing else is assigned).

**How to tell which case you're in, in one step:** try `colab new -s NAME` with
*no* `--gpu`/`--tpu` flag (plain CPU). If that succeeds instantly while the GPU
variant keeps failing, the backend itself is fine — there is simply no GPU capacity
available for your account right now. This is Google's free-tier dynamic usage-limit
system (documented, if vaguely, at
https://research.google.com/colaboratory/faq.html#usage-limits), the same wall the
browser UI shows more legibly as *"Cannot connect to GPU backend — you cannot
currently connect to a GPU due to usage limits."* `google-colab-cli` just passes
this straight through as a raw `503` instead of that friendlier message.

**Do not build a retry loop for this case.** No amount of retrying, backoff, or
waiting a fixed short interval manufactures GPU capacity that Google isn't
allocating to a free-tier account at that moment — this can persist for minutes to
(per widely reported user experience) hours. A robust script should fail fast and
say so plainly, not spin. If GPU access is genuinely required and blocked, the only
real levers are: try a different accelerator (`--gpu L4` instead of `T4` —
availability is tracked per chip type, not as one pooled resource), wait an
unknown/long amount of time, or purchase compute units (Pay-As-You-Go or Colab Pro)
to move into a better-prioritized queue — waiting inside the script fixes nothing
that purchasing or switching doesn't also require.

**What a "compute unit" actually is**, for sizing that last option: it's a
currency-like credit (~$0.10 each), *not* a fixed block of time — different
hardware burns it at different rates, so "units" alone don't tell you how long
you'll get:

| Hardware    | Approx. units/hour          | Approx. hours per 100 units |
| ----------- | --------------------------- | --------------------------- |
| TPU         | ~1.76/hr                    | ~57 hrs                     |
| T4          | ~1.76–1.96/hr               | ~51–57 hrs                  |
| L4          | somewhat above T4           | —                           |
| V100        | ~5/hr                       | ~20 hrs                     |
| A100 (40GB) | ~13–15/hr                   | ~6–8 hrs                    |
| A100 80GB   | highest of the standard set | —                           |

Google doesn't publish a fixed, guaranteed rate table, and even sub-variants within
one chip type (e.g. A100 40GB vs 80GB) can burn differently — treat these as rough
planning numbers, not contract terms. Also note: a fresh account sitting at
`0 compute units` on the free tier is not "out of units" in the exhaustion sense —
units are a Pro/Pay-As-You-Go concept entirely separate from the free tier's GPU
usage-limit gate; buying units doesn't top up a meter you were draining, it moves
you into a different allocation queue.

**Bottom line for an AI operating this CLI:** if a GPU session request fails and a
same-second CPU request on the same account succeeds, stop — report the GPU
capacity wall plainly and ask the user how they'd like to proceed (different chip,
wait, upgrade, or fall back to CPU) rather than retry-looping a request that a
CPU-only workload doesn't even need in the first place.

---

## The Drive-Backed `$HOME`: Why an Install There Costs ~5× — and the Knob That Fixes It

`setup/colab_paths_add.sh` (the file `colab_me` sources at the end) exports
`HOME=/content/drive/MyDrive/Shared` and `USER_BASE=…/.local`. Consequences:

- npm's **global prefix** and pip's **user base** both live on the FUSE mount, so
  a "temporary" Colab install persists into Google Drive and is billed against the
  Drive quota weeks later.
- **The mount cannot hardlink.** `@opencode/cli`'s `postinstall.mjs` calls
  `fs.linkSync(source, bin/opencode.exe)` and falls back to `copyFileSync`. On
  Drive that fallback always fires, so one install materialises as
  `bin/opencode.exe` **plus** the four `node_modules/@opencode/cli-linux-x64*`
  binaries: 5 real files, 3 of them byte-identical, 1238 MiB instead of 247 MiB.
- **npm cannot prune that for you, and no config key can.** The package ships 12
  platform packages; `os`/`cpu` filtering cuts them to 4 on linux-x64, and the
  survivors are indistinguishable to npm because the variant packages declare
  **no `libc` field** (their package.json holds only `cpu, license, name, os,
  repository, version`). npm's `libc` knob exists (`libc = null` in npm 11) but
  filters on a declared field, so it has nothing to match. Same for AVX2: only
  `-baseline` vs plain differs, and that is not expressible.

### Measured behaviour (npm 11.19.1 on Colab; 11.9.0 on a laptop — same results)

| Invocation | Platform packages installed | Files on disk |
|---|---|---|
| `npm i -g @opencode/cli` | 4 | 5 |
| `npm i -g --omit=optional @opencode/cli` | **4 — flag silently ignored** | 5 |
| `npm_config_omit=optional npm i -g …` | 4 — still ignored | 5 |
| `npm i --omit=optional --prefix DIR @opencode/cli` | **0** | **1** |

`omit=optional` is honoured only for **non-global** installs; the control case
(`esbuild`, whose platform package is the same kind of direct optional dependency)
behaves identically, so this is npm's global tree, not opencode's packaging.

The single file is not a degraded install. With the optional packages absent,
`postinstall.mjs` falls into `installPackage()`, which `npm install`s only the one
matching package into `os.tmpdir()`, copies the binary to `bin/opencode.exe`, and
deletes the temp tree — with `verifyBinary()` gating it, so a failed download
errors out instead of leaving a stub.

### Recipe A — the `--prefix` trick (recommended: one package, no prune, no risk)

A **non-global** install pointed at the prefix you want, plus one symlink:

```bash
DIR=/content/drive/MyDrive/Shared/.local     # or /root/.oc for an ephemeral copy
npm i --omit=optional --no-save --no-package-lock --prefix "$DIR" @opencode/cli
mkdir -p "$DIR/bin"
ln -sfn ../node_modules/@opencode/cli/bin/opencode.exe "$DIR/bin/opencode"
"$DIR/bin/opencode" --version                # must print v2.2.x
```

Verified end to end: exactly one 247 MiB file, and `$DIR` ends up holding **only**
`node_modules` — `--no-save --no-package-lock` stops npm writing `package.json`
and `package-lock.json` into the prefix (without them you get both, which is
harmless but untidy in `.local`). npm also creates
`$DIR/node_modules/.bin/{opencode,opencode2}`, so putting that directory on `PATH`
works even without the manual symlink.

Caveats: the payload lives in `$DIR/node_modules`, so `npm ls -g` does not list it
and `npm update -g` will not touch it — upgrade by re-running the same command.

### Recipe B — standard global layout, then prune (and prove it survived)

Use this when something depends on `npm root -g` / `npm ls -g`:

```bash
npm i -g @opencode/cli && \
  P="$(npm root -g)/@opencode/cli" && \
  "$P/bin/opencode.exe" --version && \
  rm -rf "$P"/node_modules/@opencode/cli-linux-* && \
  "$P/bin/opencode.exe" --version
```

The ordering is the whole point. A prune that runs after a failed install, or that
also removes `bin/opencode.exe`, leaves a dangling `…/bin/opencode` symlink — and
bash reports a dangling PATH entry as `command not found`, which sends you hunting
through `PATH` for a filesystem fault that is not there. Cost: 1238 MiB downloaded,
247 MiB kept.

### What does not work, and why

| Idea | Outcome |
|---|---|
| `npm config set omit optional` (global) | breaks `esbuild`, `rollup`, `sharp`, `@swc/*` — same publishing trick, and `rollup` has no fallback |
| `npm i -g @opencode/cli-linux-x64` | nothing to run: the variant package declares **no `bin`** |
| `--libc=glibc` | no-op: no variant declares `libc` |
| global install into an ephemeral `$HOME` | works, but still 5 files — ~1.2 GB of scratch **downloaded** per session |

Best of both worlds for a Colab wrapper: Recipe A with `DIR=/root/.oc` — 247 MiB
in the ephemeral overlay, **zero** bytes on Drive, nothing to prune, and only the
version string needs persisting.

On a normal ext4 machine the same package wastes less (the launcher is hardlinked,
so 4 files / ~915 MiB rather than 5), but the platform packages are still
installed; Recipe A avoids them there too, and Recipe B's prune frees nothing when
the surviving variant *is* the launcher's inode — `links` drops to 1 and the byte
count stays identical.

### Deleting over the mount is trash, not destruction — but `df` is not the receipt

- `rm` of a **file** on `/content/drive` leaves it with `explicitlyTrashed=true`
  (verified through the Drive API) — recoverable from Trash for 30 days.
- **Trash is per account, and not necessarily yours.** After `rm -rf` of four
  variant folders the package genuinely shrank (1238 → 247 MiB), yet a search as
  the collaborator credential returned nothing (`trashed = true and name contains
  'cli-linux'` → 0 items). The objects went to the trash of whichever account the
  **mount** runs as, which need not be the account behind your API credential.
  Sweep the web UI as that account.
- `df -h /content/drive` reports **Drive quota** and does not move until Trash is
  emptied; a 1 GB delete can show the same percentage twice. Never read `df` as a
  receipt for a delete — check `stat`/`ls` on the mount, or the API's `trashed`
  flag.
- Only the **owner** can trash. A collaborator holding the `writer` role gets
  `403 insufficientFilePermissions`, and "Remove from my Drive" reclaims zero
  bytes. Consequence: to clean a tree you must act as the account that owns it —
  in the CLI that means the account behind `colab whoami`, and for the browser
  flow the account that granted Drive consent.

### Never `du -sh` a multi-GB tree over the mount from the kernel

`colab exec` has **one** execution slot per session. A `du` walking 12 GB across
FUSE leaves `colab status -s NAME` reporting `Status: BUSY (exec(stdin))` for
minutes; every later `colab exec` returns nothing, and any `--proxy-mode` bridge
that is still alive (a `colab_me` tunnel from an older wrapper, a `crispasr_colab.sh`
master, a detached `colab ssh`) makes the ssh door answer:

```
[colab] Already-active SSH session (HTTP 429): another `colab ssh` is connected
```

Use bounded probes (`ls -l`, `stat -c '%s'`, `find -maxdepth 2`) instead. To
reclaim a wedged slot: `colab restart-kernel -s NAME` — it keeps the VM and the
mount, but **loses the env `colab_me` sourced**, so `HOME` reverts to `/root` and
`colab_paths_add.sh` must be re-sourced before any further install work. A bare
`exec` shell therefore has no Drive `.local/bin` on `PATH` and a `command not
found` there is the environment rather than a broken install — though since you
always re-enter through `colab_me`, that is a lab curiosity, not a daily hazard.

### `~` may resolve into a shortcut target

`realpath ~/Downloads` can return
`/content/drive/.shortcut-targets-by-id/<folder-id>/Shared/Downloads` — the same
bytes as `/content/drive/MyDrive/Shared/Downloads`, reached through a Drive
shortcut. Resolve with `realpath` before deriving paths from `$HOME`, and never
assume the `MyDrive/...` form is the only name for a file.

## GPU Experiments: Decide the Accelerator *Before* `colab new`

The session type is the first decision, not the first command. Read the
workload's code before creating anything: an install path that force-upcasts
to fp32 on CPU (`if device.type == "cpu": dtype = torch.float32`) plus a
multi-GB checkpoint announces "GPU" from the source. Creating a CPU session
first, discovering the mismatch mid-install, stopping it, and creating a GPU
session costs the session quota (**only one session at a time**) plus ~6
minutes of setup. Do the paper work first:

```bash
# before any session exists: read the code that decides the device
grep -rn "device.type == \"cpu\"" /path/to/package/          # dtype forcing
grep -rn "attn_implementation\|sdpa\|flash" /path/to/package # attention kernel
```

## Ship Code as a Wheel, Not a git URL or a Tarball

Three ways to get a repo-only package onto a VM, in order of cost:

- **`pip install git+https://…@<sha>`** — fails on a fresh clone with
  `fatal: reference is not a tree` when pip's shallow fetch cannot see a raw
  SHA not on the default branch. Also: the local clone's HEAD may not be on the
  public remote at all (verified — checkout failed there too).
- **`git archive` tarball** — works, but it is a two-step dance: ship the
  tarball, extract, `pip install /path`.
- **`pip wheel /local/clone -w dist/`** — once, on a machine that has the repo.
  Then `pip install dist/<name>-<ver>-py3-none-any.whl` on the VM: one file,
  exact code, no git on the target, exact-version provenance for free. The
  wheel *is* the tarball with its installation logic pre-resolved. Costs ~1
  minute to build and sidesteps every failure above.

## Pre-flight Memory Arithmetic on Paper

Before launching anything expensive on unfamiliar hardware, one paragraph on
paper: what gets allocated, where, in which dtype, and what the hardware
supports. Two of three failures in a real session were measurable-on-paper
errors:

- **Eager attention materialises N_heads × L² score tensors.** 16 heads ×
  11.6k tokens² × 2 B ≈ 8.6 GiB — bigger than a T4's free VRAM. This is
  arithmetic, not experiment; the OOM traceback was confirming a calculation.
- **The GPU's kernel support decides dtype choices.** T4 is sm_75: no native
  bf16, no FlashAttention. bf16 + SDPA falls back to the *math* backend, which
  materialises the same 8 GiB score tensor in fp32. fp16 gets the
  memory-efficient cutlass kernel and fits with room to spare.
- **Check where the dispatch happens.** `attention_interface =
  ALL_ATTENTION_FUNCTIONS.get_interface(self.config._attn_implementation, …)`
  reads the attribute *at forward time*, so setting it on the loaded model is
  the lever — no package edit needed. If the dispatch happened at import time,
  the same flag would be a no-op.
- **Watch for dtype forcing in the install path** (measured case,
  2026-11-13): MOSS-Transcribe-Diarize's `model_runner.py` upcast the bf16
  checkpoint to fp32 on CPU, unconditionally — silently overriding its own
  `--dtype` flag, and holding both the 1.83 GB checkpoint and a 3.6 GB fp32
  copy at load. On a full 881 s file that cost **6.03 GB peak RSS**; deleting
  the branch gave **3.69 GB and +11 % wall time**, with a 99.4 %-identical
  transcript. So: the flag being overridden is a bug, the memory saving is
  arithmetic, and the speed is a *measurement*, not a prediction — on AVX2-only
  CPUs BF16 has no native GEMM and PyTorch runs convert → fp32 SGEMM →
  convert, which on skinny decode GEMMs costs ~10 % (it should win outright on
  AVX-512_BF16 / AMX / ARM BF16). Do not assume "matmuls upcast anyway, so
  bf16 storage is free": storage rounding is a different numeric run, and the
  fallback path is slower, not equal. One grep at pre-flight finds it:
  `grep -rn "float32" <package>/`. Same lesson in reverse on GPU: bf16
  *storage* is native, but the *kernel* a given GPU picks (T4 has no bf16
  flash path) decides the real allocation. **Filed upstream as
  OpenMOSS/MOSS-Transcribe-Diarize#64**, with the measurements above and a
  revertible `apply`/`revert`/`check` patch script
  (`ai_ml/mtd_cpu_bf16.sh` in Ubuntu_Scripts_1) — copy the script from the
  issue on a machine without that repo.

Empiricism is for the two things that remain uncertain *after* that paragraph —
not for the first two guesses.

## Read the CLI Defaults Before Trusting Them

The stock CLI had three traps: no attention-implementation flag (hard OOM),
`--max-new-tokens` default 2048 that silently truncates a 6562-token transcript
(confounding the very thing being measured), and no progress output until
completion. When the stock CLI is missing a knob, a ~10-line driver that
reuses the library's own functions (`generate_transcription`, the exporters)
keeps the experiment honest — only the kernel or the length cap changes, not
the science. Also check the output naming: `--out-dir` versioned from the
start beats renaming files afterwards.

## Smoke Test Before the Real Run

A 60-second clip exercises load → prefill → decode → export in minutes. Two of
the three failures in the session died during the *full* run instead of a cheap
probe. A smoke test is also the cheapest possible way to confirm the
`--model`/`--out-dir`/`--dtype` flags actually reach the code path you think.

## Fire and Forget — No Polling

Launch with a detached wrapper, then read the log on demand — there is no
condition on the remote that a sleep-loop on the local shell helps:

```bash
ssh -o UserKnownHostsFile=$K -o ProxyCommand="colab ssh --proxy-mode -s NAME" \
  root@localhost 'apt-get install -y time >/dev/null 2>&1; \
  setsid nohup /usr/bin/time -v python driver.py > /content/run.log 2>&1 < /dev/null & echo started'
```

- **`/usr/bin/time` is NOT installed on Colab images** — the launch dies with
  `nohup: failed to run command '/usr/bin/time': No such file or directory`
  and GPU idle for minutes. `apt-get install -y time` first (or check with
  `command -v time`).
- **Let the driver write its own summary JSON** (`peak_gpu_alloc_gb`,
  `prompt_len`, `generated_tokens`, `elapsed_sec`) — that plus the `time -v`
  block is the whole record, and neither needs a watcher.
- **Polling is pure theatre.** A background job does not get faster because
  it is stared at; every `sleep N; ssh … tail` is a turn spent on nothing.
  Check the log when you actually need the answer, not on a timer.

## One Experiment at a Time — Propose, Don't Bolt On

A second experiment bolted on mid-session (a CPU probe to answer a different
question) was never asked about, cost the user's message quota and trust, and
produced the polling-loop theatre above. If an experiment is worth running,
it is worth a one-line proposal: "want me to also run X, to answer Y?". Scope
additions the user did not request are the user's call, not the agent's.

## Moving Data: `colab upload` Beats the Script Payload ~20× (measured)

`colab run` ships *only the script text*: `sys.argv` is faked by embedding
`repr()`-quoted strings into one kernel code message. Data does not travel
with it. Two doors exist for bytes, and they differ by an order of magnitude
(measured on a home uplink, 2026-11-13):

| channel | payload | result |
| --- | --- | --- |
| script body / script args (kernel code message) | 47 MB | **never landed in 15 min** — upload-bound, first script line prints only after the whole payload arrives |
| `colab upload -s NAME file /content/file` | 34 MB | **45.7 s** |

Consequences:

- **`colab run` is for compute-only scripts.** A one-file script with data
  embedded (base64) only works while payload ≲ a few MB. Session+kernel
  overhead for a trivial script: **13.5 s** end-to-end (`--keep` probe).
- **For data, upload first, then exec**: `colab upload` needs an existing
  session (`-s`), so the sequence is `colab run --keep -s NAME setup.py` →
  `colab upload -s NAME …` → `colab exec -s NAME --timeout 7200 -f driver.py`
  → `colab stop -s NAME`. Four observable commands, no sleeps, no ssh.
- **`exec -f` streams progress and maps `sys.exit(N)` to the CLI exit code**,
  but its `--timeout` defaults to **30 s** — pass hours for real jobs. (`exec`
  appends the IPython "To exit: use…" warning and CLI log lines to stdout;
  `run`'s payload suppresses that warning — don't mistake the noise for
  script output when diffing transcripts.)
- A working end-to-end template (clone repo → `pip install .` → HF weights →
  fp16+SDPA transcription → summary JSON + transcript on stdout) lives in
  `templates/mtd_colab_driver.py` next to this file. Its setup measured
  8.7 s on Colab (torch/transformers preinstalled), model download 33 s.
- Don't `grep` a long *streaming* command — trimming `time -v` noise that way
  also blinds you to the progress that would have diagnosed the hang. Capture
  to a file (`> run.log 2>&1`), then inspect the file.
