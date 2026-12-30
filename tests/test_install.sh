#!/usr/bin/env bash
# Install, reinstall and uninstall in an invented home folder. Nothing outside a temporary folder is touched.
set -uo pipefail
SYS="$(cd "$(dirname "$0")/.." && pwd)"; W="$(mktemp -d)"; trap 'rm -rf "$W"' EXIT
export HOME="$W/home" LANG=C.UTF-8; unset CLAUDE_CONFIG_DIR LEDGER_DIR LEDGER_HOME_ROOT
C="$HOME/.claude"; L="$HOME/ledger"; mkdir -p "$C" "$HOME"/plants_{light,water}/{data,findings,analysis}
echo 'pot,area' > "$HOME/plants_light/data/raw.csv"; echo note > "$HOME/plants_light/findings/note.md"
# settings of the user with their own keys, one hook and one allow rule: all of it must survive
cat > "$C/settings.json" <<'J'
{"model": "opus", "cleanupPeriodDays": 3650, "permissions": {"allow": ["Bash(ls:*)"]},
 "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo own-hook"}]}]}}
J
printf '# own notes\nkeep me\n' > "$C/CLAUDE.md"; cp -a "$C" "$W/claude.before"; cp -a "$HOME" "$W/home.before"
fail=0; check() { if eval "$2"; then echo "ok   $1"; else echo "FAIL $1"; fail=1; fi; }
bash "$SYS/install.sh" --dry-run > "$W/dry.log" 2>&1
check "dry run changes nothing" "diff -r '$W/home.before' '$HOME' > /dev/null"  # R-SET-1
bash "$SYS/install.sh" > "$W/install.log" 2>&1; rc=$?
check "install ends with exit code 0" "[ $rc = 0 ]"  # R-SET-1
check "hook smoke test: every case ok" "grep -qE 'hook smoke test: ([0-9]+)/\1 ok' '$W/install.log'"  # R-SET-1
check "project folders unchanged" "diff -r --exclude=.claude --exclude=ledger --exclude=shared_data '$W/home.before' '$HOME' > /dev/null"  # R-SET-2
check "settings of the user kept" "python3 -c \"import json; d = json.load(open('$C/settings.json')); assert d['model'] == 'opus' and d['cleanupPeriodDays'] == 3650 and 'Bash(ls:*)' in d['permissions']['allow'] and 'own-hook' in str(d['hooks']['Stop']) and 'PreToolUse' in d['hooks']\""  # R-SET-2
check "CLAUDE.md text kept, one block added" "grep -q 'keep me' '$C/CLAUDE.md' && [ \$(grep -c 'KANDRA BEGIN' '$C/CLAUDE.md') = 1 ]"  # R-SET-2
check "data store made" "[ -d '$HOME/shared_data/raw' ] && [ -d '$HOME/shared_data/provider' ] && [ -d '$HOME/shared_data/external' ]"  # R-DATA-1
check "6 agents, 3 skills" "[ \$(ls '$C/agents' | grep -c '^lab-') = 6 ] && [ \$(ls '$C/skills' | wc -l) = 3 ]"  # R-AI-5
echo "own field" > "$L/FIELD.md"; (cd "$HOME/plants_light" && python3 "$L/ledger_add.py" decision --quote "bench 2 is out" --effect excluded > /dev/null)
cp "$C/settings.json" "$W/s1"; cp "$C/CLAUDE.md" "$W/c1"; cp "$L/decisions.csv" "$W/d1"
bash "$SYS/install.sh" > "$W/install2.log" 2>&1
check "second install changes nothing of the user" "cmp -s '$W/s1' '$C/settings.json' && cmp -s '$W/c1' '$C/CLAUDE.md' && cmp -s '$W/d1' '$L/decisions.csv' && grep -qx 'own field' '$L/FIELD.md'"  # R-SET-2
bash "$SYS/uninstall.sh" --help > /dev/null 2>&1
check "unknown option of uninstall changes nothing" "[ -e '$C/agents/lab-critic.md' ]"  # R-SET-3
mv "$L" "$W/away"
# R-SES-4: hooks do nothing when the ledger is gone
check "hooks do nothing when the ledger is gone" "python3 -c \"
import json, subprocess
for ev in json.load(open('$C/settings.json'))['hooks'].values():
    for h in (h for e in ev for h in e['hooks']): assert subprocess.run(h['command'], shell=True, input='{}', text=True).returncode == 0, h
\""
mv "$W/away" "$L"
bash "$SYS/uninstall.sh" > "$W/uninstall.log" 2>&1
check "uninstall: ~/.claude as before, byte for byte" "diff -r '$W/claude.before' '$C' > /dev/null"  # R-SET-3
check "uninstall keeps the register" "[ -s '$L/decisions.csv' ] && [ -d '$L/backup' ]"  # R-SET-3
mkdir -p "$W/dot"; mv "$C/settings.json" "$C/CLAUDE.md" "$W/dot/"; ln -s "$W/dot/settings.json" "$W/dot/CLAUDE.md" "$C/"
bash "$SYS/install.sh" > /dev/null 2>&1; bash "$SYS/uninstall.sh" > /dev/null 2>&1
check "links to a dotfiles folder stay links" "[ -L '$C/settings.json' ] && [ -L '$C/CLAUDE.md' ] && grep -q 'keep me' '$W/dot/CLAUDE.md'"  # R-SET-2
bash "$SYS/install.sh" > /dev/null 2>&1; rm -rf "$L"; : > "$W/dot/CLAUDE.md"; bash "$SYS/install.sh" > /dev/null 2>&1; rm -rf "$L"; bash "$SYS/uninstall.sh" > /dev/null 2>&1
check "uninstall after ~/ledger was deleted: no hooks, no dead link" "! grep -q ledger '$C/settings.json' && [ -e '$C/CLAUDE.md' ] && [ ! -e '$L' ]"  # R-SET-3
mkdir -p "$W/a home"; HOME="$W/a home" bash "$SYS/install.sh" > /dev/null 2>&1; rc=$?
check "a home folder with a space is refused before a change" "[ $rc != 0 ] && [ -z \"\$(ls -A '$W/a home')\" ]"  # R-SET-1
echo '{"disableAllHooks": true}' > "$W/dot/settings.json"; rm -rf "$HOME/fresh"; mkdir "$HOME/fresh"; cp -r "$W/dot" "$HOME/fresh/.claude"
HOME="$HOME/fresh" bash "$SYS/install.sh" > /dev/null 2>&1
check "with hooks disabled nothing is installed" "[ ! -e '$HOME/fresh/ledger' ] && [ ! -e '$HOME/fresh/.claude/agents' ]"  # R-SET-1
[ $fail = 0 ] || tail -30 "$W/install.log"
exit $fail
