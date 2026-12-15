"""Check a scene's notes (.md) and breakdown (.html) before publishing.

    python tools/site/check_scene.py 3 [4 5 ...]

For scenes 3 and up it checks that:
  - both files exist and follow the template (shared assets, required sections)
  - every link to an archive file resolves
  - every line citation carries a keyword that really appears at (or within 3 lines of) that line.
    Markdown:  [Robertson](../../archive/...txt#L716 "Hebraistic")
    HTML/JS:   <a class="cite" data-src="rwp" data-line="716" data-k="Hebraistic">  or  c("Robertson","rwp",716,"Hebraistic")
  - the breakdown's inline scripts parse (node --check)
Exit code 1 if any scene has errors.
"""
import html, posixpath, re, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCENES = ROOT / "docs/scenes"
NO_KEYWORD = {"web", "kjv", "grc"}            # Bible text: the verse reference is enough
TEXT_FILES = {"archive/luke/text/web.md", "archive/luke/text/kjv.md", "archive/luke/text/greek-majority-text.md"}
REQUIRED_IDS = ["text", "history", "culture", "theology", "questions", "prophecy", "takeaways", "game", "sources"]

_lines = {}

def file_lines(rel):
    if rel not in _lines:
        p = ROOT / rel
        _lines[rel] = p.read_text(encoding="utf-8").split("\n") if p.is_file() else None
    return _lines[rel]


def registry():
    js = (SCENES / "assets/scene.js").read_text(encoding="utf-8")
    return dict(re.findall(r'^\s*(\w+):\["([^"]+)",', js, re.M))


def norm(s):
    s = html.unescape(s).lower()
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s)


def check_line(rel, line_spec, kw, need_kw, where, errs):
    lines = file_lines(rel)
    if lines is None:
        errs.append(f"{where}: file not found: {rel}"); return
    m = re.match(r"L?(\d+)(?:-L?(\d+))?$", str(line_spec))
    if not m:
        errs.append(f"{where}: bad line spec '{line_spec}' for {rel}"); return
    a = int(m[1]); b = int(m[2] or a)
    if not (1 <= a <= b <= len(lines)):
        errs.append(f"{where}: line {line_spec} out of range for {rel} ({len(lines)} lines)"); return
    if not lines[a - 1].strip():
        errs.append(f"{where}: {rel} line {a} is blank; cite the line the passage starts on")
    if not need_kw:
        return
    if not kw:
        errs.append(f"{where}: citation of {rel} line {a} has no keyword"); return
    window = norm(" ".join(l.rstrip().rstrip("-") if False else l for l in lines[max(0, a - 4): b + 3]))
    # allow words hyphen-broken across OCR lines
    dehyph = norm(re.sub(r"-\s*\n\s*", "", "\n".join(lines[max(0, a - 4): b + 3])))
    k = norm(kw)
    if k not in window and k not in dehyph:
        errs.append(f"{where}: keyword \"{kw}\" not found near {rel} line {a}")


def check_md(path, errs):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("# Scene "):
        errs.append("md: first line must be '# Scene N: Title (Luke c:v–v)'")
    n = 0
    for m in re.finditer(r'\]\(([^)\s]+)(?:\s+"([^"]*)")?\)', text):
        href, kw = m[1], m[2]
        if re.match(r"[a-z]+:", href) or href.startswith("#"):
            continue
        n += 1
        p, _, frag = href.partition("#")
        rel = posixpath.normpath(posixpath.join("docs/scenes", p))
        if not (ROOT / rel).exists():
            errs.append(f"md: link target not found: {href}"); continue
        if frag.startswith("L"):
            check_line(rel, frag, kw, rel not in TEXT_FILES, f"md [{href.split('/')[-1]}]", errs)
    if n < 25:
        errs.append(f"md: only {n} archive links; every claim needs its source linked")
    for sec in ("## 1.", "## 2.", "## 3.", "## 4.", "## 5.", "## 6.", "## 7.", "## 8."):
        if sec not in text:
            errs.append(f"md: missing section '{sec}'")


STR = r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'|`(?:[^`\\]|\\.)*`'

def check_html(path, n, errs):
    text = path.read_text(encoding="utf-8")
    reg = registry()
    for need in ('href="assets/scene.css"', 'src="assets/scene.js"', "Scene.done()", f"Scene {n} of 94", '<header class="band hero">', '<nav class="nav"'):
        if need not in text:
            errs.append(f"html: missing {need}")
    for i in REQUIRED_IDS:
        if not re.search(rf'<section id="{i}"', text):
            errs.append(f'html: missing <section id="{i}">')
    for bad in ("%%", "TODO", "lorem", "<style>\n/*@BASE"):
        if bad in text:
            errs.append(f"html: leftover placeholder '{bad}'")
    if "<style>" in text and len(re.search(r"<style>(.*?)</style>", text, re.S)[1]) > 6000:
        errs.append("html: page <style> is over 6000 characters; reuse classes from assets/scene.css")
    cites = []
    for m in re.finditer(r"<a\s+class=[\"']cite[\"']([^>]*)>", text):
        at = dict(re.findall(r"data-(\w+)=[\"']([^\"']*)[\"']", m[1]))
        cites.append((at.get("src"), at.get("line", ""), at.get("k")))
    for m in re.finditer(rf'\b(?:c|cite|Scene\.cite)\(\s*(?:{STR})\s*,\s*["\'](\w+)["\']\s*,\s*["\']?([0-9L-]+)["\']?\s*(?:,\s*({STR}))?\s*\)', text):
        kw = m[3][1:-1].replace('\\"', '"').replace("\\'", "'") if m[3] else None
        cites.append((m[1], m[2], kw))
    if len(cites) < 30:
        errs.append(f"html: only {len(cites)} citations found; every claim needs its source linked")
    for key, line, kw in cites:
        if key not in reg:
            errs.append(f"html: unknown source key '{key}'"); continue
        if not line:
            continue
        check_line(reg[key], line, kw, key not in NO_KEYWORD, f"html [{key}]", errs)
    for m in re.finditer(r'href="([^"#]+\.(?:md|html))(?:#[^"]*)?"', text):
        if not re.match(r"[a-z]+:", m[1]) and "${" not in m[1] and not (ROOT / posixpath.normpath(posixpath.join("docs/scenes", m[1]))).exists():
            errs.append(f"html: link target not found: {m[1]}")
    for k, body in enumerate(re.findall(r"<script>(.*?)</script>", text, re.S)):
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as f:
            f.write(body); tmp = f.name
        r = subprocess.run(["node", "--check", tmp], capture_output=True, text=True)
        Path(tmp).unlink(missing_ok=True)
        if r.returncode:
            errs.append(f"html: inline script {k + 1} does not parse: {r.stderr.strip().splitlines()[-1] if r.stderr.strip() else 'syntax error'}")
    return len(cites)


def check(n):
    errs = []
    md = sorted(SCENES.glob(f"{n:02d}-*.md")); hm = sorted(SCENES.glob(f"{n:02d}-*.html"))
    if len(md) != 1: errs.append(f"expected one {n:02d}-*.md, found {len(md)}")
    if len(hm) != 1: errs.append(f"expected one {n:02d}-*.html, found {len(hm)}")
    if md and hm and md[0].stem != hm[0].stem: errs.append("md and html file names differ")
    cites = 0
    if len(md) == 1: check_md(md[0], errs)
    if len(hm) == 1: cites = check_html(hm[0], n, errs)
    return errs, cites


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    failed = False
    for arg in sys.argv[1:]:
        n = int(arg)
        errs, cites = check(n)
        if errs:
            failed = True
            print(f"Scene {n}: {len(errs)} problem(s)")
            for e in errs[:60]: print("  -", e)
        else:
            print(f"Scene {n}: OK ({cites} citations in the breakdown)")
    sys.exit(1 if failed else 0)
