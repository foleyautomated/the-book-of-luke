"""Find quotations in the scene studies that do not appear in the archive.

    python tools/site/check_quotes.py [scene numbers...]      (default: all)
    --all also lists quoted phrases with no close match (glosses, modern wording, or an invented quote)

Every double-quoted passage of 4+ words is looked up, ignoring case, punctuation,
line breaks and hyphenation, in the whole archive (commentaries, context, Old
Testament files, WEB/KJV). Ellipses split a quote into pieces that are checked
separately; [bracketed] insertions are treated as gaps. Reports each piece not found,
with the closest line in the archive when one is similar.
"""
import difflib, html, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENES = ROOT / "docs/scenes"
sys.stdout.reconfigure(encoding="utf-8")

def words(s):
    s = html.unescape(s)
    s = re.sub(r"-\s*\n\s*", "", s)                       # re-join words hyphenated across lines
    s = re.sub(r"[‘’']", "", s)
    s = re.sub(r"\byahweh\b", "lord", s.lower()).replace("\u00e6", "ae").replace("\u0153", "oe")
    return [w for w in re.findall(r"[^\W_]+", s) if not w.isdigit()]   # verse and page numbers interrupt quotes

def corpus():
    parts = []
    for base in ("archive/luke", "archive/context", "archive/old-testament"):
        for p in sorted((ROOT / base).rglob("*")):
            if p.suffix in (".md", ".txt"):
                t = p.read_text(encoding="utf-8")
                t = re.sub(r"\*\*|\[\d+\]|\([a-z]\)|^\s*\d+\s*$", " ", t, flags=re.M)
                parts.append(" ".join(words(t)))
    return " | ".join(parts)

def plain(text, is_html):
    if is_html:
        text = re.sub(r"<style.*?</style>", " ", text, flags=re.S)
        text = re.sub(r"\bc\(\s*(\"(?:[^\"\\]|\\.)*\"|'[^']*')[^)]*\)", r"\1", text)
        text = text.replace('\\"', "”")
        # JS strings are delimited by plain quotes; only curly/escaped quotes mark quotations there
        head, sep, js = text.partition("<script>\n{")
        head = re.sub(r"<[^>]+>", lambda m: " " if m[0][1:3] in ("p>", "li", "td", "h3", "h2", "di", "/p", "/l", "/t", "/h", "/d") else "", head)
        js = re.sub(r"<[^>]+>", "", js)
        return head, js
    text = re.sub(r"\]\([^)]*\)", "]", text)
    return re.sub(r"[*`\[\]]", "", text), ""

OPEN = r"(?:(?<=^)|(?<=[\s(\[—|:>]))"
def quotes(md_or_head, js):
    """Yield quotations. A straight quote opens after space/bracket/dash and closes before space/punctuation."""
    for line in md_or_head.split("\n"):
        for m in re.finditer(r"“([^“”]{12,600})”", line):
            yield m[1]
        for m in re.finditer(OPEN + r'"(?=\S)([^"]{12,600}?)(?<=[^\s(])"(?=$|[\s.,;:!?)\]—|<])', line):
            yield m[1]
    for m in re.finditer(r"[“\u201d]([^\"“”\n]{12,600})”", js):
        yield m[1]

def real_differences(w, at, text, k):
    """Word-level differences from the archive passage, ignoring scan errors and page headers. None = no real difference."""
    before, after = text[max(0, k - 12 * at[0] - 120):k].split(), text[k: k + 9 * len(w) + 260].split()
    a = before + after
    sm = difflib.SequenceMatcher(None, w, a, autojunk=False)
    blocks = [b for b in sm.get_matching_blocks() if b.size]
    if not blocks: return ["no match"]
    out, lo, hi = [], blocks[0], blocks[-1]
    if lo.a: out.append("+" + " ".join(w[:lo.a]))
    for x, y in zip(blocks, blocks[1:]):
        qs, ar = w[x.a + x.size: y.a], a[x.b + x.size: y.b]
        if qs and ar and difflib.SequenceMatcher(None, "".join(qs), "".join(ar)).ratio() > 0.6: continue   # misread letters
        if not qs and len(ar) >= 3: continue                                                                # page header or note
        out.append(("+" + " ".join(qs) if qs else "") + (" -" + " ".join(ar[:8]) if ar else ""))
    if hi.a + hi.size < len(w):
        tail, nxt = w[hi.a + hi.size:], a[hi.b + hi.size: hi.b + hi.size + len(w) - hi.a - hi.size]
        if difflib.SequenceMatcher(None, "".join(tail), "".join(nxt)).ratio() <= 0.6: out.append("+" + " ".join(tail))
    return out or None

def pieces(q):
    q = re.sub(r"\[[^\]]*\]", " … ", q)
    for part in re.split(r"…|\.\s*\.\s*\.", q):
        w = words(part)
        if len(w) >= 4:
            yield part.strip(), " ".join(w)

def main():
    nums = [int(a) for a in sys.argv[1:] if a.isdigit()]
    text = corpus()
    solid = text.replace(" ", "")           # ignores words split by the scans ("per sonal")
    total = miss = probable = 0
    for p in sorted(SCENES.glob("[0-9][0-9]-*")):
        if p.suffix not in (".md", ".html") or (nums and int(p.name[:2]) not in nums):
            continue
        head, js = plain(p.read_text(encoding="utf-8"), p.suffix == ".html")
        seen, bad = set(), []
        for q in quotes(head, js):
            for raw, norm in pieces(q):
                if norm in seen: continue
                seen.add(norm); total += 1
                if f" {norm} " not in text and norm.replace(" ", "") not in solid:
                    # longest matching run, found greedily from the left (one search per word)
                    w, i, run, at = norm.split(), 0, 0, (0, 0)
                    for j in range(1, len(w) + 1):
                        while i < j and f" {' '.join(w[i:j])} " not in text: i += 1
                        if j - i > run: run, at = j - i, (i, j)
                    k = text.find(f" {' '.join(w[at[0]:at[1]])} ") if run else -1
                    diff = real_differences(w, at, text, k) if k >= 0 else ["no match"]
                    if not diff: miss -= 0; continue
                    ctx = text[max(0, k - 12 * at[0] - 10): k + 14 * (len(w) - at[0]) + 10].replace("\n", " ") if k >= 0 else ""
                    bad.append((raw, run, len(w), "; ".join(diff) + " :: " + ctx)); miss += 1
        near = [b for b in bad if b[1] >= 0.5 * b[2] and b[2] >= 6]
        if near:
            print(f"\n{p.name}: {len(near)} probable misquotes ({len(bad) - len(near)} other quoted phrases not in the archive)")
            for raw, run, n, ctx in near:
                print(f"  [{run}/{n}] SCENE:   {raw[:260]}\n          ARCHIVE: …{ctx[:300]}…")
        probable += len(near)
        if "--all" in sys.argv:
            for raw, run, n, ctx in bad:
                if (raw, run, n, ctx) not in near: print(f"  other ({p.name[:2]}{p.suffix}) [{run}/{n}] {raw[:230]}")
    print(f"\n{total} quotes checked: {probable} probable misquotes, {miss - probable} other phrases not in the archive")

main()
