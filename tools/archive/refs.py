"""Parse scripture references and the project's data files."""
import csv
import re
from pathlib import Path

from sword import OSIS, VERSE_COUNTS

ROOT = Path(__file__).resolve().parents[2]

# Short names used in our data files (OSIS codes) -> KJV book names used by pysword.
BOOK = dict(OSIS)

# Abbreviations used inside the Treasury of Scripture Knowledge module.
TSK_ABBR = {
    "Ge": "Genesis", "Ex": "Exodus", "Le": "Leviticus", "Nu": "Numbers", "De": "Deuteronomy",
    "Jos": "Joshua", "Jud": "Judges", "Jdg": "Judges", "Ru": "Ruth", "1Sa": "I Samuel", "2Sa": "II Samuel",
    "1Ki": "I Kings", "2Ki": "II Kings", "1Ch": "I Chronicles", "2Ch": "II Chronicles", "Ezr": "Ezra",
    "Ne": "Nehemiah", "Es": "Esther", "Job": "Job", "Ps": "Psalms", "Pr": "Proverbs", "Ec": "Ecclesiastes",
    "So": "Song of Solomon", "Isa": "Isaiah", "Jer": "Jeremiah", "La": "Lamentations", "Eze": "Ezekiel",
    "Da": "Daniel", "Ho": "Hosea", "Joe": "Joel", "Am": "Amos", "Ob": "Obadiah", "Jon": "Jonah",
    "Mic": "Micah", "Na": "Nahum", "Hab": "Habakkuk", "Zep": "Zephaniah", "Hag": "Haggai",
    "Zec": "Zechariah", "Mal": "Malachi",
    "Mt": "Matthew", "Mr": "Mark", "Lu": "Luke", "Joh": "John", "Ac": "Acts", "Ro": "Romans",
    "1Co": "I Corinthians", "2Co": "II Corinthians", "Ga": "Galatians", "Eph": "Ephesians",
    "Php": "Philippians", "Col": "Colossians", "1Th": "I Thessalonians", "2Th": "II Thessalonians",
    "1Ti": "I Timothy", "2Ti": "II Timothy", "Tit": "Titus", "Phm": "Philemon", "Heb": "Hebrews",
    "Jas": "James", "1Pe": "I Peter", "2Pe": "II Peter", "1Jo": "I John", "2Jo": "II John",
    "3Jo": "III John", "Jude": "Jude", "Re": "Revelation of John",
}


def expand(book, ref):
    """'6:5-7:23' -> list of (chapter, verse) in KJV versification."""
    m = re.fullmatch(r"(\d+):(\d+)(?:-(?:(\d+):)?(\d+))?", ref.strip())
    if not m:
        raise ValueError(f"bad ref {book} {ref}")
    c1, v1 = int(m[1]), int(m[2])
    c2 = int(m[3]) if m[3] else c1
    v2 = int(m[4]) if m[4] else v1
    out = []
    counts = VERSE_COUNTS[book]
    for c in range(c1, c2 + 1):
        start = v1 if c == c1 else 1
        end = v2 if c == c2 else counts[c - 1]
        out.extend((c, v) for v in range(start, min(end, counts[c - 1]) + 1))
    return out


def parse_osis(ref):
    """'Isa 52:13-53:12' -> (KJV book name, 'Isa', '52:13-53:12')."""
    code, rest = ref.strip().split(" ", 1)
    return BOOK[code], code, rest


def load_tsv(name):
    with open(ROOT / "data" / name, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f, delimiter="\t"))


def parse_tsk(text, home_book):
    """Pull (book, chapter, verse) refs out of a TSK entry; refs with no book belong to home_book."""
    found = set()
    for line in text.splitlines():
        book = home_book
        chapter = None
        for seg in re.split(r";", line):
            seg = seg.strip().lstrip("*").strip()
            m = re.match(r"^(\d?[A-Z][a-z]+)\s+(.*)$", seg)
            if m and m[1] in TSK_ABBR:
                book, seg = TSK_ABBR[m[1]], m[2]
            elif m:
                continue  # a word, not a reference
            for part in seg.split(","):
                part = part.strip()
                mm = re.match(r"^(?:(\d+):)?(\d+)(?:-(\d+))?$", part)
                if not mm:
                    continue
                if mm[1]:
                    chapter = int(mm[1])
                if chapter is None:
                    continue
                v1 = int(mm[2])
                v2 = int(mm[3]) if mm[3] else v1
                for v in range(v1, v2 + 1):
                    found.add((book, chapter, v))
    return found
