"""Print a Luke passage from the archive, ready to paste into a scene.

    python tools/site/verses.py 1:26-38          (or 9:51-56, or 21:37-22:6)

Prints the archive line range, the Markdown blockquote (WEB), and the two
<p class="quote"> blocks (WEB and KJV) for the breakdown page.
"""
import html, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def parse(ref):
    m = re.match(r"(\d+):(\d+)(?:[-–](?:(\d+):)?(\d+))?$", ref)
    c1, v1 = int(m[1]), int(m[2])
    c2 = int(m[3]) if m[3] else c1
    v2 = int(m[4]) if m[4] else v1
    return (c1, v1), (c2, v2)


def load(name, ref):
    a, b = parse(ref)
    out = []
    for i, line in enumerate((ROOT / f"archive/luke/text/{name}.md").read_text(encoding="utf-8").split("\n"), 1):
        m = re.match(r"\*\*(\d+):(\d+)\*\* (.*?)\s*$", line)
        if m and a <= (int(m[1]), int(m[2])) <= b:
            out.append((i, int(m[1]), int(m[2]), m[3].replace("¶ ", "")))
    return out


def lines(ref, name="web"):
    v = load(name, ref)
    return v[0][0], v[-1][0]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    ref = sys.argv[1]
    web, kjv = load("web", ref), load("kjv", ref)
    multi = web[0][1] != web[-1][1]
    lab = lambda c, v: f"{c}:{v}" if multi else str(v)
    print(f"ARCHIVE LINES: web.md L{web[0][0]}-L{web[-1][0]}; kjv.md L{kjv[0][0]}-L{kjv[-1][0]}; greek-majority-text.md L{lines(ref, 'greek-majority-text')[0]}-L{lines(ref, 'greek-majority-text')[1]}")
    print("\n--- MARKDOWN (WEB) ---\n")
    print("> " + " ".join(f"**{lab(c, v)}** {t}" for _, c, v, t in web))
    for title, vs in (("WEB", web), ("KJV", kjv)):
        print(f"\n--- HTML ({title}) ---\n")
        print('<p class="quote">' + " ".join(f"<b>{lab(c, v)}</b>{html.escape(t, quote=False)}" for _, c, v, t in vs) + "</p>")
