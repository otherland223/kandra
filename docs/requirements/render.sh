#!/usr/bin/env bash
# The requirements and the architecture as web pages, with links to tests and code. Usage: docs/requirements/render.sh FOLDER   (needs uv)
set -euo pipefail
cd "$(dirname "$0")/../.."; out=$(realpath -m "$1"); [ -e "$out" ] && [ -n "$(ls -A "$out")" ] && { echo "$out is not empty"; exit 1; }
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT; docs="$tmp/kandra/docs/requirements"
git ls-files -z --cached --others --exclude-standard | tar --null -T - -c | tar -x -C "$tmp/" --one-top-level=kandra
python3 tests/trace.py links "$docs"
sed -i "s/^VERSION: .*/VERSION: $(sed -n 's/^version: //p' CITATION.cff)/" "$docs"/*.sdoc
mkdir "$docs/_assets"; cp docs/img/architecture.svg "$docs/_assets/"
cp docs/requirements/strictdoc_config.py "$tmp/kandra/"
(cd "$tmp/kandra" && uvx -q strictdoc@0.33.1 export . --formats=html --output-dir "$tmp/out" > "$tmp/log" 2>&1) || { cat "$tmp/log"; exit 1; }
! grep -iE "^(warning|error)" "$tmp/log" || exit 1
cat docs/requirements/style.css >> "$tmp/out/html/_static/node_content.css"
mkdir -p "$tmp/out/html/kandra/docs/requirements/_assets"; cp docs/img/architecture.svg "$tmp/out/html/kandra/docs/requirements/_assets/"
python3 - "$tmp/out/html" <<'E'
import pathlib, re, sys
out = pathlib.Path(sys.argv[1]); here = "kandra/docs/requirements/"
index = out / "index.html"; t = index.read_text(encoding="utf-8"); mark = '<div class="main">'
if t.count(mark) != 1:
    sys.exit("index.html of StrictDoc has changed: the introduction has no place")
index.write_text(t.replace(mark, mark + f"""<div style="max-width:46rem;margin:0 auto 2rem;line-height:1.6">
<p><a href="../index.html">Back to the start page</a></p>
<h1 style="font-size:1.5rem">What kandra promises, and how it is built</h1>
<ol><li><a href="{here}requirements.sdoc.html">Requirements</a>: what it shall do, each with links to its code and tests. Start here.</li>
<li><a href="{here}architecture.sdoc.html">Architecture</a>: the parts, how they work together, and why it was built so.</li>
<li><a href="{here}TESTS.md.html">Tests</a>: one table from each requirement to its tests.</li>
<li><a href="{here}manual-checks.md.html">Checks by hand</a>: what no test can prove, with the failed ones.</li></ol></div>"""), encoding="utf-8")
page = out / here / "architecture.sdoc.html"; t = page.read_text(encoding="utf-8")
t, n = re.subn(r'<object data="([^"]+)"[^>]*>([^<]*)</object>', r'<img src="\1" alt="\2" style="width:100%">', t)      # a picture and not a frame
if n != 1:
    sys.exit("the picture of the architecture is missing")
page.write_text(t, encoding="utf-8")
for page in (out / here).glob("*.md*.html"):      # files that are not on the web page are on GitHub
    t = page.read_text(encoding="utf-8")
    t = re.sub(r'href="\.\./\.\./(?!\.\.)(?!_static)([\w./-]+)"', r'href="https://github.com/otherland223/kandra/blob/main/\1"', t)
    t = re.sub(r'href="\.\./([\w/-]+\.md)"', r'href="https://github.com/otherland223/kandra/blob/main/docs/\1"', t)
    t = re.sub(r'href="([\w-]+\.(?:sdoc|md))"', r'href="\1.html"', t)
    page.write_text(t, encoding="utf-8")
mark = re.compile(r"@relation\((R-[A-Z]+-\d+(?:, R-[A-Z]+-\d+)*), scope=(?!range_end)\w+\)")      # every marker in the code is a link on the page
code = out.parents[1] / "kandra"
want = sorted((str(f.relative_to(code)), r) for f in code.rglob("*") if f.suffix in (".py", ".sh", ".md") and "docs/requirements" not in str(f.relative_to(code)) or f.name == "render.sh" for m in mark.finditer(f.read_text(encoding="utf-8")) for r in m[1].split(", "))
have = sorted(re.findall(r'_source_files/([^"#]+)\.html#(R-[A-Z]+-\d+)#', "\n".join(sorted(set(re.findall(r'href="[^"]*_source_files[^"]*"', (out / here / "requirements.sdoc.html").read_text(encoding="utf-8")))))))
if want != have or not want:
    sys.exit(f"{len(want)} markers in the code, but {len(have)} links on the page: {sorted(set(want) ^ set(have))[:10]}")
print(f"{len(have)} markers in the code are links on the page")
missing = {f"{p.relative_to(out)}: {l}" for p in out.rglob("*.html") if "_source_files" not in p.parts for l in re.findall(r'(?:href|src)="([^"#:?]+)["#?]', p.read_text(encoding="utf-8")) if not (p.parent / l).exists() and l != "../index.html"}
if missing:
    sys.exit("links that lead nowhere:\n" + "\n".join(sorted(missing)[:20]))
E
rm -rf "$tmp"/out/html/_static/{mathjax,mermaid,plantuml,nestor}      # not used here
mkdir -p "$out"; cp -r "$tmp/out/html/." "$out/"
echo "$out/index.html"
