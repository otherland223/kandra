#!/usr/bin/env bash
# @relation(R-SET-1, R-SET-2, scope=file)
# kandra — install for the current user. Additive and reversible (see uninstall.sh).
#   bash install.sh [--dry-run] [--no-hooks]
# --dry-run          print what would be written, change nothing
# --no-hooks         install everything but leave hooks off (enable later: python3 ~/ledger/hooks_off.py --on)
set -euo pipefail
SRC="$(cd "$(dirname "$0")" && pwd)"
DRY=0; HOOKS=1
for a in "$@"; do case "$a" in --dry-run) DRY=1;; --no-hooks) HOOKS=0;;
  *) echo "unknown option $a"; exit 2;; esac; done
CL="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"; LG="$HOME/ledger"; TS="$(date +%Y%m%d-%H%M%S)"
say() { echo "• $*"; [ "$DRY" = 1 ] || { mkdir -p "$LG"; echo "- $(date '+%F %T') $*" >> "$LG/INSTALL_LOG.md"; }; }
run() { if [ "$DRY" = 1 ]; then echo "  [dry-run] $*"; else "$@"; fi; }
backup() { [ -e "$1" ] || return 0; local b="$LG/backup/$TS${1#$HOME}"; [ -e "$b" ] && return 0
  run mkdir -p "$(dirname "$b")"; run cp -p "$1" "$b"; say "backup $1 -> $b"; }

trap 'echo "Install stopped at line $LINENO. Your project folders are untouched. Fix it and run it again, or run uninstall.sh."' ERR
# 1 preflight
if [ -d "$LG" ] && [ ! -e "$LG/INSTALL_LOG.md" ]; then echo "ABORT: $LG exists but was not made by this installer; nothing changed"; exit 1; fi
if [ -e "$CL/CLAUDE.md" ] && [ "$(grep -c 'KANDRA BEGIN' "$CL/CLAUDE.md")" != "$(grep -c 'KANDRA END' "$CL/CLAUDE.md")" ]; then
  echo "ABORT: $CL/CLAUDE.md has unmatched KANDRA markers; fix them by hand first"; exit 1; fi
command -v python3 >/dev/null || { echo "python3 missing"; exit 1; }
[ -d "$CL" ] || { echo "$CL missing: start Claude Code once first"; exit 1; }
avail=$(df -Pk "$HOME" | awk 'NR==2{print $4}'); [ "$avail" -gt 200000 ] || { echo "less than 200 MB free in HOME"; exit 1; }
case "$(df -P "$HOME" | awk 'NR==2{print $1}')" in drvfs*|C:*) echo "HOME is on a Windows drive; ~/ledger needs a Linux filesystem"; exit 1;; esac
case "$HOME" in *[[:space:]]*) echo "ABORT: the path of the home folder has a space in it; nothing changed"; exit 1;; esac
[ "$HOOKS" = 0 ] || ! grep -Eqs '"disableAllHooks"[[:space:]]*:[[:space:]]*true' "$CL/settings.json" || { echo "ABORT: disableAllHooks is on in $CL/settings.json. Turn it off or use --no-hooks; nothing changed"; exit 1; }
python3 -c 'import json,sys; json.load(open(sys.argv[1]))' "$CL/settings.json" 2>/dev/null || [ ! -e "$CL/settings.json" ] \
  || { echo "ABORT: $CL/settings.json is not valid JSON; nothing changed"; exit 1; }
say "install kandra from $SRC (claude: $(claude --version 2>/dev/null || echo 'not on PATH'); python: $(python3 --version))"

# 2 ledger: scripts always refreshed; registers only created if absent (never overwritten)
run mkdir -p "$LG/hooks" "$LG/state/sessions" "$LG/state/scope" "$LG/docs"
for f in "$SRC"/ledger/*.py "$SRC"/ledger/STANDARDS.md "$SRC"/ledger/INTERFACES.md; do run cp -p "$f" "$LG/"; done
for f in "$SRC"/ledger/hooks/*.py; do run cp -p "$f" "$LG/hooks/"; done
if [ ! -e "$LG/config.json" ]; then
  if [ "$DRY" = 1 ]; then echo "  [dry-run] write $LG/config.json (lab_root=$HOME)"
  else python3 - "$SRC/ledger/config.json" "$LG/config.json" "$HOME" <<'PY'
import json, sys
d = json.load(open(sys.argv[1])); d["lab_root"] = sys.argv[3]; json.dump(d, open(sys.argv[2], "w"), indent=2)
PY
  fi; say "config $LG/config.json"; fi
if [ ! -e "$LG/FIELD.md" ]; then run cp -p "$SRC/ledger/FIELD.md" "$LG/FIELD.md"; say "field notes $LG/FIELD.md: replace the examples with your own"; fi
say "ledger scripts installed in $LG"

if [ -d "$HOME/shared_data" ]; then say "data store: $HOME/shared_data exists and was left as it is"
else run mkdir -p "$HOME"/shared_data/{raw,provider,external}; say "data store $HOME/shared_data (raw, provider, external)"; fi

# 3 agents and skills (user level; the scientist's project folders are not touched)
run mkdir -p "$CL/agents" "$CL/skills"
for f in "$SRC"/claude/agents/lab-*.md; do t="$CL/agents/$(basename "$f")"
  if [ -e "$t" ] && ! cmp -s "$f" "$t"; then backup "$t"; fi; run cp -p "$f" "$t"; done
for d in "$SRC"/claude/skills/*/; do n="$(basename "$d")"; t="$CL/skills/$n"
  if [ -e "$t/SKILL.md" ] && ! cmp -s "$d/SKILL.md" "$t/SKILL.md"; then backup "$t/SKILL.md"; fi
  run mkdir -p "$t"; run cp -p "$d/SKILL.md" "$t/SKILL.md"; done
say "agents: $(cd "$SRC/claude/agents" && ls | tr '\n' ' ')"
say "skills: $(cd "$SRC/claude/skills" && ls | tr '\n' ' ')"

# 4 CLAUDE.md block between markers (replaced on re-install, everything else kept)
backup "$CL/CLAUDE.md"
if [ "$DRY" = 1 ]; then echo "  [dry-run] insert KANDRA block into $CL/CLAUDE.md"; else
python3 - "$CL/CLAUDE.md" "$SRC/claude/CLAUDE-block.md" <<'PY'
import os, re, sys
p, block = os.path.realpath(sys.argv[1]), open(sys.argv[2], encoding="utf-8").read().strip()
old = open(p, encoding="utf-8").read() if os.path.exists(p) else ""
pat = re.compile(r"\n?<!-- KANDRA BEGIN -->.*?<!-- KANDRA END -->\n?", re.S)
base = pat.sub("\n", old).rstrip("\n")
new = (base + "\n\n" if base else "") + block + "\n"
tmp = p + ".lab-tmp"; open(tmp, "w", encoding="utf-8").write(new); os.replace(tmp, p)
PY
fi; say "CLAUDE.md block KANDRA in $CL/CLAUDE.md"

# 5 overview of what is in the register (empty after a first install)
if [ "$DRY" = 0 ]; then ( cd "$LG" && python3 ledger_check.py | tee -a INSTALL_LOG.md ); else echo "  [dry-run] ledger_check"; fi

# 6 test of the hooks with made-up events. When one answer is wrong, they are not switched on
if [ "$DRY" = 0 ]; then python3 "$SRC/tests/smoke_hooks.py" "$LG" "$HOME" | tee -a "$LG/INSTALL_LOG.md"; fi
# 7 hooks and allow rules
if [ "$HOOKS" = 1 ]; then run python3 "$LG/settings_merge.py" add; [ "$DRY" = 1 ] || say "hooks on"; else say "hooks left off"; fi

# 8 git (optional)
if command -v git >/dev/null && [ "$DRY" = 0 ]; then
  ( cd "$LG"; [ -d .git ] || git init -q; git config user.name "kandra"; git config user.email "ledger@localhost"
    printf 'state/\npi_prompts.csv\nbackup/\n*.log\n__pycache__/\n*.tmp\n' > .gitignore; git add -A; git commit -qm "kandra install $TS" || true )
  say "git snapshot in $LG"
elif [ "$DRY" = 0 ]; then say "git not used"; fi

echo "Done. Browse: $LG/FINDINGS.md   Turn hooks off: python3 $LG/hooks_off.py   Undo: bash $SRC/uninstall.sh"
