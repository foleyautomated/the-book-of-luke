"""Build the consolidated archive from archive/_raw.

Produces:
  archive/luke/text/            Luke in WEB, KJV and Greek (Majority Text)
  archive/luke/commentary/      Commentary on Luke only (verse-keyed and full-text)
  archive/old-testament/        One file per OT book Luke draws on: Luke's uses, WEB + LXX text,
                                and commentary on just those passages
  archive/context/              Background books, trimmed to Luke-relevant parts
  docs/prophecy-index.md        Generated from data/*.tsv
  docs/ot-books.md              Generated from data/*.tsv

Run from the repo root:  python tools/archive/build.py
"""
import csv
import hashlib
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from refs import ROOT, expand, load_tsv, parse_osis  # noqa: E402
from sword import KJV, VERSE_COUNTS, SwordCommentary  # noqa: E402
from usfm import USFM, UsfmBible  # noqa: E402

RAW = ROOT / "archive" / "_raw"
OUT = ROOT / "archive"
DOCS = ROOT / "docs"

OT_ORDER = [b[0] for b in KJV["ot"]]
OSIS_OF = {b[0]: b[1] for t in ("ot", "nt") for b in KJV[t]}

WEB = UsfmBible(RAW / "bible" / "web-usfm.zip")
KJVB = UsfmBible(RAW / "bible" / "kjv-usfm.zip")
LXX = UsfmBible(RAW / "bible" / "brenton-lxx-english-usfm.zip")
GRK = UsfmBible(RAW / "bible" / "greek-majority-text-usfm.zip")

# Public-domain verse-keyed modules. (RWP's module carries a non-commercial license, so we use the
# public-domain 1930 print scan of Robertson instead.)
MODULES = {
    "Matthew Henry": "MHC",
    "Jamieson-Fausset-Brown": "JFB",
    "Adam Clarke": "Clarke",
    "Albert Barnes": "Barnes",
}
SWORD = {name: SwordCommentary(str(RAW / "sword" / f"{code}.zip")) for name, code in MODULES.items()}
CATENA = SwordCommentary(str(RAW / "sword" / "Catena.zip"))
TSK = SwordCommentary(str(RAW / "sword" / "TSK.zip"))

KIND_LABEL = {
    "quote": "Quotation", "fulfil": "Fulfillment", "allusion": "Allusion", "figure": "Person or event named",
    "law": "Law or custom", "pattern": "Narrative pattern", "echo": "Possible echo",
}
PROPHECY_LABEL = {
    "explicit": "Explicit fulfillment", "messianic": "Messianic prophecy", "type": "Type / foreshadowing",
    "judgment": "Judgment prophecy",
}


# --------------------------------------------------------------------------- helpers

def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.rstrip() + "\n", encoding="utf-8")


def slug(name):
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def ref_label(book, rng):
    names = {"I Samuel": "1 Samuel", "II Samuel": "2 Samuel", "I Kings": "1 Kings", "II Kings": "2 Kings",
             "I Chronicles": "1 Chronicles", "II Chronicles": "2 Chronicles", "Psalms": "Psalm"}
    return f"{names.get(book, book)} {rng}"


def book_title(book):
    return {"I Samuel": "1 Samuel", "II Samuel": "2 Samuel", "I Kings": "1 Kings", "II Kings": "2 Kings",
            "I Chronicles": "1 Chronicles", "II Chronicles": "2 Chronicles"}.get(book, book)


def quote(text):
    return "\n".join("> " + line if line.strip() else ">" for line in text.strip().splitlines())


# --------------------------------------------------------------------------- versification: English -> Hebrew/LXX

def eng_to_heb(book, c, v):
    """English verse -> Hebrew (MT) verse, for the places Luke's passages need. Returns (c, v)."""
    if book == "Exodus":
        if c == 8:
            return (7, v + 25) if v <= 4 else (8, v - 4)
        if c == 22:
            return (21, 37) if v == 1 else (22, v - 1)
    if book == "Deuteronomy" and c == 22 and v == 30:
        return (23, 1)
    if book == "Deuteronomy" and c == 23:
        return (23, v + 1)
    if book == "I Samuel" and c == 21:
        return (21, v + 1)
    if book == "Isaiah" and c == 9:
        return (8, 23) if v == 1 else (9, v - 1)
    if book == "Jeremiah" and c == 9:
        return (8, 23) if v == 1 else (9, v - 1)
    if book == "Ezekiel":
        if c == 20 and v >= 45:
            return (21, v - 44)
        if c == 21:
            return (21, v + 5)
    if book == "Hosea":
        if c == 1 and v >= 10:
            return (2, v - 9)
        if c == 2:
            return (2, v + 2)
    if book == "Joel":
        if c == 2 and v >= 28:
            return (3, v - 27)
        if c == 3:
            return (4, v)
    if book == "Jonah":
        if c == 1 and v == 17:
            return (2, 1)
        if c == 2:
            return (2, v + 1)
    if book == "Micah" and c == 5:
        return (4, 14) if v == 1 else (5, v - 1)
    if book == "Malachi" and c == 4:
        return (3, v + 18)
    return (c, v)


def psalm_mt_to_lxx(c, v):
    if c <= 8 or c >= 148:
        return c
    if c in (9, 10):
        return 9
    if c <= 113:
        return c - 1
    if c in (114, 115):
        return 113
    if c == 116:
        return 114 if v <= 9 else 115
    if c <= 146:
        return c - 1
    return 146 if v <= 11 else 147


JER_LXX = {25: 32, 26: 33, 27: 34, 28: 35, 29: 36, 30: 37, 31: 38, 32: 39, 33: 40, 34: 41, 35: 42,
           36: 43, 37: 44, 38: 45, 39: 46, 40: 47, 41: 48, 42: 49, 43: 50, 44: 51, 46: 26, 47: 29,
           48: 31, 49: 30, 50: 27, 51: 28}


def lxx_passage(book, verses):
    """Return (note, [(label, text)]) for the Greek OT (Brenton's English) of an English-numbered passage."""
    code = "DAG" if book == "Daniel" else USFM[book]  # Brenton's Daniel file is the Greek-order "DAG"
    if book == "Nehemiah":  # LXX 2 Esdras = Ezra 1-10 + Nehemiah as chapters 11-23
        code, verses = "EZR", [(c + 10, v) for c, v in verses]
        note = "Brenton prints Nehemiah as 2 Esdras 11–23."
        return note, [(f"{c}:{v}", LXX.verse(code, c, v)) for c, v in verses if LXX.verse(code, c, v)]
    if book == "Psalms" or (book == "Jeremiah" and any(c >= 25 for c, _ in verses)):
        # Numbering differs by chapter and by verse (titles count as verses): show whole LXX chapters.
        chapters = []
        for c, v in verses:
            hc, hv = eng_to_heb(book, c, v)
            lc = psalm_mt_to_lxx(hc, hv) if book == "Psalms" else JER_LXX.get(hc, hc)
            if lc not in chapters:
                chapters.append(lc)
        out = []
        for lc in chapters:
            for v, t in LXX.chapter(code, lc).items():
                out.append((f"{lc}:{v}", t))
        word = "Psalm" if book == "Psalms" else "Jeremiah"
        note = (f"The Greek OT numbers this differently ({word} {', '.join(map(str, chapters))} in the LXX); "
                "the whole LXX chapter is shown.")
        return note, out
    out, shifted = [], False
    for c, v in verses:
        hc, hv = eng_to_heb(book, c, v)
        shifted |= (hc, hv) != (c, v)
        t = LXX.verse(code, hc, hv)
        if t:
            out.append((f"{hc}:{hv}", t))
    note = "LXX verse numbers follow the Hebrew text, which differs from English here." if shifted else ""
    return note, out


# --------------------------------------------------------------------------- commentary dumping

class Deduper:
    """Avoid repeating a long section-comment that a module attaches to several verses."""

    def __init__(self):
        self.seen = {}

    def check(self, key_label, text):
        h = hashlib.sha1(text.encode()).hexdigest()
        if h in self.seen:
            return self.seen[h]
        self.seen[h] = key_label
        return None


def commentary_block(book, verses, dedupers, heading_level="####"):
    """Markdown with each module's notes on the given verses."""
    parts = []
    for name, mod in SWORD.items():
        notes = []
        for c, v in verses:
            text = mod.entry(book, c, v)
            if not text:
                continue
            label = f"{book_title(book)} {c}:{v}"
            prev = dedupers[name].check(label, text)
            if prev and prev != label:
                notes.append(f"*{label}: same note as {prev}, above.*")
            elif not prev:
                notes.append(f"**{c}:{v}**\n\n{text}")
        if notes:
            parts.append(f"{heading_level} {name}\n\n" + "\n\n".join(notes))
    return "\n\n".join(parts)


def tsk_block(book, verses):
    lines = []
    for c, v in verses:
        t = TSK.entry(book, c, v)
        if t:
            lines.append(f"**{c}:{v}** " + "; ".join(l.strip() for l in t.splitlines() if l.strip()))
    return "\n\n".join(lines)


# --------------------------------------------------------------------------- Luke

def build_luke():
    base = OUT / "luke"
    # Bible text
    for name, bible, code, title in [
        ("web", WEB, "LUK", "World English Bible (public domain)"),
        ("kjv", KJVB, "LUK", "King James Version (public domain outside the UK)"),
        ("greek-majority-text", GRK, "LUK", "Greek New Testament, Byzantine Majority Text (public domain)"),
    ]:
        lines = [f"# Luke: {title}", ""]
        for ch in range(1, 25):
            lines += [f"## Luke {ch}", ""]
            for v, t in bible.chapter(code, ch).items():
                lines.append(f"**{ch}:{v}** {t}  ")
            lines.append("")
        write(base / "text" / f"{name}.md", "\n".join(lines))

    # Verse-keyed commentaries
    for name, mod in list(SWORD.items()) + [("Catena Aurea (Aquinas)", CATENA)]:
        dd = Deduper()
        lines = [f"# {name} on Luke", "", "Extracted from the public-domain CrossWire SWORD module. "
                 "Each note is filed under the first verse it covers.", ""]
        intro = mod.book_intro("Luke")
        if intro:
            lines += ["## Introduction to Luke", "", intro, ""]
        for ch in range(1, 25):
            ch_lines = []
            ci = mod.chapter_intro("Luke", ch)
            if ci:
                ch_lines += [ci, ""]
            for v in range(1, VERSE_COUNTS["Luke"][ch - 1] + 1):
                t = mod.entry("Luke", ch, v)
                if t and not dd.check(f"{ch}:{v}", t):
                    ch_lines += [f"### Luke {ch}:{v}", "", t, ""]
            if ch_lines:
                lines += [f"## Luke {ch}", ""] + ch_lines
        write(base / "commentary" / f"{slug(name)}.md", "\n".join(lines))

    lines = ["# Treasury of Scripture Knowledge: Luke", "",
             "Cross-references for every verse of Luke. References without a book name point to Luke.", ""]
    for ch in range(1, 25):
        lines += [f"## Luke {ch}", "", tsk_block("Luke", [(ch, v) for v in range(1, VERSE_COUNTS["Luke"][ch - 1] + 1)]), ""]
    write(base / "commentary" / "treasury-of-scripture-knowledge.md", "\n".join(lines))

    # Full-text commentaries that are about Luke (or the Synoptic Gospels) as a whole
    src = RAW / "commentaries"
    for f in ["plummer-icc-luke.txt", "farrar-cambridge-luke.txt", "godet-luke-vol1.txt", "godet-luke-vol2.txt",
              "robertson-word-pictures-luke.txt", "calvin-harmony-vol1.txt", "calvin-harmony-vol2.txt",
              "calvin-harmony-vol3.txt"]:
        shutil.copyfile(src / f, base / "commentary" / f)
    bruce = (src / "bruce-expositors-greek-testament-vol1.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    # Luke runs from its title, "TO KATA AOYKAN" (line 63556; "AOTKAN" in the OCR), to the John introduction (line 91517).
    start = next(i for i, l in enumerate(bruce) if "TO KATA AOTKAN" in l)
    write(base / "commentary" / "bruce-expositors-greek-testament-luke.txt", "\n".join(bruce[start:91516]))


# --------------------------------------------------------------------------- Old Testament

def merged_passages(rows):
    """Group reference rows by OT book; merge overlapping or touching ranges into passages."""
    by_book = defaultdict(list)
    for r in rows:
        book, _code, rng = parse_osis(r["ot"])
        vs = expand(book, rng)
        by_book[book].append((vs[0], vs[-1], r))
    passages = {}
    for book, items in by_book.items():
        items.sort(key=lambda x: (x[0], x[1]))
        merged = []
        for start, end, r in items:
            if merged and start <= next_verse(book, merged[-1]["end"]):
                merged[-1]["end"] = max(merged[-1]["end"], end)
                merged[-1]["rows"].append(r)
            else:
                merged.append({"start": start, "end": end, "rows": [r]})
        passages[book] = merged
    return passages


def next_verse(book, cv):
    c, v = cv
    return (c, v + 1) if v < VERSE_COUNTS[book][c - 1] else (c + 1, 1)


def verses_between(book, start, end):
    (c1, v1), (c2, v2) = start, end
    return expand(book, f"{c1}:{v1}-{c2}:{v2}" if c1 != c2 else f"{c1}:{v1}-{v2}")


def range_text(start, end):
    (c1, v1), (c2, v2) = start, end
    if (c1, v1) == (c2, v2):
        return f"{c1}:{v1}"
    return f"{c1}:{v1}-{v2}" if c1 == c2 else f"{c1}:{v1}-{c2}:{v2}"


def build_ot(rows):
    passages = merged_passages(rows)
    base = OUT / "old-testament"
    if base.exists():
        shutil.rmtree(base)
    index = ["# Old Testament Passages Used in Luke", "",
             "One file per Old Testament book that Luke quotes, alludes to or draws on. Each file has:", "",
             "1. the commentators' introductions to the book,",
             "2. every passage Luke uses, with how and where Luke uses it,",
             "3. that passage in the World English Bible and in the Greek Old Testament (Brenton's English), "
             "the Bible Luke's readers knew, and",
             "4. commentary (Henry, Jamieson-Fausset-Brown, Clarke, Barnes) and cross-references on just those verses.",
             "", "| Book | Passages | Links to Luke | Fulfillment links |", "|---|---|---|---|"]
    for n, book in enumerate(OT_ORDER, start=1):
        if book not in passages:
            continue
        fname = f"{n:02d}-{slug(book_title(book))}.md"
        plist = passages[book]
        nrows = sum(len(p["rows"]) for p in plist)
        nful = sum(1 for p in plist for r in p["rows"] if r["prophecy"] in ("explicit", "messianic"))
        index.append(f"| [{book_title(book)}]({fname}) | {len(plist)} | {nrows} | {nful} |")
        dedupers = defaultdict(Deduper)
        out = [f"# {book_title(book)} in the Gospel of Luke", ""]
        out += ["## Passages Luke uses", "", "| Passage | Luke | How |", "|---|---|---|"]
        for p in plist:
            luke_refs = ", ".join(sorted({r["luke"] for r in p["rows"]}, key=lambda s: [int(x) for x in re.findall(r"\d+", s)]))
            kinds = ", ".join(sorted({KIND_LABEL[r["kind"]] for r in p["rows"]}))
            out.append(f"| {range_text(p['start'], p['end'])} | {luke_refs} | {kinds} |")
        out.append("")
        intros = []
        for name, mod in SWORD.items():
            t = mod.book_intro(book)
            if t:
                intros.append(f"### {name}\n\n{t}")
        if intros:
            out += ["## Introductions to the book", ""] + intros + [""]
        for p in plist:
            vs = verses_between(book, p["start"], p["end"])
            out += [f"## {ref_label(book_title(book), range_text(p['start'], p['end']))}", "", "**Used in Luke:**", ""]
            for r in p["rows"]:
                tag = KIND_LABEL[r["kind"]] + (f", {PROPHECY_LABEL[r['prophecy']].lower()}" if r["prophecy"] else "")
                out.append(f"- **Luke {r['luke']}** ({r['ot']}; {tag}): {r['note']}")
            out += ["", "### World English Bible", ""]
            out += [quote("\n".join(f"**{c}:{v}** {WEB.verse(USFM[book], c, v)}" for c, v in vs))]
            note, lxx = lxx_passage(book, vs)
            if lxx:
                out += ["", "### Greek Old Testament (Brenton's English Septuagint, 1844)", ""]
                if note:
                    out += [f"*{note}*", ""]
                out += [quote("\n".join(f"**{lbl}** {t}" for lbl, t in lxx))]
            com = commentary_block(book, vs, dedupers)
            if com:
                out += ["", "### Commentary", "", com]
            tsk = tsk_block(book, vs)
            if tsk:
                out += ["", "### Cross-references (Treasury of Scripture Knowledge)", "", tsk]
            out.append("")
        write(base / fname, "\n".join(out))
    write(base / "README.md", "\n".join(index))
    return passages


# --------------------------------------------------------------------------- context books

def lines_of(path):
    return path.read_text(encoding="utf-8", errors="replace").splitlines()


def build_context():
    src, dst = RAW / "context", OUT / "context"
    if dst.exists():
        shutil.rmtree(dst)
    dst.mkdir(parents=True)
    # Kept whole: each is about the Gospels, Luke, or the land and Temple where Luke's scenes happen.
    for f in ["edersheim-life-and-times.txt", "edersheim-the-temple.txt", "edersheim-jewish-social-life.txt",
              "ramsay-was-christ-born-at-bethlehem.txt", "ramsay-luke-the-physician.txt",
              "hobart-medical-language-of-luke.txt", "smith-historical-geography-holy-land.txt"]:
        shutil.copyfile(src / f, dst / f)
    ant = lines_of(src / "josephus-antiquities.txt")
    # Books XIV-XVIII and XX: Herod's rise, his reign and death, Archelaus, the census, Pilate,
    # John the Baptist, Herod Antipas, and the governors before the war.
    write(dst / "josephus-antiquities-books-14-18-20.txt",
          "\n".join(["Josephus, Antiquities of the Jews (Whiston), Books XIV-XVIII and XX only.", ""]
                    + ant[32634:44954] + ant[47030:48631]))
    war = lines_of(src / "josephus-jewish-war.txt")
    # Books I-II (Herod to the outbreak of war) and V-VII (siege and fall of Jerusalem, AD 70).
    write(dst / "josephus-jewish-war-books-1-2-5-7.txt",
          "\n".join(["Josephus, The Wars of the Jews (Whiston), Books I-II and V-VII only.", ""]
                    + war[552:9318] + war[14481:21419]))
    sch = lines_of(src / "schaff-history-church-vol1.txt")
    write(dst / "schaff-history-church-luke-sections.txt",
          "\n".join(["Philip Schaff, History of the Christian Church, vol. 1: §§15-19 (Jesus Christ), "
                     "§§38-39 (destruction of Jerusalem), §§77-79 (the Gospels), §82 (Luke).", ""]
                    + sch[4464:8182] + sch[17214:17761] + sch[25043:26898] + sch[28464:29650]))
    build_easton(src / "eastons-bible-dictionary.txt", dst / "eastons-bible-dictionary-luke.md")


def build_easton(path, out_path):
    """Keep Easton's entries whose headword appears in Luke (KJV) or in an OT passage Luke uses."""
    text = path.read_text(encoding="utf-8", errors="replace")
    # CCEL plain text: each headword is indented 3 spaces; its body is indented 10.
    entries = re.split(r"\n(?=   \S)", text)
    corpus = " ".join(KJVB.book("LUK").values()) + " " + " ".join(WEB.book("LUK").values())
    words = set(re.findall(r"[A-Za-z][a-z]+", corpus.lower()))
    kept = []
    for e in entries:
        head = e.strip().split("\n", 1)[0].strip()
        if not head or len(e) < 40:
            continue
        key = head.lower().split(",")[0].strip()
        body = e.strip().split("\n", 1)[1] if "\n" in e.strip() else ""
        in_luke = re.findall(r"[a-z]+", key) and all(w in words for w in re.findall(r"[a-z]+", key))
        cites_luke = re.search(r"\bLuke \d", body)
        if in_luke or cites_luke:
            kept.append(f"## {head}\n\n" + e.strip().split("\n", 1)[1].strip())
    write(out_path, "# Easton's Bible Dictionary (1897): entries for words found in Luke\n\n" + "\n\n".join(kept))
    return len(kept)


# --------------------------------------------------------------------------- docs

def luke_key(s):
    return [int(x) for x in re.findall(r"\d+", s)][:2]


def build_docs(rows, preds, passages):
    check = {}
    cpath = ROOT / "data" / "luke-ot-references.check.tsv"
    if cpath.exists():
        with open(cpath, encoding="utf-8") as f:
            for r in csv.DictReader(f, delimiter="\t"):
                check[(r["luke"], r["ot"])] = r

    # Sources found while writing the scene studies, which the automatic check does not see.
    found = {(r["luke"], r["ot"]): r["sources"] for r in load_tsv("luke-ot-references.sources.tsv")}

    def support(r):
        c = check.get((r["luke"], r["ot"]))
        if not c:
            return ""
        bits = []
        if c["tsk"] != "none":
            bits.append("TSK")
        if c["commentaries"]:
            bits.append(c["commentaries"].replace(",", ", "))
        if (r["luke"], r["ot"]) in found:
            bits.append(found[(r["luke"], r["ot"])])
        return "; ".join(bits) if bits else "not yet sourced"

    out = ["# Prophecies Luke Fulfills", "",
           "Generated from [data/luke-ot-references.tsv](../data/luke-ot-references.tsv) and "
           "[data/luke-predictions.tsv](../data/luke-predictions.tsv). To change it, edit the data files and "
           "run `python tools/archive/build.py`.", "",
           "**Tiers**", "",
           "- **Explicit fulfillment**: Luke, Jesus or an angel says outright that Scripture is being, or must be, fulfilled, and the passage can be identified.",
           "- **Messianic prophecy**: an Old Testament promise about the Messiah that Luke's story takes up, even where Luke does not cite it. Many are cited explicitly elsewhere in the New Testament. \"Fulfillment\" in the How column means the story shows it happening; \"Allusion\" means the link is looser, or the promise is still to come in full.",
           "- **Type / foreshadowing**: an Old Testament person, event or institution that prefigures Jesus (Elijah, the Passover lamb, the ark).",
           "- **Judgment prophecy**: Old Testament warnings about Jerusalem that Jesus applies to the destruction of AD 70.",
           "",
           "The **Support** column says which archive sources make the same link: **TSK** is the "
           "*Treasury of Scripture Knowledge*; the others are the commentaries (MHC = Matthew Henry). "
           "Names with no abbreviation were found while writing the scene studies.", "",
           "**Possible echoes** are listed last, outside the tiers. The wording or theme is similar, but no "
           "commentator in the archive firmly ties the passage to Luke's verse (some have only a bare "
           "cross-reference), or the sources doubt the link. Do not teach them as prophecy "
           "or as Luke's meaning.", ""]
    for tier in ("explicit", "messianic", "type", "judgment"):
        tier_rows = sorted((r for r in rows if r["prophecy"] == tier), key=lambda r: luke_key(r["luke"]))
        out += [f"## {PROPHECY_LABEL[tier]} ({len(tier_rows)})", "", "| Luke | Old Testament | How | What is fulfilled | Support |", "|---|---|---|---|---|"]
        for r in tier_rows:
            out.append(f"| {r['luke']} | {r['ot']} | {KIND_LABEL[r['kind']]} | {r['note']} | {support(r)} |")
        out.append("")
    echoes = sorted((r for r in rows if r["kind"] == "echo"), key=lambda r: luke_key(r["luke"]))
    out += [f"## Possible echoes ({len(echoes)})", "", "| Luke | Old Testament | Similarity |", "|---|---|---|"]
    out += [f"| {r['luke']} | {r['ot']} | {r['note']} |" for r in echoes] + [""]
    where_label = {"luke": "Fulfilled within Luke", "acts": "Fulfilled in Acts", "history": "Fulfilled in later history",
                   "future": "Still future, or beyond history"}
    out += ["## Predictions made inside Luke", "",
            "These are predictions spoken by angels, prophets and Jesus himself in Luke, and where each one comes true. "
            "Luke wrote before AD 70 (see [dating.md](dating.md)), so the predictions of Jerusalem's fall were made "
            "before it happened.", ""]
    for w in ("luke", "acts", "history", "future"):
        ps = [p for p in preds if p["where"] == w]
        out += [f"### {where_label[w]} ({len(ps)})", "", "| Luke | Speaker | Prediction | Fulfillment |", "|---|---|---|---|"]
        out += [f"| {p['given']} | {p['speaker']} | {p['prediction']} | {p['fulfilled']} |" for p in ps]
        out.append("")
    write(DOCS / "prophecy-index.md", "\n".join(out))

    # Book-by-book overview
    out = ["# Old Testament Books in Luke", "",
           "This is the outline for the book-by-book study: every Old Testament book Luke draws on, "
           "in canonical order, and what Luke takes from it. Source material for each book is in "
           "[archive/old-testament/](../archive/old-testament/README.md).", "",
           "| Book | Links | Quotes | Fulfillments | Most important uses |", "|---|---|---|---|---|"]
    detail = []
    for n, book in enumerate(OT_ORDER, start=1):
        if book not in passages:
            continue
        brows = [r for p in passages[book] for r in p["rows"]]
        q = sum(1 for r in brows if r["kind"] == "quote")
        f_ = sum(1 for r in brows if r["prophecy"] in ("explicit", "messianic"))
        rank = {"explicit": 0, "messianic": 1, "type": 2, "judgment": 3, "": 4}
        top = sorted(brows, key=lambda r: (rank[r["prophecy"]], r["kind"] != "quote", luke_key(r["luke"])))[:3]
        tops = "; ".join(f"{r['ot'].split(' ', 1)[1]} → Luke {r['luke']}" for r in top)
        fname = f"{n:02d}-{slug(book_title(book))}.md"
        out.append(f"| [{book_title(book)}](../archive/old-testament/{fname}) | {len(brows)} | {q} | {f_} | {tops} |")
        detail += [f"## {book_title(book)}", ""]
        for r in sorted(brows, key=lambda r: [int(x) for x in re.findall(r"\d+", r["ot"].split(" ", 1)[1])][:2]):
            tag = KIND_LABEL[r["kind"]] + (f", {PROPHECY_LABEL[r['prophecy']].lower()}" if r["prophecy"] else "")
            detail.append(f"- **{r['ot']}** → Luke {r['luke']} ({tag}): {r['note']}")
        detail.append("")
    write(DOCS / "ot-books.md", "\n".join(out + [""] + detail))


def main():
    rows = load_tsv("luke-ot-references.tsv")
    preds = load_tsv("luke-predictions.tsv")
    build_luke()
    passages = build_ot(rows)
    build_context()
    build_docs(rows, preds, passages)
    print("done:", len(rows), "references,", len(preds), "predictions,", len(passages), "OT books")


if __name__ == "__main__":
    main()
