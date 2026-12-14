"""Read verse-keyed entries from CrossWire SWORD commentary modules (zCom / zCom4, KJV versification).

Usage as a library:
    mod = SwordCommentary("archive/_raw/sword/MHC.zip")
    mod.entry("Luke", 1, 1)        # commentary text for one verse (plain text)
    mod.book_intro("Isaiah")       # the module's introduction to a book, if any
    mod.chapter_intro("Luke", 2)   # the module's chapter heading entry, if any
"""
import html
import re
import struct
import zipfile
import zlib
from functools import lru_cache

from pysword.canons import canons

KJV = canons["kjv"]


def _layout(testament):
    """Map (book, chapter, verse) -> index in a testament's verse index (SWORD KJV layout).
    verse 0 = chapter heading; chapter 0 = book heading."""
    idx = {}
    i = 2  # 0 = module heading, 1 = testament heading
    for name, osis, _abbr, counts in KJV[testament]:
        idx[(name, 0, 0)] = i
        i += 1
        for ch, n in enumerate(counts, start=1):
            idx[(name, ch, 0)] = i
            i += 1
            for v in range(1, n + 1):
                idx[(name, ch, v)] = i
                i += 1
    return idx


LAYOUT = {"ot": _layout("ot"), "nt": _layout("nt")}
BOOKS = {b[0]: t for t in ("ot", "nt") for b in KJV[t]}
OSIS = {b[1]: b[0] for t in ("ot", "nt") for b in KJV[t]}
VERSE_COUNTS = {b[0]: b[3] for t in ("ot", "nt") for b in KJV[t]}


def strip_markup(text):
    """Turn ThML/OSIS markup into readable plain text."""
    text = re.sub(r"<(br|p|div|lb)\b[^>]*/?>", "\n", text, flags=re.I)
    text = re.sub(r"</(p|div)>", "\n", text, flags=re.I)
    text = re.sub(r"<[^>]+>", "", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n\s*\n+", "\n\n", text)
    return text.strip()


class SwordCommentary:
    def __init__(self, zip_path):
        self.zip = zipfile.ZipFile(zip_path)
        names = self.zip.namelist()
        conf = next(n for n in names if n.startswith("mods.d/"))
        self.conf = dict(
            line.split("=", 1)
            for line in self.zip.read(conf).decode("utf-8", "replace").splitlines()
            if "=" in line
        )
        self.wide = self.conf.get("ModDrv", "").strip().lower() == "zcom4"
        self.files = {}
        for t in ("ot", "nt"):
            for letter in "bc":  # b = book blocks, c = chapter blocks
                s = [n for n in names if n.endswith(f"/{t}.{letter}zs")]
                if s and self.zip.getinfo(s[0]).file_size > 0:
                    base = s[0][:-4]
                    self.files[t] = (base + f".{letter}zs", base + f".{letter}zv", base + f".{letter}zz")
        self._data = {}

    def _read(self, t):
        if t not in self._data:
            zs, zv, zz = (self.zip.read(p) for p in self.files[t])
            self._data[t] = (zs, zv, zz)
        return self._data[t]

    @lru_cache(maxsize=4096)
    def _block(self, t, block_no):
        zs, _zv, zz = self._read(t)
        off, size, _usize = struct.unpack_from("<III", zs, block_no * 12)
        return zlib.decompress(zz[off : off + size])

    def raw(self, book, chapter, verse):
        t = BOOKS[book]
        if t not in self.files:
            return ""
        i = LAYOUT[t].get((book, chapter, verse))
        if i is None:
            return ""
        _zs, zv, _zz = self._read(t)
        width = 12 if self.wide else 10
        if (i + 1) * width > len(zv):
            return ""
        if self.wide:
            block_no, off, size = struct.unpack_from("<III", zv, i * width)
        else:
            block_no, off, size = struct.unpack_from("<IIH", zv, i * width)
        if size == 0:
            return ""
        data = self._block(t, block_no)
        return data[off : off + size].decode("utf-8", "replace")

    def entry(self, book, chapter, verse):
        return strip_markup(self.raw(book, chapter, verse))

    def book_intro(self, book):
        return self.entry(book, 0, 0)

    def chapter_intro(self, book, chapter):
        return self.entry(book, chapter, 0)


if __name__ == "__main__":
    import sys

    m = SwordCommentary(sys.argv[1])
    book, ch, v = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    print(m.entry(book, ch, v)[:1500])
