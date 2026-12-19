> Part of the `exfat-sdcard-and-ntfs-mounts` skill (legacy note; see `../SKILL.md` for the current model).

# CrispASR Storage & FUSE Troubleshooting Guide


Summary: 

Just use: `sudo git -c core.fileMode=false -c core.symlinks=false -c pull.rebase=false pull`. 

The below is legacy and unnneeded mostly:

This guide documents the behavior of FUSE/sdcardfs on Android storage volumes and provides robust techniques for diagnosing and resolving EPERM-related filesystem locks.

## 1. The Core Problem: Synthetic Metadata Gating
Android storage (specifically on external SD cards) is mediated by a FUSE/sdcardfs daemon, typically managed by `MediaProvider`. 
- **The "Lock":** Android GUI File Managers register themselves as owners of directories they move/create in the `MediaProvider` SQLite database.
- **The Symptom:** This ownership triggers FUSE-level `EPERM` (Operation not permitted) errors for standard users (e.g., Termux) during `rename(2)` syscalls, even if POSIX permissions appear correct (`rwx`).
- **Persistence:** This state is non-volatile; it is backed by the `MediaProvider` database and persists across reboots.

## 2. What to AVOID
- **Do NOT trust `logcat`:** It rarely captures the specific FUSE daemon refusal logic.
- **Do NOT trust `ll`/`stat`/`getfattr`:** These tools only display cached/synthetic metadata that often lies about the true restrictive state.
- **Do NOT rely on reboots:** Reboots refresh volatile daemon memory but usually reload the restricted state from the persistent database.
- **Avoid "Ugly" `sudo` workarounds:** Frequent use of `sudo mv` is a sledgehammer that forces database reconciliations. Use targeted SQL updates or cleaner reconciliation triggers.

## 3. Recommended Diagnostic Tooling
The source of truth is the **MediaProvider SQLite database**. 

### A. Detect Locked Folders (Read-Only)
Instead of destructive rename-testing, query the database directly to check ownership status.

```bash
# Check if a specific directory is locked by an app
sudo sqlite3 /data/data/com.google.android.providers.media.module/databases/external.db \
  "SELECT _data, owner_package_name FROM files WHERE _data = '/path/to/folder'"
```
*   `owner_package_name = NULL`: Unlocked (Access usually allowed).
*   `owner_package_name = <package_name>`: Locked to that app's Scoped Storage sandbox.

### B. Proactive Scripting (Safe Reconciliation)
Instead of arbitrary `sudo mv` calls, use SQL to clear the restriction cleanly:

```bash
# Force MediaProvider to release the restriction by nullifying the owner
sudo sqlite3 /data/data/com.google.android.providers.media.module/databases/external.db \
  "UPDATE files SET owner_package_name = NULL WHERE _data LIKE '/path/to/folder%'"
```
*This approach tells the daemon that the folder is no longer exclusively owned by an app, allowing Termux full R/W access without actually renaming the directory.*

## 4. Git Configuration
When operating on FUSE-backed filesystems, Git can struggle with metadata atomicity. Use these settings to stabilize Git behavior:

```bash
git config core.ignoreCase true
git config core.fileMode false
git config core.fsyncObjectFiles false
```
