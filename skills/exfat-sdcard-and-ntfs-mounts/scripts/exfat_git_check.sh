#!/usr/bin/env bash
# exfat_git_check.sh — read-only audit of git working trees stored on
# exFAT/FAT (filesystems without POSIX exec bits or symlinks).
#
# Usage: exfat_git_check.sh <dir-or-repo> [<dir-or-repo> ...]
#   Each argument is either a git repo or a parent directory; a parent is
#   scanned one level deep for */.git. Nothing is modified.
#
# Exit: 0 = every repo clean; 1 = at least one repo has findings; 2 = usage.
#
# Findings are the failure modes known to break `git pull` on exFAT:
#   MODE    files differing only (or also) by the executable bit 100644<->100755
#   MISSING deleted-from-worktree tracked files (often silent exFAT loss)
#   TYPE    index symlink (120000) whose type changed on disk
#   MOD     real content modifications (visible with core.filemode=false)
#   SUB     dirty gitlink/submodule entries
#   UNTR    untracked files
#   LINK    index symlink (120000) not present as a symlink on disk
set -u

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <dir-or-repo> [...]" >&2
  exit 2
fi

repos=()
for arg in "$@"; do
  if ! [ -d "$arg" ]; then
    echo "skip (not a directory): $arg" >&2
    continue
  fi
  if git -C "$arg" rev-parse --git-dir >/dev/null 2>&1; then
    repos+=("$arg")
  else
    while IFS= read -r -d '' g; do
      repos+=("$(dirname "$g")")
    done < <(find "$arg" -maxdepth 2 -name .git -print0 2>/dev/null)
  fi
done

if [ "${#repos[@]}" -eq 0 ]; then
  echo "No git repositories found." >&2
  exit 0
fi

bad=0
printf '%-28s %7s %6s %7s %4s %4s %4s %4s %4s  %s\n' \
  "REPO" "TRACKED" "MODE" "MISSING" "TYPE" "MOD" "SUB" "UNTR" "LINK" "VERDICT"
printf '%-28s %7s %6s %7s %4s %4s %4s %4s %4s  %s\n' \
  "----------------------------" "-------" "------" "-------" "----" "----" "----" "----" "----" "-------"

hint_mode=(); hint_missing=(); hint_type=()

for r in "${repos[@]}"; do
  name=$(basename "$r")
  if ! tracked=$(git -C "$r" ls-files 2>/dev/null | wc -l); then
    printf '%-28s %s\n' "$name" "ERROR: git ls-files failed"
    bad=1; continue
  fi
  st=$(git -C "$r" status --porcelain 2>/dev/null)
  st_nofm=$(git -C "$r" -c core.filemode=false status --porcelain 2>/dev/null)

  # executable-bit churn only (100644 <-> 100755); excludes symlink typechanges
  mode_only=$(git -C "$r" diff --summary 2>/dev/null \
    | grep -cE 'mode change (100644 => 100755|100755 => 100644)')
  missing=$(printf '%s\n' "$st_nofm" | grep -c '^ D ')
  typech=$(printf '%s\n' "$st_nofm" | grep -c '^ T ')
  modified=$(printf '%s\n' "$st_nofm" | grep -c '^ M ')
  untr=$(printf '%s\n' "$st_nofm" | grep -c '^?? ')

  # dirty gitlinks/submodules: plain-status ' M' lines whose path is a 160000 entry
  submod=$(git -C "$r" ls-files -s 2>/dev/null | awk '$1=="160000"{print $4}' \
    | while IFS= read -r g; do
        printf '%s\n' "$st" | grep -Fxq " M $g" && echo x
      done | wc -l)

  link_bad=0
  while IFS= read -r p; do
    [ -n "$p" ] || continue
    if [ ! -L "$r/$p" ]; then
      link_bad=$(( link_bad + 1 ))
    fi
  done < <(git -C "$r" ls-files -s 2>/dev/null | awk '$1=="120000"{print $4}')

  verdict="CLEAN"
  if [ "$missing" -gt 0 ] || [ "$typech" -gt 0 ] || [ "$link_bad" -gt 0 ]; then
    verdict="DAMAGED"; bad=1
  elif [ "$modified" -gt 0 ] || [ "$submod" -gt 0 ] || [ "$untr" -gt 0 ]; then
    verdict="DIRTY"; bad=1
  elif [ "$mode_only" -gt 0 ]; then
    verdict="MODE-CHURN"; bad=1
  fi

  printf '%-28s %7s %6s %7s %4s %4s %4s %4s %4s  %s\n' \
    "$name" "$tracked" "$mode_only" "$missing" "$typech" \
    "$modified" "$submod" "$untr" "$link_bad" "$verdict"

  [ "$mode_only" -gt 0 ] && hint_mode+=("$r")
  { [ "$missing" -gt 0 ] || [ "$typech" -gt 0 ] || [ "$link_bad" -gt 0 ]; } && hint_missing+=("$r")
  { [ "$typech" -gt 0 ] || [ "$link_bad" -gt 0 ]; } && hint_type+=("$r")
done

if [ "${#hint_mode[@]}" -gt 0 ]; then
  echo
  echo "Phantom executable bit (exFAT has no exec bit; core.filemode is true):"
  for r in "${hint_mode[@]}"; do
    printf '  git -C %q config core.filemode false\n' "$r"
  done
fi
if [ "${#hint_type[@]}" -gt 0 ]; then
  echo
  echo "Symlink entries (120000) not present as symlinks on disk:"
  for r in "${hint_type[@]}"; do
    printf '  git -C %q config core.symlinks false\n' "$r"
  done
fi
if [ "${#hint_missing[@]}" -gt 0 ]; then
  echo
  echo "Worktree differs from HEAD (missing files / typechanges). If 'git fsck"
  echo "--connectivity-only' is clean, restore from the object DB (after"
  echo "saving/committing local edits):"
  for r in "${hint_missing[@]}"; do
    printf '  git -C %q restore .\n' "$r"
  done
fi

exit "$bad"
