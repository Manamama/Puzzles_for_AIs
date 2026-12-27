# The Colab `Shared` HOME: sharing, identities and ownership

**Verified:** 2026-12-26 against the live Drive API, a Colab session signed in
as `colab@example.org` (CPU runtime, `session_1`), and a local `gwscli`
session signed in as `main@example.net`.

> **For AI agents — placeholders and live checks.** All email addresses, folder
> IDs, permission IDs and file counts in this note are anonymized placeholders
> (RFC 2606 `example.*` addresses and synthetic IDs). If something described
> here does not work, or an account/permission does not look the way this note
> says, **check the live state** instead of trusting the placeholders: check
> the active account (e.g. `colab whoami` or the `gwscli` credentials), call
> the Drive API to list the real folder ID, permission IDs and roles, and
> compare those IDs. Substitute real values into any command before running it.

## The fact that confuses agents

`setup/colab_paths_add.sh` sets:

```bash
HOME=/content/drive/MyDrive/Shared
```

`Shared` is a folder in `owner@example.com`'s My Drive, shared with five other
accounts. Permissions on that folder are inherited by everything beneath it.
When an agent running as `colab@example.org` writes files under `$HOME`, those
files are **owned by `colab@example.org`** but remain **shared with the
folder's writers**. They are not orphaned, and no per-file sharing is needed.

## The folder

| Field | Value |
|---|---|
| Title | `Shared` |
| Folder ID | `<SHARED_FOLDER_ID>` |
| Owner | `owner@example.com` |
| Colab mount path | `/content/drive/MyDrive/Shared` |
| Resolved shortcut target | `/content/drive/.shortcut-targets-by-id/<SHARED_FOLDER_ID>/Shared` |

`/content/drive/MyDrive/Shared` is a Drive shortcut named `Shared`. It only
points at the folder above. A shortcut neither grants access nor changes
ownership. `realpath ~/Downloads` showing the `.shortcut-targets-by-id/...`
form is normal shortcut resolution, not evidence of a missing permission.

## Effective ACL on `Shared`

Six permission entries were listed for the folder on 2026-12-26:

| Permission ID | Shown as | Role |
|---|---|---|
| `<PERMISSION_ID_OWNER>` | `owner@example.com` | owner |
| `<PERMISSION_ID_MAIN>` | `main@example.net` | writer |
| `<PERMISSION_ID_WRITER_A>` | `writer-a@example.com` | writer |
| `<PERMISSION_ID_ALIAS>` | `alias@example.com` | writer |
| `<PERMISSION_ID_WRITER_B>` | `writer-b@example.net` | writer |
| `<PERMISSION_ID_WRITER_C>` | `writer-c@example.org` | writer |

### The identity alias trap

`colab@example.org` does **not** appear in the `Shared` permission list by
that email string. It is present under its other address:

- Permission ID `<PERMISSION_ID_ALIAS>` is shown as `alias@example.com` on
  `Shared`.
- The same ID is shown as `colab@example.org` with role `owner` on `.gwscli`,
  a folder created inside `Shared` by the colab account.

Drive permissions are attached to the numeric permission/user ID, not to the
displayed email address. **Compare IDs, not email strings.** Seeing only
`alias@example.com` in the folder ACL is not proof that `colab@example.org`
lacks access. That is why a Colab session signed in as `colab@example.org`
can mount `MyDrive/Shared` and traverse it.

## Ownership vs sharing

Sharing and ownership are separate properties:

- **Sharing** comes from the ancestor folder's permission list and is inherited
  by descendants.
- **Ownership** belongs to the account that created each file or folder.
- The folder's permission list is therefore the same set of six identities on
  descendants, while the `owner` role moves to whichever identity created that
  item. Examples:
  - `Shared` is owned by `owner@example.com`.
  - `Shared/Downloads` is owned by `main@example.net`.
  - `Shared/.gwscli` is owned by `colab@example.org`.
- A writer can edit and create children, but **only the owner** of an item can
  trash it. "Remove from my Drive" by a non-owner frees no quota.
- Moving a file out of `Shared` (or otherwise removing the access path) can
  orphan it for other accounts. Being created under `Shared` does not.

A 2026-12-26 partial scan found thousands of files owned by
`colab@example.org` inside `Shared` (mostly generated `.pyc`, build artefacts,
cache, and binary installs under `$HOME/.local` etc.). They inherit the
`Shared` ACL. They are clutter/Drive-quota pressure, not permission-loss
casualties.

## Operations and cleanup

- Check permissions through the API, e.g.:

  ```bash
  gwscli drive get_file_permissions --fileId <SHARED_FOLDER_ID>
  ```

  Do this from an account that has access. A local session signed in as
  `main@example.net` sees the folder but is not signed in as
  `colab@example.org`; an earlier false alarm came from comparing only the
  displayed email strings.
- To inspect or clean up `colab@example.org`-owned files, use a session
  authenticated as that account (for example the CPU Colab session where
  `setup/colab_paths_add.sh` has set the Drive `HOME`), or a tool with that
  account's credentials.
- `rm` over the Drive mount sets `explicitlyTrashed=true`; quota is not
  reclaimed until Trash is emptied. Inventory first; do not delete `$HOME`
  wholesale because it is a live shared HOME.
- Never place secrets under `Shared/` or in any `AGENTS.md`; the folder has
  multiple writer accounts and its files are reachable by Colab tooling.
- The short operational version for agents inside Colab lives in
  `Shared/.config/opencode/AGENTS.md` §5.4. Keep the two in sync; this file is
  the longer reference.

## What this does not change

- `colab@example.org` may also own files elsewhere in its own My Drive (such
  as other project folders). Those are separate from `Shared`.
- The permission list does not tell you which account is currently executing a
  job. Verify `colab whoami` or the active credentials before attributing owner
  or trash permissions.
- A Drive shortcut still must point at a folder the signed-in account can
  access. Here access exists through the ACL on `Shared` itself.
