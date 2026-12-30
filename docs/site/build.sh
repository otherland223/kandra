#!/usr/bin/env bash
# The start page, and the requirements in the folder requirements. Usage: docs/site/build.sh FOLDER [--only-start-page]   (needs uv for the requirements)
set -euo pipefail
cd "$(dirname "$0")/../.."; out=$(realpath -m "$1")
[ -e "$out" ] && [ -n "$(ls -A "$out")" ] && { echo "$out is not empty"; exit 1; }
[ "${2:-}" = --only-start-page ] || docs/requirements/render.sh "$out/requirements"
mkdir -p "$out/img"; cp docs/site/index.html "$out/"; cp docs/img/*.svg docs/img/*.png "$out/img/"
for l in $(grep -oE '(src|srcset|href)="[^"#:]+"' "$out/index.html" | cut -d'"' -f2 | { [ "${2:-}" = --only-start-page ] && grep -v '^requirements/' || cat; }) img/share.png; do      # every file that it points to exists
  [ -e "$out/$l" ] || { echo "docs/site/index.html: $l does not exist"; exit 1; }
done
echo "$out/index.html"
