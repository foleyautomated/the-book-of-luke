"""Build the static study site (GitHub Pages) from docs/.

    python tools/site/build.py [out_dir]      (default: _site)

Every page uses the design of the scene breakdowns: the base styles are read from the
<style> block of docs/scenes/01-prologue.html, so the breakdowns stay the single source
of the look.

Pages:
  index.html               Home: the index of arcs (from docs/scenes.md)
  arc-N.html               One tab per arc: its scenes, linking to finished scenes
  scenes/NN-slug.html      The scene's interactive breakdown (docs/scenes/NN-slug.html),
                           or its research notes if no breakdown exists yet
  scenes/NN-slug-notes.html  The research notes (docs/scenes/NN-slug.md)
  dating.html              docs/dating.md
  source/<path>.html       Line-numbered copies of the archive files that pages cite,
                           so links like archive/...txt#L531 land on the cited line
Needs the `markdown` package.
"""
import html, posixpath, re, shutil, sys
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parents[2]
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"
REPO_URL = "https://github.com/foleyautomated/the-book-of-luke"
SHORT = {1: "Birth", 2: "Preparation", 3: "Galilee", 4: "Journey", 5: "Jerusalem", 6: "Passion", 7: "Resurrection"}
ARC_COLOR = {1: "--c1", 2: "--c2", 3: "--c3", 4: "--c4", 5: "--c1", 6: "--red", 7: "--c3"}

# ---------- data ----------

def parse_scenes():
    text = (ROOT / "docs/scenes.md").read_text(encoding="utf-8")
    arcs, patterns = [], ""
    for block in text.split("\n## ")[1:]:
        head, _, body = block.partition("\n")
        m = re.match(r"Arc (\d+): (.+?) \((.+)\)", head)
        if not m:
            if head.startswith("Patterns"):
                patterns = [l[2:].strip() for l in body.strip().splitlines() if l.startswith("- ")]
            continue
        first = body.strip().split("\n\n")[0]
        desc = "" if first.startswith("|") else first
        scenes = []
        for line in body.splitlines():
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) == 6 and cells[0].isdigit():
                scenes.append(dict(n=int(cells[0]), verses=cells[1], title=cells[2], setting=cells[3], ot=cells[4], hooks=cells[5]))
        arcs.append(dict(n=int(m[1]), name=m[2], range=m[3], desc=desc, scenes=scenes))
    intro = text.split("\n\n")[1]
    return intro, arcs, patterns


def find_studies():
    """scene number -> dict(stem, notes: Path|None, breakdown: Path|None)"""
    found = {}
    for p in sorted((ROOT / "docs/scenes").glob("[0-9][0-9]-*")):
        if p.suffix not in (".md", ".html"):
            continue
        d = found.setdefault(int(p.name[:2]), dict(stem=p.stem, notes=None, breakdown=None))
        d["notes" if p.suffix == ".md" else "breakdown"] = p
    return found

# ---------- markdown + links ----------

MD = lambda: markdown.Markdown(extensions=["tables", "sane_lists", "attr_list"])

def inline(s):
    return re.sub(r"^<p>(.*)</p>$", r"\1", MD().convert(s), flags=re.S)

SOURCES = {}

def page_for(repo_path):
    """Site path for a repo file, or None to link to GitHub."""
    if repo_path in ("docs/scenes.md", "docs/scenes"):
        return "index.html"
    if repo_path in ("docs/scenes/assets/scene.css", "docs/scenes/assets/scene.js"):
        return "scenes/assets/" + repo_path.split("/")[-1]
    if repo_path == "docs/dating.md":
        return "dating.html"
    m = re.match(r"docs/scenes/(\d\d)-[^/]+\.(md|html)$", repo_path)
    if m and int(m[1]) in STUDIES:
        st = STUDIES[int(m[1])]
        return f"scenes/{st['stem']}.html" if (m[2] == "html" or not st["breakdown"]) else f"scenes/{st['stem']}-notes.html"
    if m and int(m[1]) in SCENE:                  # a scene that isn't published yet: its arc page
        return f"arc-{SCENE[int(m[1])][1]['n']}.html"
    if (ROOT / repo_path).is_file() and repo_path.split("/")[0] in ("archive", "data", "docs"):
        SOURCES[repo_path] = True
        return f"source/{repo_path}.html"
    return None


def doc_html(md):
    """Markdown to HTML; wide tables scroll inside their own box on phones."""
    out = MD().convert(md)
    return out.replace("<table>", '<div class="scrollx"><table>').replace("</table>", "</table></div>")


def rewrite_links(html_text, src_dir, out_dir):
    def fix(m):
        href = html.unescape(m[1])
        if re.match(r"[a-z]+:|#|mailto:", href) or "${" in href:
            return m[0]
        path, _, frag = href.partition("#")
        repo_path = posixpath.normpath(posixpath.join(src_dir, path))
        target = page_for(repo_path)
        new = (f"{REPO_URL}/blob/main/{repo_path}" if target is None else posixpath.relpath(target, out_dir)) + (f"#{frag}" if frag else "")
        return f'href="{html.escape(new)}"'
    return re.sub(r'href="([^"]+)"', fix, html_text)

# ---------- design ----------

def base_css():
    page = (ROOT / "docs/scenes/01-prologue.html").read_text(encoding="utf-8")
    return re.search(r"<style>(.*?)</style>", page, re.S)[1]

TOPBAR_CSS = """
.topbar{background:light-dark(#2e1231,#0d0a0f);color:#f4ecf5;font:500 14px/1 Inter,system-ui,sans-serif;display:flex;align-items:center;gap:4px 18px;flex-wrap:wrap;padding:0 max(5vw,16px)}
.topbar .brand{font:600 19px/1 "EB Garamond",Georgia,serif;color:#fff;text-decoration:none;padding:13px 0;margin-right:auto}
.topbar nav{display:flex;gap:2px;overflow-x:auto;max-width:100%}
.topbar nav a{flex:none;color:#d7c4da;text-decoration:none;padding:14px 10px;border-bottom:3px solid transparent}
.topbar nav a:hover{color:#fff}
.topbar nav a.on{color:#fff;border-bottom-color:light-dark(#ff8f73,#ff7f62)}
.topbar .sub{color:#ffb7a4;text-decoration:none;padding:14px 0}
"""

SITE_CSS = """
.hero .kicker a{color:var(--onpm)}
.strip{display:flex;flex-wrap:wrap;gap:4px;margin-top:6px}
.strip a,.strip span{width:20px;height:20px;border-radius:3px;background:#ffffff1f;display:block}
.strip .d{background:var(--k)}
.strip a:hover,.strip span:hover{outline:2px solid #fff}
.strips{display:grid;gap:12px;background:#00000026;border-radius:8px;padding:18px}
.strips .row{display:grid;grid-template-columns:8.5em minmax(0,1fr);gap:12px;align-items:start}
.strips .lbl{font-size:13.5px;color:var(--onpm);line-height:1.3}.strips .lbl b{color:var(--onp);font-weight:600;display:block}
.strips .key{font-size:13px;color:var(--onpm);display:flex;gap:14px;flex-wrap:wrap;margin-top:4px}
.strips .key i{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:6px;vertical-align:-1px}
a.card{display:block;color:inherit;text-decoration:none;border-top:6px solid var(--k);transition:transform .15s}
a.card:hover{transform:translateY(-3px)}a.card:hover h3{color:var(--red)}
.card .meta{font-size:13.5px;color:var(--mute);margin:0}
.card p{font-size:15.5px}
.prog{height:6px;background:var(--bg);border-radius:3px;margin-top:10px;overflow:hidden}.prog i{display:block;height:100%;background:var(--k)}
.scene{border-top:6px solid var(--rule)}.scene.ready{border-top-color:var(--red)}
.scene .n{font:700 13px Inter,sans-serif;color:var(--mute)}
.scene h3 a{color:var(--ink);text-decoration:none}.scene h3 a:hover{color:var(--red)}
.scene dl{display:grid;grid-template-columns:auto minmax(0,1fr);gap:4px 12px;font-size:14px;margin:8px 0 0}
.scene dt{color:var(--mute)}.scene dd{margin:0}
.tag.ready{color:#fff;background:var(--red)}
table.scenes td:first-child{font-weight:700;color:var(--mute)}table.scenes td:nth-child(2){white-space:nowrap}
table.scenes td:nth-child(3){min-width:11em;font-family:"EB Garamond",serif;font-size:18px;line-height:1.3}
table.scenes td:nth-child(3) a{color:var(--ink)}table.scenes td:nth-child(3) a:hover{color:var(--red)}
table.scenes .tag{font:600 11px Inter,sans-serif;margin:0 0 0 4px;padding:2px 7px;vertical-align:2px}
table.scenes td:nth-child(5),table.scenes td:nth-child(6){font-size:14px}
.pager{display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap}
.doc{max-width:900px}
.doc table{margin:1em 0 1.5em}.doc blockquote{margin:1em 0;padding:14px 20px;border-left:4px solid var(--purple);background:var(--panel);border-radius:0 6px 6px 0;font-family:"EB Garamond",serif;font-size:19px}
.doc h2{margin-top:1.4em}.doc hr{border:0;border-top:1px solid var(--rule);margin:2em 0}
@media(max-width:700px){.doc .scrollx table{min-width:600px}}
.doc{overflow-wrap:anywhere}.doc td,.doc th{overflow-wrap:break-word}
.doc code{font-size:.88em;background:var(--panel);padding:1px 5px;border-radius:4px}
.doc ul,.doc ol{padding-left:1.3em}.doc li{margin:.3em 0;max-width:70ch}
.callout{background:var(--panel);border-left:4px solid var(--red);border-radius:0 6px 6px 0;padding:14px 18px;margin:0 0 22px}
.viewer{font:13px/1.55 ui-monospace,Consolas,monospace;background:var(--panel);border-radius:6px;padding:10px 0;white-space:pre-wrap;word-break:break-word}
.viewer div{padding:0 14px 0 72px;text-indent:-58px;min-height:1.55em}
.viewer div a{display:inline-block;width:50px;text-indent:0;text-align:right;margin-right:8px;color:var(--mute);opacity:.6;text-decoration:none;user-select:none}
.viewer div.hl{background:light-dark(#fff1c2,#4a3d12)}
"""

# Labels stacked table cells with their column heading on narrow screens (same as the breakdowns).
STACK_JS = "<script>new MutationObserver(()=>{for(const c of document.querySelectorAll('.stack td:not([data-l])')){let i=0,p=c;while(p=p.previousElementSibling)i+=p.colSpan;c.dataset.l=c.closest('table').rows[0].cells[i]?.textContent||''}}).observe(document,{childList:true,subtree:true})</script>"

FONTS = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=EB+Garamond:ital,wght@0,400;0,600;0,700;1,400&family=Inter:wght@400;600;700&display=swap" rel="stylesheet">')


def topbar(out_path, active=None, extra=""):
    pre = "../" * out_path.count("/")
    tabs = [f'<a href="{pre}index.html"{" class=on" if active == "home" else ""}>Home</a>']
    for a in ARCS:
        on = " class=on" if active == a["n"] else ""
        tabs.append(f'<a href="{pre}arc-{a["n"]}.html"{on} title="Arc {a["n"]}: {html.escape(a["name"])}">Arc {a["n"]} · {SHORT[a["n"]]}</a>')
    return f'<div class="topbar"><a class="brand" href="{pre}index.html">The Book of Luke</a><nav aria-label="Arcs">{"".join(tabs)}</nav>{extra}</div>'


def layout(title, hero, body, out_path, active=None, desc=""):
    pre = "../" * out_path.count("/")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)} · The Book of Luke</title>{f'<meta name="description" content="{html.escape(desc)}">' if desc else ''}
{FONTS}<link rel="stylesheet" href="{pre}site.css">{STACK_JS}</head>
<body>{topbar(out_path, active)}
<header class="band hero"><div class="wrap">{hero}</div></header>
<main>{body}</main>
<footer class="band"><div class="wrap">The Book of Luke: a scene-by-scene study for a Bible-teaching game. Bible text: World English Bible and King James Version (public domain). Commentary comes from public-domain works in the <a href="{REPO_URL}">project archive</a>, linked to the line.</div></footer>
</body></html>"""


def band(inner, id_=""):
    return f'<section class="band"{f" id={id_}" if id_ else ""}><div class="wrap">{inner}</div></section>'


def write(rel, text):
    p = OUT / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def scene_href(n, pre=""):
    return f"{pre}scenes/{STUDIES[n]['stem']}.html" if n in STUDIES else None


def strips(arcs, pre=""):
    rows = []
    for a in arcs:
        cells = []
        for s in a["scenes"]:
            t = html.escape(f"Scene {s['n']}: {s['title']} ({s['verses']})")
            h = scene_href(s["n"], pre)
            cells.append(f'<a class="d" href="{h}" title="{t}"></a>' if h else f'<span title="{t}"></span>')
        rows.append(f'<div class="row" style="--k:var({ARC_COLOR[a["n"]]})"><a class="lbl" href="{pre}arc-{a["n"]}.html" style="text-decoration:none"><b>Arc {a["n"]}</b>{html.escape(SHORT[a["n"]])}</a><div class="strip">{"".join(cells)}</div></div>')
    key = '<div class="key"><span><i style="background:#ffffff1f"></i>Planned scene</span><span><i style="background:var(--c4)"></i>Studied: click to open</span></div>'
    return f'<div class="strips">{"".join(rows)}{key}</div>'

# ---------- pages ----------

def build_home(intro, patterns):
    total = sum(len(a["scenes"]) for a in ARCS)
    hero = f"""<div class="hgrid"><div>
<p class="kicker">A scene-by-scene study for a Bible-teaching game</p>
<h1>The Gospel of Luke, scene by scene</h1>
<p class="lede">{inline(intro)}</p>
<dl class="facts"><dt>Scenes</dt><dd>{total} in {len(ARCS)} arcs</dd><dt>Studied</dt><dd>{len(STUDIES)} so far</dd>
<dt>Sources</dt><dd>Public-domain commentaries, each citation linked to the exact line</dd><dt>Dating</dt><dd><a href="dating.html">A conservative framework</a>: Luke written c. AD 57–62</dd></dl>
</div><div>{strips(ARCS)}</div></div>"""
    cards = []
    for a in ARCS:
        n = len(a["scenes"]); d = sum(1 for s in a["scenes"] if s["n"] in STUDIES)
        cards.append(f"""<a class="card" href="arc-{a['n']}.html" style="--k:var({ARC_COLOR[a['n']]})"><p class="meta">Arc {a['n']} · Luke {html.escape(a['range'])}</p>
<h3>{html.escape(a['name'])}</h3>{'<p>' + inline(a['desc']) + '</p>' if a['desc'] else ''}
<p class="meta">Scenes {a['scenes'][0]['n']}–{a['scenes'][-1]['n']} · {d} of {n} studied</p><div class="prog"><i style="width:{100*d/n:.0f}%"></i></div></a>""")
    done = []
    for n, st in STUDIES.items():
        s, a = SCENE[n]
        done.append(f"""<a class="card" href="{scene_href(n)}" style="--k:var(--red)"><p class="meta">Scene {n} · Luke {html.escape(s['verses'])} · Arc {a['n']}</p>
<h3>{html.escape(s['title'])}</h3><p>{inline(s['setting'])}</p><p class="meta">{'Interactive breakdown + research notes' if st['breakdown'] else 'Research notes'}</p></a>""")
    pats = "".join(f"<li>{rewrite_links(inline(p), 'docs', '.')}</li>" for p in patterns)
    body = (band(f'<h2>The seven arcs</h2><p>Luke tells one connected story. These arcs follow its movement from the Temple in Jerusalem, through Galilee and the long journey south, back to the Temple.</p><div class="cards">{"".join(cards)}</div>', "arcs")
            + band(f'<h2>Scenes studied so far</h2><div class="cards">{"".join(done)}</div>', "studies")
            + band(f'<h2>Patterns worth building on</h2><ol class="big">{pats}</ol>', "patterns"))
    write("index.html", layout("Home", hero, body, "index.html", "home", "A scene-by-scene study of the Gospel of Luke."))


def build_arc(a):
    i = ARCS.index(a)
    d = sum(1 for s in a["scenes"] if s["n"] in STUDIES)
    hero = f"""<div class="hgrid"><div>
<p class="kicker"><a href="index.html">The Book of Luke</a> · Arc {a['n']} of {len(ARCS)}</p>
<h1>{html.escape(a['name'])}</h1>
{'<p class="lede">' + inline(a['desc']) + '</p>' if a['desc'] else f'<p class="lede">Luke {html.escape(a["range"])}</p>'}
<dl class="facts"><dt>Passage</dt><dd>Luke {html.escape(a['range'])}</dd><dt>Scenes</dt><dd>{a['scenes'][0]['n']}–{a['scenes'][-1]['n']} ({len(a['scenes'])} scenes)</dd><dt>Studied</dt><dd>{d} of {len(a['scenes'])}</dd></dl>
</div><div>{strips([a])}</div></div>"""
    cards = []
    for s in a["scenes"]:
        h = scene_href(s["n"])
        title = f'<a href="{h}">{html.escape(s["title"])}</a>' if h else html.escape(s["title"])
        tag = '<span class="tag ready">Study ready</span>' if h else ""
        ot = f"<dt>OT</dt><dd>{inline(s['ot'])}</dd>" if s["ot"] not in ("—", "") else ""
        cards.append(f"""<div class="card scene{' ready' if h else ''}"><p class="n">Scene {s['n']} · Luke {html.escape(s['verses'])}</p>{tag}
<h3>{title}</h3><dl><dt>Where</dt><dd>{inline(s['setting'])}</dd>{ot}<dt>Context</dt><dd>{inline(s['hooks'])}</dd></dl></div>""")
    prev = f'<a href="arc-{ARCS[i-1]["n"]}.html">← Arc {ARCS[i-1]["n"]}: {html.escape(ARCS[i-1]["name"])}</a>' if i else "<span></span>"
    nxt = f'<a href="arc-{ARCS[i+1]["n"]}.html">Arc {ARCS[i+1]["n"]}: {html.escape(ARCS[i+1]["name"])} →</a>' if i + 1 < len(ARCS) else "<span></span>"
    rows = []
    for s in a["scenes"]:
        h = scene_href(s["n"])
        title = f'<a href="{h}">{html.escape(s["title"])}</a> <span class="tag ready">Study</span>' if h else html.escape(s["title"])
        rows.append(f"<tr><td>{s['n']}</td><td>{html.escape(s['verses'])}</td><td>{title}</td><td>{inline(s['setting'])}</td><td>{inline(s['ot'])}</td><td>{inline(s['hooks'])}</td></tr>")
    table = f'<div class="scrollx"><table class="stack scenes"><thead><tr><th>#</th><th>Verses</th><th>Scene</th><th>Setting</th><th>OT callbacks</th><th>Context hooks</th></tr></thead><tbody>{"".join(rows)}</tbody></table></div>'
    ready = [c for c, s in zip(cards, a["scenes"]) if s["n"] in STUDIES]
    body = ((band(f'<h2>Ready to explore</h2><div class="cards">{"".join(ready)}</div>') if ready else "")
            + band(f'<h2>Every scene in this arc</h2><p class="src"><b>Bold</b> Old Testament callbacks are quotations or stated fulfillments; plain ones are strong allusions.</p>{table}', "scenes")
            + band(f'<div class="pager">{prev}{nxt}</div>'))
    write(f"arc-{a['n']}.html", layout(f"Arc {a['n']}: {a['name']}", hero, body, f"arc-{a['n']}.html", a["n"]))


def notes_page(n, st, out):
    s, a = SCENE[n]
    md = st["notes"].read_text(encoding="utf-8")
    title = md.splitlines()[0].lstrip("# ").strip()
    md = "\n".join(md.splitlines()[1:])
    content = rewrite_links(doc_html(md), "docs/scenes", "scenes")
    other = f'<p class="callout">These are the full research notes for Scene {n}. The <a href="{st["stem"]}.html">interactive breakdown</a> presents the same material visually.</p>' if st["breakdown"] else ""
    hero = f"""<p class="kicker"><a href="../index.html">The Book of Luke</a> · <a href="../arc-{a['n']}.html">Arc {a['n']}</a> · Scene {n} of 94 · Research notes</p>
<h1>{html.escape(s['title'])}</h1><p class="lede">Luke {html.escape(s['verses'])}: every claim with its source, linked to the line in the archive.</p>"""
    body = band(f'{other}<article class="doc">{content}</article>') + band(pager(n))
    write(out, layout(title, hero, body, out, a["n"]))


def pager(n):
    nums = sorted(STUDIES); k = nums.index(n)
    prev = f'<a href="{STUDIES[nums[k-1]]["stem"]}.html">← Scene {nums[k-1]}: {html.escape(SCENE[nums[k-1]][0]["title"])}</a>' if k else "<span></span>"
    nxt = f'<a href="{STUDIES[nums[k+1]]["stem"]}.html">Scene {nums[k+1]}: {html.escape(SCENE[nums[k+1]][0]["title"])} →</a>' if k + 1 < len(nums) else "<span></span>"
    return f'<div class="pager">{prev}{nxt}</div>'


def breakdown_page(n, st):
    """Copy a breakdown, add the site bar, and point its citations at the site's source pages."""
    s, a = SCENE[n]
    out = f"scenes/{st['stem']}.html"
    page = st["breakdown"].read_text(encoding="utf-8")
    page = page.replace('const LOCAL = location.protocol === "file:";', "const LOCAL = true;")
    page = page.replace("`../../${s.f}`", "`../source/${s.f}.html`").replace('"../../" + s.f', '"../source/" + s.f + ".html"')
    for f in re.findall(r'f:"((?:archive|data)/[^"]+)"', page):
        SOURCES[f] = True
    # Pages built on assets/scene.js cite by registry key.
    keys = set(re.findall(r"data-src=[\"'](\w+)[\"']", page)) | set(re.findall(r"""\b(?:c|cite|Scene\.cite)\(\s*(?:"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*'|`(?:[^`\\]|\\.)*`)\s*,\s*["'](\w+)["']""", page))
    for k in keys & set(REGISTRY):
        SOURCES[REGISTRY[k]] = True
    # Rewrite the page's own repo links first; the bar and pager added below already use site paths.
    page = rewrite_links(page, "docs/scenes", "scenes")
    extra = f'<a class="sub" href="{st["stem"]}-notes.html">Research notes →</a>' if st["notes"] else ""
    page = page.replace("</head>", f"<style>{TOPBAR_CSS}</style></head>", 1)
    page = page.replace("<body>", "<body>" + topbar(out, a["n"], extra), 1)
    page = page.replace("</footer>", f'<div class="wrap" style="margin-top:14px">{pager(n)}</div></footer>', 1)
    write(out, page)


def build_doc(md_rel, out_rel, title, lede):
    md = (ROOT / md_rel).read_text(encoding="utf-8")
    md = "\n".join(md.splitlines()[1:]) if md.startswith("# ") else md
    content = rewrite_links(doc_html(md), posixpath.dirname(md_rel), posixpath.dirname(out_rel) or ".")
    hero = f'<p class="kicker"><a href="index.html">The Book of Luke</a></p><h1>{html.escape(title)}</h1><p class="lede">{lede}</p>'
    write(out_rel, layout(title, hero, band(f'<article class="doc">{content}</article>'), out_rel))


VIEWER_JS = """<script>
function hl(){document.querySelectorAll('.viewer .hl').forEach(e=>e.classList.remove('hl'));
const m=location.hash.match(/^#L(\\d+)(?:-L(\\d+))?$/);if(!m)return;const a=+m[1],b=+(m[2]||m[1]);
for(let i=a;i<=b;i++){const e=document.getElementById('L'+i);if(e)e.classList.add('hl')}
const t=document.getElementById('L'+a);if(t)t.scrollIntoView({block:'center'})}
addEventListener('hashchange',hl);hl();
</script>"""

def build_source(repo_path):
    out = f"source/{repo_path}.html"
    pre = "../" * out.count("/")
    lines = (ROOT / repo_path).read_text(encoding="utf-8").split("\n")
    rows = "".join(f'<div id="L{i}"><a href="#L{i}">{i}</a>{html.escape(t)}</div>' for i, t in enumerate(lines, 1))
    name = repo_path.split("/")[-1]
    hero = f'<p class="kicker"><a href="{pre}index.html">The Book of Luke</a> · Source text</p><h1 style="font-size:clamp(26px,3.4vw,38px)">{html.escape(name)}</h1><p class="lede" style="max-width:70ch">{html.escape(repo_path)} · {len(lines):,} lines. A copy of the project archive with line numbers, so every citation can point to its exact line. Highlighted lines are the ones cited.</p>'
    write(out, layout(name, hero, band(f'<div class="viewer">{rows}</div>') + VIEWER_JS, out))


def main():
    global ARCS, STUDIES, SCENE, REGISTRY
    REGISTRY = dict(re.findall(r'^\s*(\w+):\["([^"]+)",', (ROOT / "docs/scenes/assets/scene.js").read_text(encoding="utf-8"), re.M))
    intro, ARCS, patterns = parse_scenes()
    STUDIES = find_studies()
    SCENE = {s["n"]: (s, a) for a in ARCS for s in a["scenes"]}
    if OUT.exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True)
    write("site.css", base_css() + TOPBAR_CSS + SITE_CSS)
    for f in ("scene.css", "scene.js"):
        (OUT / "scenes/assets").mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "docs/scenes/assets" / f, OUT / "scenes/assets" / f)
    write(".nojekyll", "")
    build_home(intro, patterns)
    for a in ARCS:
        build_arc(a)
    for n, st in STUDIES.items():
        if st["breakdown"]:
            breakdown_page(n, st)
            if st["notes"]:
                notes_page(n, st, f"scenes/{st['stem']}-notes.html")
        else:
            notes_page(n, st, f"scenes/{st['stem']}.html")
    build_doc("docs/dating.md", "dating.html", "Dating framework", "How the study dates Luke, the events it records, and the Old Testament books it calls back to.")
    done = set()
    while set(SOURCES) - done:
        for rp in sorted(set(SOURCES) - done):
            build_source(rp); done.add(rp)
    print(f"built {OUT}: {len(ARCS)} arcs, {len(STUDIES)} scenes, {len(done)} source pages")


if __name__ == "__main__":
    main()
