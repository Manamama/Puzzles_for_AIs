---
name: exfat-sdcard-and-ntfs-mounts
description: "Diagnose and repair what goes wrong on exFAT SD cards (Android / Windows / Linux) and NTFS mounts on Linux. Use when an SD card corrupts after an unclean shutdown, crash or 'Black Screen of Death'; when chkdsk reports 'Corruption was found while examining the volume bitmap' and drops FOUND.000/*.CHK; when Android shows 'Scanning SD card…' but never repairs; when git pull/status/checkout misbehaves on an SD card (phantom mode changes, symlink typechanges, missing tracked files, EPERM on rename, broken packfiles); or when an NTFS volume (ntfs3 / ntfs-3g) has dirty-volume or cache-write failures. Includes the mount-time checker audit on Android, FOUND.000 triage, exfatprogs fsck.exfat usage, git flags, and pstore crash-log capture. Do NOT use for hardware NAND recovery, partitioning, or generic encryption."
license: MIT
---

# exFAT SD cards and NTFS mounts — what actually goes wrong

Two filesystem families dominate removable storage and both lie to you in ways
applications do not expect:

- **exFAT** has **no journal**. Any reset that is not a clean unmount can leave
  the allocation bitmap, directory entries and file sizes disagreeing. Nothing
  in Android repairs it; git, SQLite and IDEs choke on the debris.
- **NTFS** has a journal, but Linux drivers (`ntfs3`, `ntfs-3g`) do not repair a
  dirty Windows volume; they mount it read-only or write into a half-clean state.
  Windows' fast-startup / hibernation keeps NTFS dirty on purpose.

This skill is the diagnostic-and-repair path for both. It assumes a POSIX
shell; Android commands are marked **root** (Magisk/Termux `sudo`).

See also `references/SDCard_FUSE_storage_tricks.md` for the Android FUSE /
MediaProvider policy layer (`EPERM` on rename, MediaProvider SQLite ownership),
and `scripts/exfat_git_check.sh` for the read-only repo audit used in §4.

---

## 1. First triage — never guess, measure

```bash
lsblk -o NAME,SIZE,FSTYPE,LABEL,MOUNTPOINTS        # block device, fs type, mount
findmnt -no SOURCE,FSTYPE,OPTIONS /path/to/mount    # real driver + options
sudo dmesg | tail -40                              # kernel-side fs errors
```

On Android the card appears twice (both need care):

```
/dev/block/mmcblk0p1           raw block device (fsck target; the number varies)
/mnt/media_rw/<UUID>           raw exFAT mount, root:media_rw        (root)
/storage/<UUID>                FUSE view served by MediaProvider      (apps)
```

- `/storage/<UUID>` is a **policy daemon, not a disk** (see reference). A failure
  there that returns `EPERM` is a permission verdict, not a disk error; a failing
  card returns `EIO`/`EROFS`.
- `stat`, `ls -l`, `getfattr` on the FUSE view show synthetic metadata. Don't
  trust them for ownership or modes; inspect the MediaProvider DB when in doubt.
- The card's own filesystem (exFAT) never stores POSIX mode bits or symlinks.
  Every file reads `0777` or `0755` depending on the mount's `fmask`/`dmask`.

---

## 2. Android: the phone will never repair exFAT by itself

Verified on an Oplus/realme Android 11 (MediaTek, Magisk), but the pattern is
representative of stock/OEM Android:

| What Android does at mount | Reality |
|---|---|
| `vold` starts on `on early-fs` (before `post-fs-data`) | earlier than any Magisk `post-fs-data.d` script |
| runs the fs check for exFAT via `exfat::Check()` | binary is `/system/system_ext/bin/fsck_exfat`, an old **read-only** `exfatfsck` from exfat-utils ("Checking file system on %s", "ERRORS FOUND: %d", "No errors found", "volume was not unmounted cleanly", "fsck_exfat can not fix this corrupted file system!") |
| checker exits 1 (errors found) | vold logs **`ExFat Filesystem check failed.`** and **still returns success**, so the volume is mounted **read-write anyway** |
| checker binary missing | logs `Skipping exfat fs checks` and proceeds |
| checker exits with any code other than 0 or 1 | logs unknown exit code, returns `EIO` |
| `/dev/fscklogs/log` | absent in practice; no log written |
| `"Scanning SD card…"` notification | **MediaStore/MediaProvider indexing** (reads all files for the media DB), not a filesystem check; a 54k-file card takes minutes each insert/reboot |

- The **only** storage Android actually fsck's is adoptable/internal storage
  (`e2fsck`/`fsck.f2fs` on ext4/f2fs). Portable exFAT cards get the rubber stamp.
- **Magisk does not help**: no module or boot hook runs a filesystem repair, and
  the card is mounted long before late-boot scripts run.
- The read-only checker **detects** corruption (so `monkey`-free crashes might be
  logged by `vold`), but cannot rebuild a bitmap or recover lost chains. If you
  want the log: `logcat -b all -v time | grep -iE 'vold|exfat|fsck'` (it clears
  every reboot; the FUSE refusal logic often never logs at all).

**Consequence:** after every instant reset (watchdog "Black Screen of Death",
power loss, battery pull) the card accumulates bitmap/directory inconsistencies
until a real repairer runs. In practice the only reliable one in this chain is
Windows `chkdsk X: /f` (§5).

---

## 3. What damage looks like — and FOUND.000 triage

Unclean exFAT resets produce, in increasing severity:

1. **Lost chains** — clusters allocated in the bitmap but unreferenced by any
   directory. `chkdsk` collects them into `FOUND.000/FILE####.CHK`, each file a
   multiple of the cluster size (often 128 KiB), with the same mtime (the run's
   timestamp).
2. **Corrupt directory entries / emptied directories** — tracked files vanish
   silently; directories can remain while all their files disappear.
3. **Truncated or corrupt file contents** — packfiles, archives, photos, model
   weights fail checksums or gzip/zlib.

**Decode chkdsk's output first** (it writes UTF-16LE):

```bash
iconv -f UTF-16LE -t UTF-8 chkdsk_results.txt > chk.txt
grep -E "Corruption was found|bad sectors|Windows has made corrections|No further action" chk.txt
```

Typical healthy-card/bitmap-only result: `Corruption was found while examining
the volume bitmap`, `0 KB in bad sectors`, `Windows has made corrections to the
file system. No further action is required.` ("Corruption in the volume bitmap"
is metadata damage; 0 bad sectors means the card media is not necessarily
failing — the trigger was the unclean reset.)

**Do not assume FOUND.000 is junk.** Triage before deleting:

```bash
cd FOUND.000
ls | wc -l                                         # how many lost chains
# every size should be a multiple of the cluster size
for f in *.CHK; do stat -c %s "$f"; done | sort -n | uniq -c | head
file *.CHK | sort | uniq -c | sort -rn | head
# low-entropy files often carry text/repo metadata:
for f in *.CHK; do head -c4 "$f" | od -An -c; done | sort | uniq -c
```

Observed contents of one 9.88 GiB, 1,008-file `FOUND.000` from a corrupted exFAT
card included: git index files (`DIRC`), `packed-refs`, `.git/config`,
`CMakeCache.txt`, CMake Makefiles, subtitles, APK/ZIP fragments, float32 model
tensors (safetensors), a complete 121 MiB MP4 (`ftyp isom … ISO Media file
produced by Google Inc.`), PNG tiles — i.e. **unique data**, not copies.

To prove whether a lost chain duplicates a live file: compare against the live
tree by exact size (±1) and SHA-256 content (sample, don't hash 200 GB blindly).
If nothing matches, the lost chains are orphaned data; delete only after the
triage. Git objects that are missing from a repo may live here.

---

## 4. Git on exFAT / FUSE — the recurring failures

Running `git pull`/`git status` on an exFAT working tree combines three traps.
Audit any directory with the bundled script:

```bash
scripts/exfat_git_check.sh /path/to/card/GitHub /path/to/other/repo
# read-only: reports tracked, mode-only churn, missing, typechange, modified,
# untracked, non-symlink symlink entries and a verdict per repo
```

### 4.1 Phantom executable bit → every file "modified"

exFAT has no exec bit. With `fmask=0022` all files appear `0755`; git (with
`core.filemode=true`) compares `100644` vs `100755` and reports **every tracked
file modified** with 0 line changes (`git diff --summary` shows
`mode change 100644 => 100755`). Then:

- `git diff-index --quiet HEAD --` exits **1**;
- `git pull` (merge) refuses: *"Your local changes to the following files would
  be overwritten by merge"*.

Fix once per repo: `git config core.filemode false`. Or bypass for one command:

```bash
git -c core.fileMode=false diff --stat
git -c core.fileMode=false pull
```

### 4.2 Symlinks (`120000`) become 0-byte / plain files

exFAT cannot create symlinks. A cloned repo's `120000` entries end up as regular
files (frequently **0 bytes** if checkout aborted), showing as typechange `T`:

```bash
git config core.symlinks false    # check them out as plain files holding the target path
git restore .                     # rewrites the entries consistently
```

### 4.3 Case-insensitivity

exFAT folds case; git only knows that via `core.ignorecase`. If a repo was
cloned on ext4 and moved to exFAT, set `git config core.ignorecase true` to
avoid colliding paths and bogus untracked/overwrite checks.

### 4.4 Missing tracked files after a crash (silent data loss)

Symptom: `git status` shows dozens/hundreds of ` D` entries (often whole asset
directories empty), `git restore .` recovers them. Check timing before blaming
git: parent directory mtimes give the date the entries were removed; reflog
shows whether any git operation ran then:

```bash
git reflog --date=iso -n 5
git -c core.fileMode=false status --porcelain | grep '^ D' | head
```

If reflog shows only a months-old clone and the directory mtime is recent, the
filesystem lost the entries (exFAT damage or another tool), not git.

### 4.5 Crash debris and the rescue path

- Interrupted fetch leaves `.git/objects/pack/tmp_pack_*` and sometimes
  `index.lock`; delete stale `tmp_pack_*` only when no git process is running.
- If `git fsck --connectivity-only --no-dangling` is clean, the object DB is
  intact: `git restore .` restores missing worktree files — no copy needed.
- If pack/index files were truncated by filesystem damage, git errors are hard
  (`index file corrupt`, `bad object`, `early EOF`, `packfile cannot be
  accessed`). Restore from another clone/`$HOME` copy, or recover objects from
  `FOUND.000` after `chkdsk`.
- Cross-app rename on Android `/storage/<UUID>` can return `EPERM` (FUSE policy;
  see reference). Real root (`sudo git …`) bypasses it. This is independent of
  filesystem damage.

### 4.6 The rule that avoids all of it

**Do not keep the only live git working tree on exFAT.** Pull/clone/build on an
ext4/f2fs volume (e.g. Termux `$HOME`), then sync to the card **one-way**
(`rclone copy`, `rsync`, or a `git bundle`). If a repo must live on the card,
set the three flags and expect crashes to require `git restore .`:

```bash
git config core.filemode false
git config core.symlinks false
git config core.ignorecase true
sudo git -c core.fileMode=false -c core.symlinks=false -c pull.rebase=false pull
```

(If a pull leaves the worktree dirty, `git restore .` then retry. Never resolve
this with a loop of `mv`/`chmod`/`cp` — that is re-implementing the filesystem.)

---

## 5. Repair toolboxes

### 5.1 exFAT

| Platform | Tool | Notes |
|---|---|---|
| Windows | `chkdsk X: /f` (add `/r` to scan media; slow) | most thorough repairer; writes output to screen — save it (redirect writes UTF-16LE; decode with `iconv`) |
| Linux | `fsck.exfat` from **exfatprogs** (v1.4.x) | `fsck.exfat [-a|-n|-p|-y] <device>`; run on unmounted device only |
| Linux (old) | `fsck_exfat` / `exfatfsck` from **exfat-utils** | **read-only** checker — prints errors, cannot fix |
| Android | `pkg install exfatprogs` in Termux | gives real `fsck.exfat`/`dump.exfat`; must unmount first: Settings → Eject or root `sm unmount` (or `umount /mnt/media_rw/<UUID>`) |
| Inspect | `dump.exfat -r -s / <device>` | show directory entries / cluster chains |
| Rescue | `ddrescue` | if read errors (`dmesg` I/O errors) appear — copy first, repair the image copy |

**PATH trap (Debian/Ubuntu with both suites):** exfat-utils historically
installed `/usr/local/sbin/fsck.exfat → exfatfsck` (1.x) while exfatprogs is
`/usr/sbin/fsck.exfat`. Root's PATH puts `/usr/local/sbin` first, so plain
`fsck.exfat` can silently run the **read-only** 1.3.0 binary. Check
`fsck.exfat -V` or call `/usr/sbin/fsck.exfat` explicitly.

`fsck.exfat` flags (1.4.x): `-n` = no change (dry check), `-a` = auto repair
without asking, `-p` = preen, `-y` = yes to all, `-V` = version. Typical flow:

```bash
# Android, card unmounted, as root
fsck.exfat -n /dev/block/mmcblk0p1
fsck.exfat -p /dev/block/mmcblk0p1
sm mount private           # or reinsert the card
```

`fsck.exfat` fixes bitmaps/lost chains/directory metadata; Windows `chkdsk /f`
is still the reference for cross-links and orphan recovery in `FOUND.000`.

### 5.2 NTFS on Linux

```bash
findmnt -no SOURCE,FSTYPE,OPTIONS /media/user/DATA
# typical fstab entry (never chkdsk while mounted; keep a timestamped backup)
UUID=XXXX-XXXX /media/user/DATA ntfs3 uid=1000,gid=1000,umask=022,nosuid,nodev,nofail,x-gvfs-show 0 0
```

- **Dirty volume** (unclean Windows shutdown, hibernation, fast startup): the
  kernel driver refuses rw or behaves erratically; writes from Linux apps fail
  in confusing, application-level ways (SQLite `attempt to write a readonly
  database`, browser cache corruption, pip/package-manager write errors,
  `EACCES`/`EPERM` on rename). Run Windows `chkdsk /f` (or `chkdsk /spotfix` on
  newer Windows) — or on Linux `ntfsfix -d <device>` **only** to clear the dirty
  flag for a logically clean volume; `ntfsfix` is not `chkdsk` and does not
  repair directory corruption.
- **Driver choice:** `ntfs3` (in-kernel) vs `ntfs-3g` (FUSE). Both read/write;
  they differ on permissions, ACLs and edge cases. Decide once, keep it in
  fstab, and test with a write/rename after changing. Don't switch mid-session
  expecting the same cache behavior. `ntfsprogs-plus` can conflict with
  `ntfs-3g`.
- **Check NTFS health from Linux:** `ntfsinfo -m /dev/sdXN` (journal/dirty
  state), `dmesg`, `mount -v`. Don't run `ntfsfix` or chkdsk on a mounted volume.
- **Save the old fstab** before editing (`cp /etc/fstab /etc/fstab.bak-$(date
  +%Y%m%d-%H%M%S)`), validate with `findmnt --verify` or `mount -a`, then remount.
- The same `FOUND.000` / lost-chain story applies to NTFS after chkdsk.

---

## 6. Crash forensics on Android (pstore / ramoops)

When a phone reboots "black screen" repeatedly, the cause is in pstore (root):

```bash
sudo ls -l /sys/fs/pstore/
sudo cat /sys/fs/pstore/console-ramoops-0 | tail -100
sudo cat /sys/fs/pstore/pmsg-ramoops-0
```

- `console-ramoops-*` is the last kernel console text; `pmsg-ramoops-*` is the
  pstore message log. `/proc/last_kmsg` is usually empty on modern kernels.
- Look for the *last* lines: `reboot: Restarting system with command ''`,
  `ARCH_RESET`, `battery_shutdown`, `thermal_shutdown` vs a watchdog
  (`task: wdtk-*`, `watchdog`, hrtimer stacks) or a kernel panic (`Call trace:`).
  A clean power-key shutdown is not a BSOD; don't assume the pstore content
  matches the black-screen event until the timestamps line up.
- Capture the newest file right after each event; the ring is small (a few
  hundred KB) and older entries get overwritten.
- If the card was mounted when the shutdown happened, grep the log for
  `exfat`/`vold`/`mmc` lines; a clean unmount logs `[EXFAT] trying to unmount...
  unmounted successfully`.

---

## 7. Quick checklist

- [ ] `findmnt` exact FSTYPE and options; is it `/storage/<UUID>` (FUSE) or raw?
- [ ] exFAT damage? ran `chkdsk /f` or real `fsck.exfat` (not the read-only
      `exfatfsck`), on an unmounted device
- [ ] `FOUND.000` triaged (count, sizes, entropy, hashes) before deleting
- [ ] repos on card: `scripts/exfat_git_check.sh`, fix with
      `core.filemode=false`, `core.symlinks=false`, `core.ignorecase=true`
- [ ] missing tracked files with clean `git fsck` → `git restore .`
- [ ] `EPERM` on rename on Android → root (`sudo git`), not `chmod` loops
- [ ] NTFS dirty volume → Windows `chkdsk /f`; never chkdsk while mounted
- [ ] after each black-screen reboot: pull `/sys/fs/pstore` and read the tail
