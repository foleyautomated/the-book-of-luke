"""Check "Scene N" mentions that sit next to a Luke verse, e.g. "Scene 61 (18:9-14)" or "18:13 (Scene 61)":
the verse must fall inside that scene's range in docs/scenes.md."""
import re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.stdout.reconfigure(encoding="utf-8")
rng = {}
for line in (ROOT / "docs/scenes.md").read_text(encoding="utf-8").splitlines():
    m = re.match(r"\| (\d+) \| (\d+):(\d+)(?:[–-](?:(\d+):)?(\d+))? \|", line)
    if m: rng[int(m[1])] = ((int(m[2]), int(m[3])), (int(m[4] or m[2]), int(m[5] or m[3])))
V = r"(\d{1,2}):(\d{1,3})"
bad = 0
for p in sorted((ROOT / "docs/scenes").glob("[0-9][0-9]-*")):
    t = re.sub(r"\]\([^)]*\)|<[^>]+>|[\[\]*]", "", p.read_text(encoding="utf-8"))
    hits = [(m[1], m[2], m[3], m[0]) for m in re.finditer(rf"Scene (\d+) \((?:[^()]{{0,40}}?[ ,;])?{V}[^()]{{0,30}}\)", t)]
    hits += [(m[3], m[1], m[2], m[0]) for m in re.finditer(rf"(?<![A-Za-z] )(?<!\d){V}(?:[–-][\d:]+)? \(Scene (\d+)\)", t)]
    for n, c, v, s in hits:
        r = rng.get(int(n))
        if r and int(c) <= 24 and not (r[0] <= (int(c), int(v)) <= r[1]):
            right = [k for k, x in rng.items() if x[0] <= (int(c), int(v)) <= x[1]]
            print(f"{p.name}: \"{s[:90]}\" -> verse is in Scene {right[0] if right else '?'}"); bad += 1
print(bad, "mismatched scene references")
