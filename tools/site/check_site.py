"""Check every link on the built site (_site), including #L line anchors and the
citation links that scene pages create with JavaScript (data-src / c(...) calls).

    python tools/site/check_site.py [site_dir]
"""
import html, posixpath, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SITE = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "_site"
REG = dict(re.findall(r'^\s*(\w+):\["([^"]+)",', (ROOT / "docs/scenes/assets/scene.js").read_text(encoding="utf-8"), re.M))
STR = r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|`(?:[^`\\]|\\.)*`'
ids, bad, n = {}, [], 0

def anchor_ok(tgt, frag):
    m = re.match(r"L(\d+)", frag)
    if not m: return True
    if tgt not in ids: ids[tgt] = set(re.findall(r'id="(L\d+)"', (SITE / tgt).read_text(encoding="utf-8")))
    return "L" + m[1] in ids[tgt]

for p in SITE.rglob("*.html"):
    rel = p.relative_to(SITE).as_posix()
    if rel.startswith("source/"): continue
    t = p.read_text(encoding="utf-8")
    links = [html.unescape(h) for h in re.findall(r'(?<![-\w])(?:href|src)="([^"]+)"', t)]
    if rel.startswith("scenes/"):
        for key, line in re.findall(r"data-src=[\"'](\w+)[\"']\s+data-line=[\"']([^\"']*)[\"']", t) + re.findall(rf'\b(?:c|cite|Scene\.cite)\(\s*(?:{STR})\s*,\s*["\'](\w+)["\']\s*,\s*["\']?([0-9L-]+)', t):
            if key in REG: links.append(f"../source/{REG[key]}.html" + (f"#L{line}" if line else ""))
    for h in links:
        g = re.match(r"https://github\.com/foleyautomated/the-book-of-luke/blob/main/([^#?]+)", h)
        if g:                                     # links back into the repository must exist there
            n += 1
            if not (ROOT / g[1]).exists(): bad.append((rel, h))
        if re.match(r"[a-z]+:|#|//", h) or "${" in h: continue
        n += 1
        path, _, frag = h.partition("#")
        tgt = posixpath.normpath(posixpath.join(posixpath.dirname(rel), path)) if path else rel
        if not (SITE / tgt).is_file() or not anchor_ok(tgt, frag): bad.append((rel, h))
for p in (SITE / "scenes").glob("[0-9][0-9]-*.html"):      # navigation on every scene page
    t = p.read_text(encoding="utf-8")
    need = ['href="../index.html"'] + [f'href="../arc-{i}.html"' for i in range(1, 8)]
    if not p.stem.endswith("-notes"): need.append(f'href="{p.stem}-notes.html"')
    bad += [(p.name, "missing navigation " + x) for x in need if x not in t]
print(f"{n} links checked; {len(bad)} bad")
for b in bad[:40]: print("  ", *b)
sys.exit(1 if bad else 0)
