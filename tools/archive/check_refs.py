"""Cross-check data/luke-ot-references.tsv against the Treasury of Scripture Knowledge.

For each row, a link is "verse" supported if TSK (at the Luke verses, or at the OT verses)
cites the other side at verse level, "chapter" if it only cites the same chapter, else "none".
Writes data/luke-ot-references.check.tsv.
"""
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from refs import ROOT, expand, load_tsv, parse_osis, parse_tsk  # noqa: E402
from sword import SwordCommentary  # noqa: E402

RAW = ROOT / "archive" / "_raw"
tsk = SwordCommentary(str(RAW / "sword" / "TSK.zip"))
COMMENTARIES = {n: SwordCommentary(str(RAW / "sword" / f"{n}.zip")) for n in ("MHC", "JFB", "Clarke", "Barnes", "RWP")}

# How commentators write each OT book's name.
NAMES = {
    "Genesis": "Gen|Ge|Genesis", "Exodus": "Exod|Ex|Exodus", "Leviticus": "Lev|Le|Leviticus",
    "Numbers": "Num|Nu|Numb|Numbers", "Deuteronomy": "Deut|De|Deuteronomy", "Joshua": "Josh|Jos|Joshua",
    "Judges": "Judg|Jud|Jdg|Judges", "Ruth": "Ruth|Ru", "I Samuel": "1 ?Sam|1 ?Sa|1 Samuel|I Samuel",
    "II Samuel": "2 ?Sam|2 ?Sa|2 Samuel|II Samuel", "I Kings": "1 ?Kgs|1 ?Ki|1 ?Kings|I Kings",
    "II Kings": "2 ?Kgs|2 ?Ki|2 ?Kings|II Kings", "I Chronicles": "1 ?Chr|1 ?Ch|1 Chronicles",
    "II Chronicles": "2 ?Chr|2 ?Ch|2 Chronicles", "Nehemiah": "Neh|Ne|Nehemiah", "Job": "Job",
    "Psalms": "Ps|Psa|Psalm|Psalms", "Proverbs": "Prov|Pr|Proverbs", "Ecclesiastes": "Eccl|Ec|Eccles|Ecclesiastes",
    "Isaiah": "Isa|Is|Isaiah", "Jeremiah": "Jer|Jeremiah", "Ezekiel": "Ezek|Eze|Ezekiel",
    "Daniel": "Dan|Da|Daniel", "Hosea": "Hos|Ho|Hosea", "Joel": "Joel|Joe", "Amos": "Amos|Am",
    "Jonah": "Jonah|Jon", "Micah": "Mic|Micah", "Habakkuk": "Hab|Habakkuk", "Haggai": "Hag|Haggai",
    "Zechariah": "Zech|Zec|Zechariah", "Malachi": "Mal|Malachi",
}


def roman(n):
    vals = [(100, "c"), (90, "xc"), (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    s = ""
    for v, r in vals:
        while n >= v:
            s, n = s + r, n - v
    return s


def commentary_mentions(book, chapters, luke):
    """Which commentaries, in their notes on these Luke verses (or up to 6 verses before,
    to catch notes written on a whole section), cite this OT book and chapter."""
    names = NAMES.get(book, re.escape(book))
    nums = "|".join(sorted({str(c) for c in chapters} | {roman(c) for c in chapters}, key=len, reverse=True))
    pat = re.compile(rf"\b(?:{names})\.?\s*(?:{nums})\b", re.I)
    first = min(luke)
    verses = set(luke) | {("Luke", first[1], v) for v in range(max(1, first[2] - 6), first[2])}
    hits = []
    for name, mod in COMMENTARIES.items():
        text = " ".join(mod.entry("Luke", c, v) for _b, c, v in sorted(verses))
        if pat.search(text):
            hits.append(name)
    return hits


def main():
    rows = load_tsv("luke-ot-references.tsv")
    out = []
    counts = {"verse": 0, "chapter": 0, "none": 0}
    for r in rows:
        book, _code, rng = parse_osis(r["ot"])
        ot = {(book, c, v) for c, v in expand(book, rng)}
        luke = {("Luke", c, v) for c, v in expand("Luke", r["luke"])}
        cited = set()
        for _b, c, v in luke:
            cited |= parse_tsk(tsk.entry("Luke", c, v), "Luke")
        back = set()
        for b, c, v in list(ot)[:200]:
            back |= parse_tsk(tsk.entry(b, c, v), b)
        if cited & ot or back & luke:
            level = "verse"
        elif {(b, c) for b, c, _ in cited} & {(b, c) for b, c, _ in ot} or \
                {(b, c) for b, c, _ in back} & {(b, c) for b, c, _ in luke}:
            level = "chapter"
        else:
            level = "none"
        counts[level] += 1
        named = commentary_mentions(book, {c for _b, c, _v in ot}, luke)
        out.append({**r, "tsk": level, "commentaries": ",".join(named)})
    with open(ROOT / "data" / "luke-ot-references.check.tsv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()), delimiter="\t")
        w.writeheader()
        w.writerows(out)
    print("TSK:", counts)
    print("commentary-only support:", sum(1 for r in out if r["tsk"] == "none" and r["commentaries"]))
    for r in out:
        if r["tsk"] == "none" and not r["commentaries"]:
            print("UNSUPPORTED", r["luke"], r["ot"], r["kind"], r["prophecy"], r["note"][:60])


if __name__ == "__main__":
    main()
