"""Read verses from eBible.org USFM zip files."""
import re
import zipfile
from functools import lru_cache

# KJV book names (pysword) -> USFM book codes.
USFM = {
    "Genesis": "GEN", "Exodus": "EXO", "Leviticus": "LEV", "Numbers": "NUM", "Deuteronomy": "DEU",
    "Joshua": "JOS", "Judges": "JDG", "Ruth": "RUT", "I Samuel": "1SA", "II Samuel": "2SA",
    "I Kings": "1KI", "II Kings": "2KI", "I Chronicles": "1CH", "II Chronicles": "2CH", "Ezra": "EZR",
    "Nehemiah": "NEH", "Esther": "EST", "Job": "JOB", "Psalms": "PSA", "Proverbs": "PRO",
    "Ecclesiastes": "ECC", "Song of Solomon": "SNG", "Isaiah": "ISA", "Jeremiah": "JER",
    "Lamentations": "LAM", "Ezekiel": "EZK", "Daniel": "DAN", "Hosea": "HOS", "Joel": "JOL",
    "Amos": "AMO", "Obadiah": "OBA", "Jonah": "JON", "Micah": "MIC", "Nahum": "NAM",
    "Habakkuk": "HAB", "Zephaniah": "ZEP", "Haggai": "HAG", "Zechariah": "ZEC", "Malachi": "MAL",
    "Luke": "LUK",
}


def clean(text):
    text = re.sub(r"\\f .*?\\f\*", "", text)          # footnotes
    text = re.sub(r"\\x .*?\\x\*", "", text)          # cross references
    text = re.sub(r"\\\+?w ([^|\\]*)\|[^\\]*\\\+?w\*", r"\1", text)  # \w word|strong="..."\w*
    text = re.sub(r"\\\+?[a-z]+\d?\*?", "", text)      # any other marker
    return re.sub(r"\s+", " ", text).strip()


class UsfmBible:
    def __init__(self, zip_path):
        self.zip = zipfile.ZipFile(zip_path)
        self.names = [n for n in self.zip.namelist() if n.lower().endswith((".usfm", ".sfm"))]

    def _file(self, code):
        for n in self.names:
            base = n.rsplit("/", 1)[-1]
            if re.match(rf"^\d+-{code}", base):
                return n
        return None

    @lru_cache(maxsize=None)
    def book(self, code):
        """{(chapter, verse): text}"""
        name = self._file(code)
        if not name:
            return {}
        raw = self.zip.read(name).decode("utf-8-sig", "replace")
        verses, ch, cur, buf = {}, 0, None, []

        def flush():
            if cur is not None:
                verses[(ch, cur)] = clean(" ".join(buf))

        for line in raw.splitlines():
            m = re.match(r"\\c\s+(\d+)", line)
            if m:
                flush()
                ch, cur, buf = int(m[1]), None, []
                continue
            for piece in re.split(r"(?=\\v\s+\d+)", line):
                mv = re.match(r"\\v\s+(\d+)\S*\s*(.*)", piece)
                if mv:
                    flush()
                    cur, buf = int(mv[1]), [mv[2]]
                elif cur is not None and not re.match(r"\\(s\d?|ms|mr|r|d|h|toc|mt|id|ide)\b", piece):
                    buf.append(piece)
        flush()
        return verses

    def verse(self, code, ch, v):
        return self.book(code).get((ch, v), "")

    def chapter(self, code, ch):
        return {v: t for (c, v), t in sorted(self.book(code).items()) if c == ch}
