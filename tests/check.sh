#!/usr/bin/env bash
# @relation(R-QUA-2, scope=file)
# Quick checks of files and texts. Usage: tests/check.sh
cd "$(dirname "$0")/.." || exit 1; bad=0; out=$(mktemp); site=$(mktemp -d); trap 'rm -rf "$out" "$site"' EXIT
say() { if "${@:2}" > "$out" 2>&1; then echo "ok    $1"; else echo "WRONG $1"; cat "$out"; bad=1; fi; }
files() {        # also in a downloaded copy without git. No files at all is an error and not a success
  if [ -d .git ]; then f=$(git ls-files -co --exclude-standard "$@"); else f=$(for p in "${@:-*}"; do find . -name .git -prune -o -type f -name "$p" ! -name '*.pyc' -print; done | sed 's#^\./##'); fi
  [ -n "$f" ] || { echo "no files found for $*" >&2; kill $$; }; echo "$f"; }
readable() { files '*.sh' | while read -r f; do bash -n "$f" || exit 1; done && files '*.py' '*.json' '*.svg' | python3 -c '
import ast, json, sys, xml.dom.minidom
for f in sys.stdin.read().split():
    t = open(f, encoding="utf-8").read()
    ast.parse(t, f) if f.endswith(".py") else json.loads(t) if f.endswith(".json") else xml.dom.minidom.parseString(t)'; }
links() { files '*.md' | python3 -c '
import os, re, sys
bad = 0
for f in sys.stdin.read().split():
    t = re.sub(r"```.*?```", "", open(f, encoding="utf-8").read(), flags=re.S)
    for l in re.findall(r"\]\(<?([^)#:\s>]+)[^)]*\)", t) + re.findall(r"src(?:set)?=\"([^\":]+)\"", t):
        if not l.startswith(("../../", "http")) and not f.startswith(("claude", "ledger")) and not os.path.exists(os.path.join(os.path.dirname(f), l)):
            print(f"{f}: {l} does not exist"); bad = 1
sys.exit(bad)'; }
version() { v=$(sed -n 's/^version: //p' CITATION.cff); grep -m1 '^## ' CHANGELOG.md | grep -q "^## $v, " || { echo "CITATION.cff has $v, CHANGELOG.md another version"; return 1; }; }
prose() { ! grep -nE '—|–|;' README.md CHANGELOG.md SECURITY.md docs/*.md docs/requirements/*.sdoc docs/requirements/manual-checks.md; }
private() {      # personal paths and addresses. The words of the owner are in .git/info/private-words and are never published
  r=0; files | grep -v '^tests/check.sh$' | xargs grep -nIE '/home/[a-z]+/|/mnt/c/|[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+\.[a-z]{2,}\b|BEGIN [A-Z ]*PRIVATE KEY|gh[pousr]_[A-Za-z0-9]{20}|sk-ant-' && r=1
  w=.git/info/private-words; if [ -s "$w" ]; then files | xargs grep -nIiEf "$w" && r=1; files | grep -iEf "$w" && r=1; fi; return $r; }
say "scripts, JSON and pictures can be read" readable
say "links in the documentation" links
say "one version everywhere" version
say "no dashes and semicolons in the texts" prose
# @relation(R-QUA-2, scope=line)
say "no private paths, addresses or keys" private
# @relation(R-QUA-3, scope=line)
say "each requirement has code and a test" python3 tests/trace.py
# @relation(R-QUA-1, scope=line)
say "the main picture shows what the demo shows" python3 docs/img/make_main.py --check
say "the start page can be built" docs/site/build.sh "$site/page" --only-start-page
exit $bad
