"""Build the static study site (GitHub Pages) from docs/.

    python tools/site/build.py [out_dir]      (default: _site)

Pages:
  index.html            Home: the index of arcs (from docs/scenes.md)
  arc-N.html            One tab per arc: its scenes, linking to finished studies
  scenes/NN-*.html      Each scene study (docs/scenes/NN-*.md), plus any NN-*.html breakdown
  dating.html           docs/dating.md
  source/<path>.html    Line-numbered copies of archive/data files the studies link to,
                        so links like archive/...txt#L531 land on the cited line.
Needs the `markdown` package.
"""
import html, posixpath, re, shutil, sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"
REPO_URL = "https://github.com/foleyautomated/the-book-of-luke"

SHORT = {1: "Birth", 2: "Preparation", 3: "Galilee", 4: "Journey", 5: "Jerusalem", 6: "Passion", 7: "Resurrection"}

# ---------- parse docs/scenes.md ----------

def parse_scenes():
    text = (ROOT / "docs/scenes.md").read_text(encoding="utf-8")
    intro = text.split("\n## ", 1)[0]
    arcs, patterns = [], ""
    for block in text.split("\n## ")[1:]:
        head, _, body = block.partition("\n")
        m = re.match(r"Arc (\d+): (.+?) \((.+)\)", head)
        if not m:
            if head.startswith("Patterns"):
                patterns = body.strip().strip("-").strip()
            continue
        desc = body.strip().split("\n\n")[0] if not body.strip().startswith("|") else ""
        scenes = []
        for line in body.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 6 and cells[0].isdigit():
                scenes.append(dict(n=int(cells[0]), verses=cells[1], title=cells[2], setting=cells[3], ot=cells[4], hooks=cells[5]))
        arcs.append(dict(n=int(m[1]), name=m[2], range=m[3], desc=desc, scenes=scenes))
    intro_p = intro.split("\n\n")[1]
    return intro_p, arcs, patterns


def studies():
    found = {}
    for p in sorted((ROOT / "docs/scenes").glob("[0-9][0-9]-*.md")):
        found[int(p.name[:2])] = p
    return found

# ---------- markdown + links ----------

MD = lambda: markdown.Markdown(extensions=["tables", "sane_lists", "attr_list"])

def inline(s):
    out = MD().convert(s)
    return re.sub(r"^<p>(.*)</p>$", r"\1", out, flags=re.S)

SOURCES = {}   # repo path -> True, collected while rewriting links

def page_for(repo_path):
    """Site path for a repo file, or None to link to GitHub."""
    if repo_path == "docs/scenes.md" or repo_path.rstrip("/") == "docs/scenes":
        return "index.html"
    if repo_path == "docs/dating.md":
        return "dating.html"
    m = re.match(r"docs/scenes/(\d\d-[^/]+)\.(md|html)$", repo_path)
    if m:
        return f"scenes/{m[1]}.html" if m[2] == "md" else f"scenes/{m[1]}-breakdown.html"
    if (ROOT / repo_path).is_file() and repo_path.split("/")[0] in ("archive", "data", "docs"):
        SOURCES[repo_path] = True
        return f"source/{repo_path}.html"
    return None


def rewrite_links(html_text, src_dir, out_dir):
    """Rewrite relative href="..." written for the repo (from src_dir) into site links (from out_dir)."""
    def fix(m):
        href = html.unescape(m[1])
        if re.match(r"[a-z]+:|#|mailto:", href) or "${" in href:
            return m[0]
        path, _, frag = href.partition("#")
        repo_path = posixpath.normpath(posixpath.join(src_dir, path))
        target = page_for(repo_path)
        if target is None:
            new = f"{REPO_URL}/blob/main/{repo_path}" + (f"#{frag}" if frag else "")
        else:
            new = posixpath.relpath(target, out_dir) + (f"#{frag}" if frag else "")
        return f'href="{html.escape(new)}"'
    return re.sub(r'href="([^"]+)"', fix, html_text)

# ---------- layout ----------

CSS = """
:root{--ink:#1f1a24;--mute:#6b6475;--line:#e6e1ea;--bg:#fbfaf8;--card:#fff;--plum:#4b1d4f;--red:#c2410c;--soft:#f4eef5}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.6 "EB Garamond",Georgia,serif}
a{color:var(--plum)} a:hover{color:var(--red)}
header.top{background:var(--plum);color:#fff}
header.top .wrap{display:flex;align-items:baseline;gap:18px;flex-wrap:wrap;padding-top:14px;padding-bottom:0}
.brand{font-size:22px;font-weight:600;color:#fff;text-decoration:none;margin-right:auto}
nav.tabs{display:flex;gap:2px;flex-wrap:wrap;font:500 14px/1 Inter,system-ui,sans-serif;width:100%;margin-top:10px}
nav.tabs a{color:#e9dcea;text-decoration:none;padding:10px 12px;border-radius:8px 8px 0 0}
nav.tabs a:hover{background:rgba(255,255,255,.1);color:#fff}
nav.tabs a.on{background:var(--bg);color:var(--plum)}
.wrap{max-width:1040px;margin:0 auto;padding:24px 20px}
h1{font-size:40px;line-height:1.15;margin:.2em 0 .3em;color:var(--plum)}
h2{font-size:28px;margin:1.6em 0 .4em;color:var(--plum)} h3{font-size:21px;margin:1.3em 0 .3em}
.lede{font-size:19px;color:#3d3546;max-width:760px}
.meta,.crumb{font:14px/1.4 Inter,system-ui,sans-serif;color:var(--mute)}
.crumb a{color:var(--mute)}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(300px,1fr));gap:16px;margin-top:18px}
.card{display:block;background:var(--card);border:1px solid var(--line);border-radius:12px;padding:18px 20px;text-decoration:none;color:inherit;transition:border-color .15s,transform .15s}
a.card:hover{border-color:var(--plum);transform:translateY(-2px);color:inherit}
.card .k{font:600 12px/1 Inter,system-ui,sans-serif;letter-spacing:.08em;text-transform:uppercase;color:var(--red)}
.card h3{margin:.35em 0 .2em;color:var(--plum)} .card p{margin:.3em 0}
.bar{height:6px;background:var(--soft);border-radius:3px;margin-top:10px;overflow:hidden}.bar i{display:block;height:100%;background:var(--red)}
table{border-collapse:collapse;width:100%;font-size:15.5px;background:var(--card)}
th,td{border:1px solid var(--line);padding:7px 10px;vertical-align:top;text-align:left}
th{background:var(--soft);font:600 13px/1.3 Inter,system-ui,sans-serif;color:#4a4252}
.scroll{overflow-x:auto}
.done{display:inline-block;font:600 11px/1 Inter,system-ui,sans-serif;background:var(--plum);color:#fff;border-radius:99px;padding:4px 8px;margin-left:6px;vertical-align:2px}
.study blockquote{margin:1em 0;padding:.4em 1.1em;border-left:4px solid var(--plum);background:var(--soft);border-radius:0 8px 8px 0}
.study hr{border:0;border-top:1px solid var(--line);margin:2em 0}
.study code{font-size:.85em;background:var(--soft);padding:1px 4px;border-radius:4px}
.pager{display:flex;justify-content:space-between;gap:12px;margin:40px 0 10px;font:15px Inter,system-ui,sans-serif}
.note{background:#fff7ed;border:1px solid #fed7aa;border-radius:10px;padding:10px 14px;font:15px/1.5 Inter,system-ui,sans-serif}
footer{border-top:1px solid var(--line);margin-top:40px}
footer .wrap{font:13px/1.5 Inter,system-ui,sans-serif;color:var(--mute)}
/* source viewer */
.src{font:13px/1.55 ui-monospace,Consolas,monospace;background:#fff;border:1px solid var(--line);border-radius:10px;padding:8px 0;white-space:pre-wrap;word-break:break-word}
.src div{padding:0 12px 0 70px;text-indent:-58px;min-height:1.55em}
.src div a{display:inline-block;width:50px;text-indent:0;text-align:right;margin-right:8px;color:#b3abbb;text-decoration:none;user-select:none}
.src div.hl,.src div:target{background:#fff1c2}
@media (max-width:640px){h1{font-size:30px}.wrap{padding:18px 14px}}
"""

FONTS = '<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,600;1,400&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">'


def layout(title, body, out_path, active=None):
    up = posixpath.relpath(".", posixpath.dirname(out_path) or ".")
    pre = "" if up == "." else up + "/"
    tabs = [f'<a href="{pre}index.html"{" class=on" if active == "home" else ""}>Home</a>']
    for a in ARCS:
        on = " class=on" if active == a["n"] else ""
        tabs.append(f'<a href="{pre}arc-{a["n"]}.html"{on} title="Arc {a["n"]}: {html.escape(a["name"])}">Arc {a["n"]} · {SHORT.get(a["n"], "")}</a>')
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)} · The Book of Luke</title>{FONTS}<link rel="stylesheet" href="{pre}site.css"></head>
<body><header class="top"><div class="wrap"><a class="brand" href="{pre}index.html">The Book of Luke</a><span class="meta" style="color:#d9c6db">A scene-by-scene study</span>
<nav class="tabs" aria-label="Arcs">{''.join(tabs)}</nav></div></header>
<main class="wrap">{body}</main>
<footer><div class="wrap">Bible text: World English Bible and King James Version (public domain). Commentary quotations come from public-domain works in the project archive. Built from <a href="{REPO_URL}">the project repository</a>.</div></footer>
</body></html>"""


def write(rel, text):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")

# ---------- pages ----------

def scene_link(s, pre=""):
    st = STUDIES.get(s["n"])
    if st:
        return f'<a href="{pre}scenes/{st.stem}.html">{html.escape(s["title"])}</a><span class="done">Study</span>'
    return html.escape(s["title"])


def build_home(intro, patterns):
    total = sum(len(a["scenes"]) for a in ARCS)
    cards = []
    for a in ARCS:
        n = len(a["scenes"]); d = sum(1 for s in a["scenes"] if s["n"] in STUDIES)
        first, last = a["scenes"][0]["n"], a["scenes"][-1]["n"]
        cards.append(f"""<a class="card" href="arc-{a['n']}.html"><span class="k">Arc {a['n']} · Luke {html.escape(a['range'])}</span>
<h3>{html.escape(a['name'])}</h3><p>{inline(a['desc']) if a['desc'] else ''}</p>
<p class="meta">Scenes {first}–{last} · {n} scenes · {d} studied</p><div class="bar"><i style="width:{100*d/n:.0f}%"></i></div></a>""")
    done = [f'<li><a href="scenes/{p.stem}.html">Scene {n}: {html.escape(next(s["title"] for a in ARCS for s in a["scenes"] if s["n"] == n))}</a></li>' for n, p in STUDIES.items()]
    body = f"""<h1>The Gospel of Luke, scene by scene</h1>
<p class="lede">{inline(intro)}</p>
<p class="meta">{total} scenes in {len(ARCS)} arcs · {len(STUDIES)} scene studies written so far · <a href="dating.html">Dating framework</a></p>
<h2>The arcs</h2><div class="cards">{''.join(cards)}</div>
<h2>Scene studies</h2><ul>{''.join(done)}</ul>
<h2>Patterns worth building on</h2><div class="study">{rewrite_links(MD().convert('- ' + patterns), 'docs', '.')}</div>"""
    write("index.html", layout("Home", body, "index.html", "home"))


def build_arc(a):
    rows = "".join(f"<tr><td>{s['n']}</td><td>{html.escape(s['verses'])}</td><td>{scene_link(s)}</td><td>{inline(s['setting'])}</td><td>{inline(s['ot'])}</td><td>{inline(s['hooks'])}</td></tr>" for s in a["scenes"])
    i = [x["n"] for x in ARCS].index(a["n"])
    prev = f'<a href="arc-{ARCS[i-1]["n"]}.html">← Arc {ARCS[i-1]["n"]}: {html.escape(ARCS[i-1]["name"])}</a>' if i else "<span></span>"
    nxt = f'<a href="arc-{ARCS[i+1]["n"]}.html">Arc {ARCS[i+1]["n"]}: {html.escape(ARCS[i+1]["name"])} →</a>' if i + 1 < len(ARCS) else "<span></span>"
    body = f"""<p class="crumb"><a href="index.html">Home</a> › Arc {a['n']}</p>
<h1>Arc {a['n']}: {html.escape(a['name'])}</h1><p class="meta">Luke {html.escape(a['range'])} · {len(a['scenes'])} scenes</p>
{'<p class="lede">' + inline(a['desc']) + '</p>' if a['desc'] else ''}
<p class="meta"><b>Bold</b> Old Testament callbacks are direct quotations or stated fulfillments; plain ones are strong allusions. Scenes marked <span class="done">Study</span> have a full write-up.</p>
<div class="scroll"><table><thead><tr><th>#</th><th>Verses</th><th>Scene</th><th>Setting</th><th>OT callbacks</th><th>Context hooks</th></tr></thead><tbody>{rows}</tbody></table></div>
<div class="pager">{prev}{nxt}</div>"""
    write(f"arc-{a['n']}.html", layout(f"Arc {a['n']}: {a['name']}", body, f"arc-{a['n']}.html", a["n"]))


def build_study(n, path):
    arc = next(a for a in ARCS if any(s["n"] == n for s in a["scenes"]))
    out = f"scenes/{path.stem}.html"
    md = path.read_text(encoding="utf-8")
    title = md.splitlines()[0].lstrip("# ").strip()
    content = rewrite_links(MD().convert(md), "docs/scenes", "scenes")
    extra = ""
    breakdown = path.with_suffix(".html")
    if breakdown.exists():
        # The breakdown links to archive files when opened from the repo (file:) and to public copies
        # online otherwise. On the site, send it to our own line-numbered source pages instead.
        page = breakdown.read_text(encoding="utf-8")
        page = page.replace('const LOCAL = location.protocol === "file:";', "const LOCAL = true;")
        page = page.replace("`../../${s.f}`", "`../source/${s.f}.html`").replace('"../../" + s.f', '"../source/" + s.f + ".html"')
        bar = (f'<div style="background:#2e1231;font:500 14px/1 Inter,system-ui,sans-serif;padding:10px 16px;display:flex;gap:16px">'
               f'<a style="color:#fff;text-decoration:none" href="../index.html">← Home</a>'
               f'<a style="color:#e9dcea;text-decoration:none" href="../arc-{arc["n"]}.html">Arc {arc["n"]}: {html.escape(arc["name"])}</a>'
               f'<a style="color:#e9dcea;text-decoration:none" href="{path.stem}.html">Scene {n} study</a></div>')
        page = page.replace("<body>", "<body>" + bar, 1)
        for f in re.findall(r'f:"((?:archive|data)/[^"]+)"', page):
            SOURCES[f] = True
        write(f"scenes/{path.stem}-breakdown.html", rewrite_links(page, "docs/scenes", "scenes"))
        extra = f'<p class="note">This scene also has an <a href="{path.stem}-breakdown.html">interactive breakdown</a> with the Greek text, a timeline and a map.</p>'
    nums = sorted(STUDIES)
    k = nums.index(n)
    prev = f'<a href="{STUDIES[nums[k-1]].stem}.html">← Scene {nums[k-1]}</a>' if k else "<span></span>"
    nxt = f'<a href="{STUDIES[nums[k+1]].stem}.html">Scene {nums[k+1]} →</a>' if k + 1 < len(nums) else "<span></span>"
    body = f"""<p class="crumb"><a href="../index.html">Home</a> › <a href="../arc-{arc['n']}.html">Arc {arc['n']}: {html.escape(arc['name'])}</a> › Scene {n}</p>
{extra}<article class="study">{content}</article><div class="pager">{prev}{nxt}</div>"""
    write(out, layout(title, body, out, arc["n"]))


def build_doc(md_rel, out_rel, title):
    md = (ROOT / md_rel).read_text(encoding="utf-8")
    content = rewrite_links(MD().convert(md), posixpath.dirname(md_rel), posixpath.dirname(out_rel) or ".")
    write(out_rel, layout(title, f'<p class="crumb"><a href="index.html">Home</a> › {html.escape(title)}</p><article class="study">{content}</article>', out_rel))


VIEWER_JS = """<script>
function hl(){document.querySelectorAll('.src .hl').forEach(e=>e.classList.remove('hl'));
const m=location.hash.match(/^#L(\\d+)(?:-L(\\d+))?$/);if(!m)return;const a=+m[1],b=+(m[2]||m[1]);
for(let i=a;i<=b;i++){const e=document.getElementById('L'+i);if(e)e.classList.add('hl')}
const t=document.getElementById('L'+a);if(t)t.scrollIntoView({block:'center'})}
addEventListener('hashchange',hl);hl();
</script>"""

def build_source(repo_path):
    out = f"source/{repo_path}.html"
    lines = (ROOT / repo_path).read_text(encoding="utf-8").split("\n")
    rows = "".join(f'<div id="L{i}"><a href="#L{i}">{i}</a>{html.escape(t)}</div>' for i, t in enumerate(lines, 1))
    body = f"""<p class="crumb"><a href="{posixpath.relpath('index.html', posixpath.dirname(out))}">Home</a> › Source text</p>
<h1 style="font-size:26px">{html.escape(repo_path.split('/')[-1])}</h1>
<p class="meta">{html.escape(repo_path)} · {len(lines):,} lines · a copy of the project archive, shown with line numbers so citations can point to the exact line.</p>
<div class="src">{rows}</div>{VIEWER_JS}"""
    write(out, layout(repo_path.split("/")[-1], body, out))


def main():
    global ARCS, STUDIES
    intro, ARCS, patterns = parse_scenes()
    STUDIES = studies()
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    write("site.css", CSS)
    write(".nojekyll", "")
    build_home(intro, patterns)
    for a in ARCS:
        build_arc(a)
    for n, p in STUDIES.items():
        build_study(n, p)
    build_doc("docs/dating.md", "dating.html", "Dating framework")
    done = set()
    while set(SOURCES) - done:          # rendering a doc can add more sources
        for rp in sorted(set(SOURCES) - done):
            build_source(rp); done.add(rp)
    print(f"built {OUT}: {len(ARCS)} arcs, {len(STUDIES)} studies, {len(done)} source pages")


if __name__ == "__main__":
    main()
