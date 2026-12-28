#!/usr/bin/env python3
"""Build one human-readable HTML page from the project's Markdown documents.

The Markdown files stay the only source. This script converts them with pandoc,
renders each Mermaid diagram to SVG at build time, and writes
doc/html/index.html with the SVG inline. The page runs no scripts and opens
offline. Both outputs are git-ignored because they can be rebuilt at any time.

Diagram cache: each diagram is keyed by a hash of its normalized source
(surrounding whitespace, blank lines and %% comments removed) plus the Mermaid
version and configuration. An edit that leaves the normalized source unchanged
reuses doc/html/diagrams/<key>.svg; only changed diagrams are rendered again.
Cache files that no document uses any more are removed.

Usage (from the repository root):
    operator/build-docs.py [--out doc/html/index.html] [--rerender]

Requires pandoc 3.x and Google Chrome or Chromium on PATH (or set CHROME to the
binary). Rendering a new or changed diagram loads mermaid.js from
cdn.jsdelivr.net, so it needs network access; a build with every diagram cached
does not.
"""

import argparse
import datetime
import hashlib
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# (section id, source path relative to ROOT); order sets the page order.
DOCS = [
    ("readme", "README.md"),
    ("structure", "Structure.md"),
    ("progress", "doc/progress-report/progress-report.md"),
]

MERMAID_VERSION = "11.4.1"
MERMAID_URL = "https://cdn.jsdelivr.net/npm/mermaid@%s/dist/mermaid.min.js" % MERMAID_VERSION
# Arial matches the page text and has the same metrics as Liberation Sans, so label
# boxes measured on Linux at build time fit the text on Windows and macOS too.
DIAGRAM_FONT = 'Arial, "Liberation Sans", Helvetica, sans-serif'
MERMAID_CONFIG = {"startOnLoad": False, "theme": "neutral", "securityLevel": "strict",
                  "fontFamily": DIAGRAM_FONT, "themeVariables": {"fontFamily": DIAGRAM_FONT}}
CACHE_DIR = os.path.join(ROOT, "doc", "html", "diagrams")
CHROME_NAMES = ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")
RENDER_TIMEOUT = 180  # seconds for one Chrome run that renders every changed diagram

MERMAID_BLOCK = re.compile(r"^```mermaid[ \t]*\n(.*?)^```[ \t]*$", re.S | re.M)
HEADING = re.compile(r"^#{1,6}[ \t]+(.+?)[ \t#]*$", re.M)
SLOT = re.compile(r'<div data-diagram="([0-9a-f]+)"></div>')
RESULT = re.compile(r'<pre id="result">(.*?)</pre>', re.S)
HREF = re.compile(r'(href|src)="([^"]*)"')
H1 = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S)
H2 = re.compile(r'<h2 id="([^"]+)"[^>]*>(.*?)</h2>', re.S)
TABLE = re.compile(r"(<table.*?</table>)", re.S)
TAG = re.compile(r"<[^>]+>")


def normalize(source):
    """Drop formatting that cannot change the drawing: indentation, runs of
    spaces, blank lines and %% comments. %%{...}%% directives are kept."""
    lines = []
    for line in source.splitlines():
        line = re.sub(r"[ \t]+", " ", line.strip())
        if not line or (line.startswith("%%") and not line.startswith("%%{")):
            continue
        lines.append(line)
    return "\n".join(lines) + "\n"


def diagram_key(normalized):
    settings = json.dumps({"mermaid": MERMAID_VERSION, "config": MERMAID_CONFIG}, sort_keys=True)
    return hashlib.sha256((settings + "\n" + normalized).encode("utf-8")).hexdigest()[:16]


def extract_diagrams(text, diagrams):
    """Replace fenced Mermaid blocks with placeholders that pandoc passes through.

    Records each diagram in `diagrams` (key -> normalized source, label); the
    label is the nearest heading above the block.
    """

    def repl(match):
        normalized = normalize(match.group(1))
        key = diagram_key(normalized)
        headings = HEADING.findall(text, 0, match.start())
        label = headings[-1] if headings else "Diagram"
        diagrams.setdefault(key, (normalized, label))
        return '<div data-diagram="%s"></div>\n' % key

    return MERMAID_BLOCK.sub(repl, text)


def find_chrome():
    candidates = [os.environ["CHROME"]] if os.environ.get("CHROME") else CHROME_NAMES
    for name in candidates:
        path = shutil.which(name)
        if path:
            return path
    sys.exit("build-docs: no Chrome or Chromium found; set CHROME to the browser binary")


RENDER_PAGE = """<!doctype html>
<html><head><meta charset="utf-8"></head>
<body>
<pre id="result"></pre>
<script src="{url}"></script>
<script>
(async function () {{
  var jobs = {jobs}, out = {{}};
  if (!window.mermaid) {{
    out = {{fatal: "mermaid.js did not load from {url}"}};
  }} else {{
    mermaid.initialize({config});
    for (var i = 0; i < jobs.length; i++) {{
      try {{
        out[jobs[i].key] = {{svg: (await mermaid.render("dg-" + jobs[i].key, jobs[i].source)).svg}};
      }} catch (e) {{
        out[jobs[i].key] = {{error: String((e && e.message) || e)}};
      }}
    }}
  }}
  document.getElementById("result").textContent = JSON.stringify(out);
}})();
</script>
</body></html>
"""


def render_svgs(jobs):
    """Render {key: normalized source} in one headless Chrome run; return {key: svg}."""
    payload = json.dumps([{"key": k, "source": s} for k, s in jobs.items()]).replace("</", "<\\/")
    with tempfile.TemporaryDirectory(prefix="build-docs-") as tmp:
        page = os.path.join(tmp, "render.html")
        with open(page, "w", encoding="utf-8") as handle:
            handle.write(RENDER_PAGE.format(url=MERMAID_URL, jobs=payload, config=json.dumps(MERMAID_CONFIG)))
        result = subprocess.run(
            [find_chrome(), "--headless=new", "--disable-gpu", "--password-store=basic", "--user-data-dir=" + os.path.join(tmp, "profile"),
             "--virtual-time-budget=30000", "--dump-dom", "file://" + page],
            capture_output=True, text=True, timeout=RENDER_TIMEOUT,
        )
    match = RESULT.search(result.stdout)
    if not match or not match.group(1).strip():
        sys.exit("build-docs: Chrome returned no diagrams (exit %d)\n%s" % (result.returncode, result.stderr[-2000:]))
    out = json.loads(html.unescape(match.group(1)))
    if "fatal" in out:
        sys.exit("build-docs: " + out["fatal"])
    errors = ["%s: %s" % (key, out.get(key, {}).get("error", "no result")) for key in jobs
              if not out.get(key, {}).get("svg", "").startswith("<svg")]
    if errors:
        sys.exit("build-docs: Mermaid could not render these diagrams:\n  " + "\n  ".join(errors))
    return {key: out[key]["svg"] for key in jobs}


def prepare_diagrams(diagrams, rerender):
    """Return {key: svg}, rendering only diagrams that are missing from the cache."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    cached, jobs = {}, {}
    for key, (normalized, _) in diagrams.items():
        path = os.path.join(CACHE_DIR, key + ".svg")
        if not rerender and os.path.exists(path):
            with open(path, encoding="utf-8") as handle:
                cached[key] = handle.read()
        else:
            jobs[key] = normalized
    rendered = render_svgs(jobs) if jobs else {}
    for key, svg in rendered.items():
        with open(os.path.join(CACHE_DIR, key + ".svg"), "w", encoding="utf-8") as handle:
            handle.write(svg)
    removed = 0
    for name in os.listdir(CACHE_DIR):
        if name.endswith(".svg") and name[:-4] not in diagrams:
            os.remove(os.path.join(CACHE_DIR, name))
            removed += 1
    print("Diagrams: %d total, %d rendered, %d reused from cache, %d unused removed"
          % (len(diagrams), len(rendered), len(cached), removed))
    return dict(cached, **rendered)


def insert_diagrams(fragment, diagrams, svgs):
    def repl(match):
        key = match.group(1)
        label = html.escape(plain(diagrams[key][1]))
        return '<figure class="diagram" role="img" aria-label="Diagram: %s">%s</figure>' % (label, svgs[key])

    return SLOT.sub(repl, fragment)


def convert(text, prefix):
    result = subprocess.run(
        ["pandoc", "-f", "gfm", "-t", "html", "--id-prefix=" + prefix + "-"],
        input=text, capture_output=True, text=True, check=True,
    )
    return result.stdout


def rewrite_links(fragment, source, prefix, out_dir, doc_ids):
    """Point links at sections of this page when possible, else at repository files."""
    source_dir = os.path.dirname(source)

    def repl(match):
        attr, target = match.group(1), match.group(2)
        if re.match(r"^[a-z][a-z0-9+.-]*:", target) or target.startswith("//"):
            return match.group(0)
        if target.startswith("#"):
            anchor = target[1:]
            if not anchor.startswith(prefix + "-"):
                anchor = prefix + "-" + anchor
            return '%s="#%s"' % (attr, anchor)
        path, _, fragment_id = target.partition("#")
        repo_path = os.path.normpath(os.path.join(source_dir, path))
        if repo_path in doc_ids:
            other = doc_ids[repo_path]
            anchor = other + "-" + fragment_id if fragment_id else other
            return '%s="#%s"' % (attr, anchor)
        relative = os.path.relpath(os.path.join(ROOT, repo_path), out_dir)
        if fragment_id:
            relative += "#" + fragment_id
        return '%s="%s"' % (attr, html.escape(relative.replace(os.sep, "/")))

    fragment = HREF.sub(repl, fragment)
    return TABLE.sub(r'<div class="table-wrap">\1</div>', fragment)


def plain(markup):
    return html.unescape(TAG.sub("", markup)).strip()


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>NoteGenius Agentic TDD</title>
<style>
:root {{
  --bg: #F7F6F2; --panel: #FDFCF9; --ink: #14213D; --soft: #3D4A5C;
  --line: #D9D6CC; --accent: #1F5FBF; --code: #EDF0F5; --stripe: #F1EFE9;
}}
@media (prefers-color-scheme: dark) {{
  :root:not([data-theme="light"]) {{
    --bg: #11161F; --panel: #171E2A; --ink: #E6EAF2; --soft: #AEB8C8;
    --line: #2C3546; --accent: #8DB4F5; --code: #1F2735; --stripe: #1B2230;
  }}
}}
:root[data-theme="dark"] {{
  --bg: #11161F; --panel: #171E2A; --ink: #E6EAF2; --soft: #AEB8C8;
  --line: #2C3546; --accent: #8DB4F5; --code: #1F2735; --stripe: #1B2230;
}}
* {{ box-sizing: border-box; }}
body {{
  margin: 0; background: var(--bg); color: var(--ink);
  font: 16px/1.6 Arial, "Microsoft JhengHei", "PingFang TC", sans-serif;
}}
.layout {{ display: flex; max-width: 1280px; margin: 0 auto; }}
nav {{
  position: sticky; top: 0; align-self: flex-start; width: 260px; flex-shrink: 0;
  max-height: 100vh; overflow-y: auto; padding: 24px 16px; border-right: 1px solid var(--line);
}}
nav .doc {{ display: block; margin: 16px 0 6px; font-weight: 700; color: var(--ink); text-decoration: none; }}
nav .doc:first-child {{ margin-top: 0; }}
nav .sub {{ display: block; padding: 2px 0 2px 12px; font-size: 14px; color: var(--soft); text-decoration: none; }}
nav a:hover {{ color: var(--accent); }}
main {{ flex: 1; min-width: 0; padding: 24px 40px 64px; }}
section.doc {{
  background: var(--panel); border: 1px solid var(--line); border-radius: 12px;
  padding: 8px 32px 24px; margin-bottom: 32px;
}}
h1 {{ font-size: 30px; line-height: 1.25; }}
h2 {{ font-size: 23px; margin-top: 36px; padding-top: 8px; border-top: 1px solid var(--line); }}
h3 {{ font-size: 18px; margin-top: 28px; }}
a {{ color: var(--accent); }}
code, pre {{ font-family: Consolas, "Courier New", monospace; font-size: 14px; }}
code {{ background: var(--code); padding: 1px 5px; border-radius: 4px; }}
pre {{ background: var(--code); padding: 12px 16px; border-radius: 8px; overflow-x: auto; }}
pre code {{ background: none; padding: 0; }}
figure.diagram {{
  margin: 16px 0; padding: 16px; background: #FFFFFF; border: 1px solid var(--line);
  border-radius: 8px; overflow-x: auto; text-align: center;
}}
figure.diagram svg {{ max-width: 100%; height: auto; }}
.table-wrap {{ overflow-x: auto; margin: 16px 0; }}
table {{ border-collapse: collapse; width: 100%; font-size: 15px; }}
th, td {{ border: 1px solid var(--line); padding: 6px 10px; text-align: left; vertical-align: top; }}
th {{ background: var(--stripe); }}
footer {{ font-size: 14px; color: var(--soft); }}
@media (max-width: 860px) {{
  .layout {{ display: block; }}
  nav {{ position: static; width: auto; max-height: none; border-right: none; border-bottom: 1px solid var(--line); }}
  main {{ padding: 16px; }}
  section.doc {{ padding: 4px 16px 16px; }}
}}
</style>
</head>
<body>
<div class="layout">
<nav>
{nav}
</nav>
<main>
{sections}
<footer>Generated on {date} by <code>operator/build-docs.py</code> from {sources}. Edit the Markdown files, then run the script again; do not edit this page.</footer>
</main>
</div>
</body>
</html>
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", default="doc/html/index.html", help="output path relative to the repository root")
    parser.add_argument("--rerender", action="store_true", help="render every diagram again, ignoring the cache")
    args = parser.parse_args()

    out_path = os.path.join(ROOT, args.out)
    out_dir = os.path.dirname(out_path)
    doc_ids = {os.path.normpath(path): prefix for prefix, path in DOCS}

    diagrams, texts = {}, {}
    for prefix, path in DOCS:
        with open(os.path.join(ROOT, path), encoding="utf-8") as handle:
            texts[prefix] = extract_diagrams(handle.read(), diagrams)
    svgs = prepare_diagrams(diagrams, args.rerender)

    nav, sections = [], []
    for prefix, path in DOCS:
        fragment = rewrite_links(convert(texts[prefix], prefix), path, prefix, out_dir, doc_ids)
        fragment = insert_diagrams(fragment, diagrams, svgs)
        title_match = H1.search(fragment)
        title = plain(title_match.group(1)) if title_match else path
        nav.append('<a class="doc" href="#%s">%s</a>' % (prefix, html.escape(title)))
        for anchor, heading in H2.findall(fragment):
            nav.append('<a class="sub" href="#%s">%s</a>' % (anchor, html.escape(plain(heading))))
        sections.append('<section class="doc" id="%s">\n%s</section>' % (prefix, fragment))

    page = PAGE.format(
        nav="\n".join(nav),
        sections="\n".join(sections),
        date=datetime.date.today().isoformat(),
        sources=", ".join("<code>%s</code>" % path for _, path in DOCS),
    )
    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as handle:
        handle.write(page)
    print("Wrote %s (%d documents)" % (os.path.relpath(out_path, ROOT), len(DOCS)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
