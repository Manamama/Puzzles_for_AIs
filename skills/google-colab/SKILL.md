---
name: google-colab-cli-tradecraft
description: Field-tested operational guidance for Google's official `colab` CLI (google-colab-cli) from scripts and non-interactive agent shells — sessions, authentication/ADC, multi-account switching, exec/ssh transport, Drive mounting, and failure handling (412 TooManyAssignmentsError, 429 SSH-session limit, 503 transient vs GPU capacity, ghost `[?]` sessions, truncated sessions.json, drivemount 404/consent). Also covers good practices for GPU/ML work on Colab, including choosing the accelerator before session creation, shipping code as a wheel, memory pre-flight arithmetic, upload vs script payload, no-polling fire-and-forget runs, and fresh-VM `litert-lm` setup (no preinstalled binary, no Vulkan ICD). Load before creating or debugging a `colab` session, writing a wrapper, adding retry loops, or planning a GPU/ML experiment on Colab.
---

# Google Colab CLI Tradecraft

Use `colab skill` or `colab readme` for the official basics first — this skill
assumes that base knowledge and covers operational pitfalls the basics omit.
Baseline behaviour: `google-colab-cli` 0.8.1.

## Authentication

Try:

```bash
colab whoami
```

If you get a `DefaultCredentialsError`, set up authentication. Two options:

1. **Browser flow** for interactive use:

   ```bash
   colab --auth=oauth2 whoami
   ```

2. **Application Default Credentials (ADC)** for scripts and automation:

   Follow <https://cloud.google.com/docs/authentication/external/set-up-adc>, or:

   ```bash
   gcloud auth application-default login
   colab --auth=adc whoami
   ```

## Several Google Accounts: One Live Token, Keyed by Email

Since `google-colab-cli` 0.7.6, the OAuth2 token normally lives in the OS
keyring under hard-coded names:

| what | value | follows `$HOME`? |
|---|---|---|
| vault | OS keyring (GNOME Keyring / macOS Keychain / Windows Credential Locker) | **no** — per user |
| service | `google-colab-cli` | no |
| username | `oauth_token` | no |
| fallback vault (no SecretService) | `~/.local/share/python_keyring/keyring_pass.cfg`, plaintext | yes |
| legacy token file | `~/.config/colab-cli/token.json` — read only when the keyring holds nothing, then migrated in and removed | yes |
| sessions / history / settings | `~/.config/colab-cli/{sessions.json,history/,colab.log,settings.json}` | yes |

Consequences on a desktop with an OS keyring:

- **`HOME=/some/profile colab …` does not select an account.** Every profile
  reads the same keyring entry and reports the same email.
- **`--config FILE` relocates `sessions.json` only** (and is forwarded into
  the `colab ssh` ProxyCommand child). It does not select an identity.
- **The keyring label is not the key.** Lookups use the `service` +
  `username` attributes; the display label is cosmetic. Two entries sharing
  the same attributes cannot meaningfully coexist.
- **Relocating `HOME` also relocates Python user site-packages and `~/.ssh`.**
  A `pip --user` install disappears under a different `HOME`, and `colab ssh`
  fails if the effective `~/.ssh` has no public key.

### Supported ways to use a second account

1. **`colab logout`, then sign in again.** One live token by design; switching
   back costs another browser round-trip.
2. **`--auth=adc` with one ADC file per account.** This is per-process rather
   than per-user:

   ```bash
   # once per account: its own gcloud config dir => its own ADC file
   CLOUDSDK_CONFIG=~/.config/colab-cli/gcloud-work \
     gcloud auth application-default login \
       --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory

   # then anywhere:
   GOOGLE_APPLICATION_CREDENTIALS=~/.config/colab-cli/gcloud-work/application_default_credentials.json \
     colab --auth=adc whoami
   ```

   `GOOGLE_APPLICATION_CREDENTIALS` is first in ADC's search order, so it
   overrides the default file without touching it. ADC is per-user, not per
   `gcloud config configuration`, hence the separate `CLOUDSDK_CONFIG` above.

### If you build an account-switching wrapper

The keyring allows only one live `google-colab-cli` / `oauth_token` entry at a
time. A wrapper can park other accounts under distinct `service` or `username`
values that the CLI never queries, then swap the live entry in place:

- Keep exactly one entry matching `google-colab-cli` / `oauth_token`.
- **Park before delete** — the parked refresh token may be the only copy of the
  outgoing account's credentials.
- Refuse to switch when the live token's owner is unknown (`colab whoami`
  unreachable) or the keyring is unreadable: "no email" or "no keyring" must
  never be read as "no token".
- Name parked entries by the account email, not by nicknames; the email is the
  only identity the CLI can report back.
- `sessions.json` stays shared across accounts. **Stop any live session before
  switching accounts:** otherwise the next command resolves a session name to
  another account's VM, gets 401/404, deletes the local record, and leaves the
  VM running as an orphan. Use `colab stop -s NAME` first or give each account
  its own `--config` and session names.

## Core Commands

- `colab new [-s name] [--gpu T4|L4|A100|...]`: create a session
- `colab sessions`: list sessions and short aliases
- `colab exec`: run code (best with piped stdin)
- `colab run script.py`: one-shot fresh VM
- `colab upload -s NAME FILE DEST`: upload a file into an existing session
- `colab stop -s NAME`: release a session
- `colab ssh -s NAME`: shell over SSH (`-- CMD …` runs one command and returns
  its exit status; `--proxy-mode` is a ProxyCommand bridge)
- `colab repl -s NAME`: interactive Python REPL on the VM
- `colab log -s NAME [-t TYPE] [-o FILE]`: structured history
- `colab restart-kernel -s NAME`: restart the kernel while keeping the VM and
  mount (the environment resets)
- `colab drivemount -s NAME`: mount Google Drive at `/content/drive`

`colab console` was removed in `google-colab-cli` 0.8.0. Use
`colab ssh -s NAME -- CMD` for scripted shell commands or `colab exec` for
kernel-door code.

## Best Way to Run Multi-Line Commands

```bash
cat <<'EOF' | colab exec
!date
!uname -a

import datetime
print("[remote]", datetime.datetime.now().isoformat())
EOF
```

- Use `<<'EOF'` (single quotes) to avoid local shell expansion.
- Prefix shell commands with `!`; put Python code directly.
- **`!` lines do not share shell variables.** Each runs in its own subshell, so
  `P=/some/path` on one line is empty on the next. Set variables on every `!`
  line that uses them, or do the whole job in one `!bash -c '…'`.

## For Agents: Use `colab exec` or `colab ssh -- CMD`, Never an Interactive Door

- Interactive doors (`colab ssh -s NAME` with no command, `colab repl -s
  NAME`) wait on a tty and hang in non-interactive shells.
- **`colab exec`** with piped stdin is the kernel-door entry point. It runs
  Python, accepts `!shell` lines, and does **not** consume the runtime's SSH
  slot.
- **`colab ssh -s NAME -- CMD`** is the shell-door entry point: one command,
  then returns. Piped output is byte-exact and the exit status is the remote
  command's (unlike `colab exec`, where `echo '!false' | colab exec` exits 0).
  It *does* consume the runtime's single SSH slot.

Minimal GPU recipe:

```bash
colab sessions                         # check and stop stale sessions first
colab new --gpu T4 -s session_1_gpu    # synchronous; prints "[colab] Session READY." or exits non-zero
printf '!nvidia-smi\n' | colab exec -s session_1_gpu
```

## The Two Doors: `exec` (kernel) and `ssh` (shell)

Both are non-interactive and land on the same VM with the same `/content`.

```bash
# kernel door — python, with !shell lines allowed
printf 'import sys\nprint(sys.version)\n!ls /content\n' | colab exec -s NAME

# shell door — one command, then the bridge closes
ssh -o ProxyCommand="colab ssh --proxy-mode -s NAME" root@localhost \
  'hostname; uname -sr; ls -a /content'
```

- `colab ssh --proxy-mode` is an OpenSSH `ProxyCommand` bridge over WebSocket,
  not a replacement for `ssh`.
- `--identity` selects the public key sent in the SSH header. The key is
  derived with `ssh-keygen -y -f`, so the **private** key must exist at that
  path. RSA keys are refused server-side; use ed25519 or ECDSA.
- Files written over `ssh` are immediately visible to `colab exec` and vice
  versa — one filesystem, two doors.
- `df -h /content/drive` reports **Google Drive quota**, not the runtime's
  local disk.

## One SSH Session Per Runtime — the 429 Wall and ControlMaster

Colab limits concurrent SSH sessions per runtime server-side by plan (often 1
on the free tier). Every SSH-door use counts, **including
`colab ssh --proxy-mode`**. A background tunnel, an interactive `colab ssh`,
and any wrapper tunnel therefore collide:

```text
[colab] Already-active SSH session (HTTP 429): another `colab ssh` is connected to this runtime.
```

The slot is released by killing the local process, not by waiting. Find a
stale bridge with:

```bash
ps -eo pid,args | grep -F 'colab ssh --proxy-mode -s NAME' | grep -v grep
```

| where the stale session lives | fix |
|---|---|
| a local process still holds the slot | kill it (probe above) |
| the client died and nothing local holds it | `colab ssh --force -s NAME` |

`colab ssh --force` (0.8.1+) runs `pkill -P $(pgrep -o -x sshd)` on the VM over
the kernel channel before connecting — it frees the slot without needing an SSH
session and without the pitfalls of hand-rolled `pkill` patterns.

**One session, many channels.** Use an OpenSSH ControlMaster so one SSH
connection carries multiple shells/tunnels without consuming extra Colab
sessions:

```bash
SOCK="${TMPDIR:-/tmp}/colab-NAME.sock"
ssh -M -S "$SOCK" -N -L 8014:127.0.0.1:8014 \
  -o ProxyCommand="colab ssh --proxy-mode -s NAME" \
  -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ExitOnForwardFailure=yes \
  root@localhost &
ssh -S "$SOCK" root@localhost                # interactive shell — no new Colab session
ssh -S "$SOCK" root@localhost 'nvidia-smi'   # one-shot
ssh -S "$SOCK" -O exit root@localhost        # close the tunnel, free the slot
```

Or put `-L` on the interactive `ssh` and omit `-N`, so one connection is both
tunnel and shell.

**`BrokenPipeError` at logout is cosmetic.** It comes from the `--proxy-mode`
helper flushing stdout after `ssh` exits. The session has already ended
cleanly; `colab ssh 2>/dev/null` hides it if needed.

## Common Pitfalls and Timeouts

- Short aliases (e.g. `c5a54b`) from `colab sessions` work with `-s`.
- `colab run` needs a `.py` file — use `colab exec` for piped code.
- **`colab exec --timeout` is a silence budget, not a runtime budget, and
  defaults to 30 s.** A step that prints nothing for 30 s aborts with
  `TimeoutError: Timeout waiting for output: no message from the kernel for
  30s`. Pass `--timeout 900` (or `0` for no limit) for quiet setup or long work.
- **`colab ssh --identity` must point at an existing private key.**
- **A bare `colab exec` with no `-s`** picks the only active session and errors
  if there are several; name the session explicitly.
- **`colab ssh` returns 255 when the transport drops** and 0 on `exit`/Ctrl-D.
  Agents should use `-- CMD` instead of interactive reattach loops.
- A local `time` around a command only measures the fast local part; real
  remote execution time is in remote timestamps/output.

## `colab new` Is Already Synchronous — Don't Build a Readiness Poll

`colab new` blocks until the backend assigns the VM, prints `[colab] Session
READY.`, and exits non-zero on failure. There is no "created but not ready"
state to wait out. Do not add sleep-and-retry loops or dummy `colab exec`
heartbeats.

```bash
set -euo pipefail
colab new --gpu T4 -s my_session
# reaching this line means the session is ready
```

## Two Failure Shapes for `colab new`

1. **Transient backend error — `503 Service Unavailable`.** Google's assign
   endpoint was momentarily overloaded; retrying with a short backoff can work.
2. **`412 Precondition Failed` → `TooManyAssignmentsError`.** The account has
   hit its concurrent-runtime quota. Retrying does nothing; the quota is
   per-account and shared across CPU/GPU/TPU. Free it: inspect `colab sessions`
   and `colab stop` stale/leftover sessions first.

A bare retry loop that does not distinguish the two spins forever on a `412`
while correctly recovering from a `503`.

## `503` on `colab new --gpu …` Can Mean No GPU Capacity

The same `503` text can mean the free-tier GPU usage limit or no accelerator
capacity for that account, not a transient backend failure. Tell the two apart
by trying a plain CPU session: if `colab new -s NAME` succeeds immediately while
the GPU variant keeps failing, the backend is fine and GPU capacity is scarce
or rate-limited for the account right now.

Do not retry-loop this. No amount of waiting manufactures GPU capacity. The
real options are a different accelerator type, waiting an unknown time, or a
better queue via paid compute units. Compute units are a currency-like credit
(~$0.10 each) burned at different rates per hardware — not a fixed block of
time — and are a Pro/Pay-As-You-Go concept separate from the free tier's GPU
gate. Fail fast and report the wall plainly rather than looping.

## Ghost Sessions — `[?]` Entries the CLI Can't Manage

`colab sessions` may list a session as `[?]` while `colab stop`/`ssh`/`exec`
say `No active sessions found`. This happens when the local cache
(`~/.config/colab-cli/sessions.json`) and the backend diverge — typically after
a 404/401 cleanup removed the local record while the VM stayed assigned.
`colab sessions` reads the backend; the other commands read the local cache.

There is no CLI command to adopt such a session. The fix is in the browser:
open `https://colab.research.google.com` → Runtime → Manage sessions and
terminate the orphaned runtime there. Do not loop `colab stop` or try `-s [?]`.

## When *Every* Session Shows `[?]` — Truncated `sessions.json`

If all runtimes show `[?]`, the local cache is empty/truncated:

```bash
ls -l ~/.config/colab-cli/sessions.json     # 0 bytes means empty, not "no sessions"
```

Cause: two `colab` processes writing the non-atomic file at once — a `colab
sessions`/`stop`/`log` issued while a long `colab exec` or another agent is
still writing can leave it truncated.

The dangerous part is what `-s NAME` means with an empty cache:

| command | live local record | `sessions.json` empty |
|---|---|---|
| `colab exec -s NAME` | attaches to kernel | `Session 'NAME' not found`, exits non-zero |
| `colab stop -s NAME` | stops runtime | not found |
| `colab ssh -s NAME` | attaches to runtime | **silently creates a NEW runtime** under that name |

A bare `/content` (only `sample_data`, no `drive`) or a changing `hostname`
means you were rented a fresh machine, not reconnected. The old runtime remains
an orphan holding quota and Drive consent (consent belongs to the runtime, not
the name).

**Prevention:** never run two `colab` commands concurrently — even `colab
sessions` next to a long `colab exec`. Serialise them, or give each run its own
state file with `--config <path>`. **Recovery:** terminate orphans at
`https://colab.research.google.com` → Runtime → Manage sessions.

## Don't Confuse a Script Syntax Error With a Runtime Error

If a shell wrapper aborts with something like `unexpected EOF while looking for
matching`, check syntax locally with `bash -n script.sh` before blaming Colab.
A stray quote, unclosed heredoc, or leftover edit can produce a parse error
unrelated to the Colab failure earlier in the same output.

## `colab` Import Error Involving `zmq.backend.cython`

`ImportError: cannot import name '_device' from partially initialized module
'zmq.backend.cython'` is an environment conflict, not a `google-colab-cli`
bug. A pre-existing old `pyzmq` (e.g. pulled in by `ipykernel`) can satisfy
`jupyter_client`'s loose `pyzmq>=25.0` declaration while being ABI-incompatible.
Fix:

```bash
pip install --user --no-cache-dir --upgrade jupyter_client
```

Do not chase `zmq` (no underscore) — that is an unrelated PyPI package.

## The Golden Rule: A Loop Cannot Manufacture a Resource That Doesn't Exist

Before adding retry/wait logic, decide whether the blocker is genuinely
time-bound (a transient 503) or a hard external state (quota, capacity,
permissions, config, missing human consent). Looping on a hard state only burns
time and produces misleading log noise. The failure sections below are concrete
instances.

## `colab drivemount` and the Human-in-the-Loop Drive Consent

The first `colab drivemount` (or `colab exec` automation needing `/content/drive`)
against a newly created/idle session can return `404` on `…/api/kernels` while
the remote kernel gateway wakes up. A second call typically succeeds:

```bash
colab drivemount -s "$SESSION_NAME" || true
colab drivemount -s "$SESSION_NAME"
```

Two different causes need different responses — distinguish with
`colab log -s NAME -t drive_auth_needed`:

| what you see | meaning | response |
|---|---|---|
| `404` on `…/api/kernels` | kernel gateway still waking | one more identical call |
| `drive_auth_needed` plus `Press Enter after you have granted access…` | runtime has no Drive consent yet | surface the URL, wait for human approval, then call again |

`|| true` is preferable to toggling `set +e`/`set -e`, scoping the allowed
failure to that exact command.

### Two Auths, Not One

`colab` has two independent authorizations:

1. **CLI login** (`colab whoami`, OAuth/ADC) — machine-doable.
2. **Google Drive consent** — triggered by `colab drivemount`; the CLI prints
   an `https://accounts.google.com/o/oauth2/v2/auth?…` URL and blocks on
   `Press Enter after you have granted access…`.

The second is **human-in-the-loop**. An agent should surface the URL and stop,
not wrap `drivemount` in a retry loop. The Enter prompt reads nothing
meaningful — the browser approval grants access; the prompt is only an
acknowledgement. Pasting a code and pressing Enter on an empty line are
equivalent to the CLI.

- The consent URL is ephemeral and time-limited; regenerate rather than reusing
  a stale URL.
- **Stopping a session drops its Drive mount**; the next session needs consent
  again. Don't stop a session casually while its workflow still needs Drive.
- **Consent belongs to the runtime, not the session name.** A lost runtime keeps
  its grant on Google's side but is unreachable by name; a fresh runtime under
  the same name starts unconsented.
- With no tty, the prompt falls back to EOF and execution continues
  immediately, but the mount fails. An agent can safely trigger the flow to
  harvest the URL, but cannot complete the mount alone.

## Drive-Backed `$HOME`: Quota, FUSE and Cleanup

If a wrapper sets `HOME` onto Google Drive (for example
`HOME=/content/drive/MyDrive/Shared`), every global/user install lands on the
FUSE mount and persists against Drive quota:

- Avoid putting npm global prefixes, `pip --user` trees, build caches, or
  virtualenvs under a Drive-backed `$HOME`. Install into an ephemeral directory
  (e.g. under `/root` or `/content`, not `/content/drive`) or use a prefix +
  symlink, and persist only what you actually need.
- The mount cannot hardlink; package installers fall back to copying and can
  multiply large binaries.
- `df -h /content/drive` reports Drive quota and does not drop until Trash is
  emptied; don't read it as a receipt for a delete. Check `stat`/`ls` or the
  Drive API's `trashed` flag.
- **`rm` over the Drive mount sets `explicitlyTrashed=true` rather than
  destroying the object.** It is recoverable from Trash for 30 days, and trash
  is per-account — not necessarily the account behind your API credential.
- Only an item's **owner** can trash it. A collaborator with `writer` role
  gets `403 insufficientFilePermissions`, and "Remove from my Drive" reclaims
  zero bytes. Clean up as the account that owns the files (the account behind
  `colab whoami` / the browser Drive consent).
- A Drive shortcut still must point at a folder the signed-in account can
  access; `realpath` may resolve through `.shortcut-targets-by-id/...` rather
  than `MyDrive/...`. That is normal shortcut resolution, not a missing
  permission.

For shared Drive folders, inherited ACLs, permission-ID aliases, and ownership
vs sharing, see `colab_shared_home.md` beside this skill.

### Don't Walk Multi-GB Trees Over FUSE From the Kernel

`colab exec` has one execution slot per session. A `du` scanning many GB over
the Drive mount can leave the session `BUSY (exec(stdin))` for minutes; later
exec calls return nothing and any alive SSH doors may report 429. Use bounded
probes (`ls -l`, `stat -c '%s'`, `find -maxdepth 2`) instead. If wedged,
`colab restart-kernel -s NAME` keeps the VM and mount but resets the
environment — re-source any `HOME`/`PATH` setup before further installs.

## GPU/ML Experiments on Colab

### Decide the Accelerator Before `colab new`

Session type is the first decision, not the first command. Read the workload's
code before creating anything: an install path that force-upcasts to fp32 on
CPU plus a multi-GB checkpoint already signals "GPU". Creating CPU first,
discovering the mismatch mid-install, stopping, and creating GPU wastes session
quota and setup time. Check before launching:

```bash
grep -rn "device.type == \"cpu\"" /path/to/package/          # dtype forcing
grep -rn "attn_implementation\|sdpa\|flash" /path/to/package # attention kernel
```

### Ship Code as a Wheel, Not a git URL or a Tarball

- `pip install git+https://…@<sha>` can fail on a fresh clone with `fatal:
  reference is not a tree` when the shallow fetch cannot see a raw SHA not on
  the default branch.
- A `git archive` tarball works but needs two steps (ship, extract, install).
- Build a wheel where the repo lives: `pip wheel . -w dist/`, upload/install
  the single `.whl` on the VM — one file, exact code, no git required on the
  target, clean version provenance.

### Pre-Flight Memory Arithmetic on Paper

Before an expensive run, write down what gets allocated, where, in which dtype,
and what the hardware supports:

- **Eager attention materialises N_heads × L² score tensors.** Do the
  arithmetic before launching; an OOM traceback should be confirmation, not the
  discovery method.
- **GPU kernel support decides what fits.** Example: T4 is sm_75 — no native
  bf16 FlashAttention; bf16 + SDPA can fall back to a math kernel and allocate
  a large fp32 score tensor, whereas fp16 may use a memory-efficient kernel.
- **Check where dispatch happens.** Some libraries read `attn_implementation`
  at forward time (setting it on the loaded model works); if dispatch happens
  at import time the same flag is a no-op.
- **Watch for dtype forcing in the install path.** A training/inference script
  may unconditionally upcast a checkpoint on CPU and override its own `--dtype`
  flag. One `grep -rn "float32\|bf16" <package>/` at pre-flight can find it.
  Don't assume storage dtype equals compute dtype; kernel fallback can change
  both memory and speed.

Empiricism is for what remains uncertain after that paragraph, not the first
two guesses.

### Read a CLI's Defaults Before Trusting Them

Stock ML CLIs often hide traps: no attention-kernel flag, a default
`--max-new-tokens` that silently truncates long outputs, no progress output
until completion, or output naming that already embeds the run settings. When
the stock CLI lacks a knob, a small driver that reuses the library's own
functions can change only the target knob without confounding the experiment.
Check defaults and output naming before the run.

### Smoke Test Before the Real Run

A short clip exercises load → prefill → decode → export in minutes and is the
cheapest way to verify flags reach the code path you expect. Many failures found
in full runs would have appeared in a smoke test.

### `litert-lm` on a Fresh Colab VM (No Drive Mount)

A fresh Colab image has **no preinstalled `litert-lm`** (no binary, no pip
package, no `/root/.litert-lm`). It also has **no Vulkan ICD**, so the GPU
delegate cannot start until you supply one. If you are not using Drive, do not
call `colab drivemount` for this — `/content/drive` is not needed; keep the
model on the ephemeral overlay:

```bash
# shell door; ~16 s on a T4 VM, 3.1 GiB bundle in ~45 s
pip install --no-cache-dir litert-lm
export LITERT_LM_DIR=/root/.litert-lm
litert-lm import --from-huggingface-repo \
  litert-community/gemma-4-E4B-it-litert-lm \
  gemma-4-E4B-it-gpu.litertlm gemma-4-E4B-it-gpu.litertlm
```

Use the `-gpu` bundle on GPU hosts: the generic bundle silently falls back to
CPU, and `litert-lm serve` has no `--backend` override, so the bundle is the
placement decision there.

**The Vulkan ICD gotcha.** `/etc/vulkan/icd.d` is empty on the stock T4 image.
Skipping this step makes `litert-lm benchmark` / GPU inference die with
`vkCreateInstance: Found no drivers!` → `INTERNAL: No adapters found`. The
NVIDIA libs are in `/usr/lib64-nvidia`; pointing the ICD at
`libGLX_nvidia.so.0` is a decoy (it exports `vk_icdGetInstanceProcAddr` but
returns NULL for `vkCreateInstance`). `libEGL_nvidia.so.0` works:

```bash
cat >/etc/vulkan/icd.d/nvidia_icd.json <<'JSON'
{
  "file_format_version": "1.0.1",
  "ICD": {
    "library_path": "/usr/lib64-nvidia/libEGL_nvidia.so.0",
    "api_version": "1.3.275"
  }
}
JSON
litert-lm benchmark gemma-4-E4B-it-gpu.litertlm
# T4 expectation: ~1074 tok/s prefill, ~51 tok/s decode, ~8.5 s init
```

- **`run` vs `serve` after warm-up:** the first `litert-lm run` writes disk
  caches beside the bundle (vision encoder program + weight cache, ~150 MiB)
  and later `run` processes reuse them. Warm per-image `run` then costs only
  ~3 s more than a warm persistent `serve` — not the full ~20 s cold-init cost.
  A persistent server is optional for batch captioning, not mandatory.
- **Everything is ephemeral.** A fresh runtime must repeat pip install, model
  fetch, and the ICD file (~1–2 min total, model included). Copy results off the
  VM incrementally; do not leave the only copy under `/content` or wait for a
  restart to discover it.
- **Do not hold the bundle in Drive.** A 3.1 GiB model under `/content/drive`
  burns Drive quota for no persistence benefit when the datacenter link refetches
  it in ~45 s. `LITERT_LM_DIR=/root/.litert-lm` keeps it local and cheap.
- **Data upload, not setup, dominates on a slow uplink.** Measured `colab
  upload` throughput on one home link was ~33 KiB/s (877 KiB took 26.6 s), so a
  90 MB image tarball costs ~45–50 min. Pack one tar, upload once, return only
  the small output (for example JSONL/HTML), and don't per-image upload.

### Fire and Forget — No Polling

Launch a detached job over SSH, then read the log when you need the answer;
sleep-and-poll loops on the local shell do not make the remote job faster:

```bash
ssh -o ProxyCommand="colab ssh --proxy-mode -s NAME" root@localhost \
  'apt-get install -y time >/dev/null 2>&1; \
   setsid nohup /usr/bin/time -v python driver.py > /content/run.log 2>&1 < /dev/null & echo started'
```

- `/usr/bin/time` is **not installed on Colab images** by default; have the
  driver record timing or install `time` first.
- Have the driver write its own summary JSON (memory, token counts, elapsed
  time) plus the `time -v` block; no watcher is needed.
- Capture streaming output to a file (`> run.log 2>&1`) and inspect it later.
  Don't pipe a long streaming command through `grep`, which hides the progress
  you may need to diagnose a hang.

### One Experiment at a Time

If an additional experiment is worth running, propose it first instead of
bolting it onto a running session. Scope additions are the user's call.

### Moving Data: `colab upload` Beats the Script Payload

`colab run` ships only the script text: `sys.argv` is faked by embedding
quoted strings in a kernel code message, and the whole payload must arrive
before the first line prints. For real data, upload first:

- **`colab run` is for compute-only scripts.** Embedding a few MB of base64 can
  work; large payloads stall and make a script look hung.
- **Sequence for data:** start/keep a session, `colab upload -s NAME FILE
  /content/FILE`, then `colab exec -s NAME --timeout 7200 -f driver.py`, then
  `colab stop -s NAME`.
- `colab exec -f` streams progress and maps `sys.exit(N)` to the CLI exit
  code, but its `--timeout` is a 30 s silence limit — pass hours for real jobs.
- `colab exec` appends IPython "To exit: use…" notices and CLI log lines to
  stdout; don't mistake that noise for script output.
