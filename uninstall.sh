#!/usr/bin/env bash
# @relation(R-SET-3, scope=file)
# Kandra — undo the install. Never deletes ~/ledger (the scientist's registered decisions live there) and never
# touches a file it did not create or that was changed since.
#   bash uninstall.sh [--dry-run]
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"; DRY=0
case "${1:-}" in "") ;; --dry-run) DRY=1;; *) echo "usage: bash uninstall.sh [--dry-run]; nothing changed"; exit 2;; esac
CL="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"; LG="$HOME/ledger"
run() { if [ "$DRY" = 1 ]; then echo "  [dry-run] $*"; else "$@"; fi; }
run env LEDGER_DIR="$LG" python3 "$SRC/ledger/settings_merge.py" remove      # also when ~/ledger was deleted before
if [ -e "$CL/CLAUDE.md" ]; then
  if [ "$DRY" = 1 ]; then echo "  [dry-run] remove KANDRA block from $CL/CLAUDE.md"; else
  python3 - "$CL/CLAUDE.md" <<'PY'
import os, re, sys
p = os.path.realpath(sys.argv[1]); old = open(p, encoding="utf-8").read()
new = re.sub(r"\n*<!-- KANDRA BEGIN -->.*?<!-- KANDRA END -->\n?", "\n", old, flags=re.S)
new = new.rstrip("\n") + "\n" if new.strip() else ""
if new != old:
    if new: open(p + ".lab-tmp", "w", encoding="utf-8").write(new); os.replace(p + ".lab-tmp", p)
    elif os.path.islink(sys.argv[1]): open(p, "w").close()
    else: os.remove(p)
PY
  fi; fi
for f in "$SRC"/claude/agents/lab-*.md; do t="$CL/agents/$(basename "$f")"
  if [ -e "$t" ]; then if cmp -s "$f" "$t"; then run rm "$t"; else echo "kept $t (changed since install)"; fi; fi; done
for d in "$SRC"/claude/skills/*/; do t="$CL/skills/$(basename "$d")"
  if [ -e "$t/SKILL.md" ]; then if cmp -s "$d/SKILL.md" "$t/SKILL.md"; then run rm "$t/SKILL.md"; run rmdir "$t" 2>/dev/null || true
  else echo "kept $t (changed since install)"; fi; fi; done
for d in "$CL/agents" "$CL/skills"; do [ -d "$d" ] && run rmdir "$d" 2>/dev/null || true; done
echo "Removed the lab system from $CL. Kept: $LG (registers, documents, backups in $LG/backup)."
