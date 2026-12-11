"""Clean up Devanagari text, and never invent a word.

Two jobs, kept deliberately apart:

**Safe repairs.**  Sequences that no correct Devanagari word contains.  Fixing
one of these cannot damage a good word, so they run automatically: a vowel sign
cannot sit on a halant, a word cannot start with a vowel sign, a halant cannot
be doubled, a danda does not take a space in front of it.

**Flags.**  Patterns that are often an OCR misread *and* are also perfectly good
words: ज्ञान, प्रेम, शास्त्र, पश्चिम are all correct.  A blanket replace of ज्ञ
with जा would silently wreck them, so these are never changed here.  They are
listed for a person to look at, with the line and what looks wrong, and the
small built-in word list is used to rank them: a word the list knows is marked
as probably fine and sorted last.
"""

from __future__ import annotations

import collections
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

VIRAMA = "\u094d"          # ्  halant
NUKTA = "\u093c"           # ़
ANUSVARA = "\u0902"        # ं
ZWJ = "\u200d"
ZWNJ = "\u200c"
DANDA = "\u0964"           # ।
DDANDA = "\u0965"          # ॥

MATRA_CLASS = "\u093e-\u094c\u0962\u0963"      # ा ि ी ... ौ, ॢ ॣ (not the halant)
CONSONANT_CLASS = "\u0915-\u0939\u0958-\u095f"  # क ... ह, and the precomposed nukta forms

# Consonants that have a precomposed nukta form.  Unicode keeps these out of
# NFC (they are composition exclusions), so NFC splits them apart and this puts
# them back together: one character is easier to search for than two.
COMPOSED_NUKTA = {
    "\u0915": "\u0958",   # क -> क़
    "\u0916": "\u0959",   # ख -> ख़
    "\u0917": "\u095a",   # ग -> ग़
    "\u091c": "\u095b",   # ज -> ज़
    "\u0921": "\u095c",   # ड -> ड़
    "\u0922": "\u095d",   # ढ -> ढ़
    "\u092b": "\u095e",   # फ -> फ़
    "\u092f": "\u095f",   # य -> य़
}

# Patterns that are a known OCR confusion but also appear in correct words.
# (pattern, what is wrong, what to compare it with)
FLAG_PATTERNS = (
    ("\u091c\u094d\u091e", "ज्ञ here may be a misread जा",
     "compare with जा"),
    ("\u092a\u094d\u0930", "प्र here may be a misread पर",
     "compare with पर"),
    ("\u0936\u094d\u091a", "श्च here may be a misread शि",
     "compare with शि"),
    (VIRAMA + ANUSVARA, "an anusvara sits straight after a halant",
     "no word has this: check the vowel"),
    (ANUSVARA + ANUSVARA, "two anusvaras in a row",
     "one of them is extra"),
)

# Words that are correct as they stand.  Small on purpose: it is a ranking aid,
# not a dictionary, and every entry here is a word whose spelling is not in
# doubt.  A user can add their own list in data/words.txt, one word per line.
KNOWN_WORDS = frozenset("""
ज्ञान अज्ञान विज्ञान वैज्ञानिक ज्ञात अज्ञात विज्ञात ज्ञानी ज्ञापन यज्ञ अनुज्ञा
प्रेम प्रेमी प्रकाश प्रकाशित प्रश्न प्रयोग प्रकार प्रथम प्रति प्रतियोगिता
प्रभाव प्राप्त प्रसिद्ध प्रदेश प्रमुख प्रक्रिया प्रशिक्षण प्रतिनिधि प्रकृति
प्रगति प्रणाली प्रवेश प्रेरणा प्रसाद प्रारंभ प्रकरण प्रबंधन प्रयास प्राप्ति
प्रस्ताव प्रतिबंध प्रत्येक प्रचार प्रशासन प्रांत प्रायः प्रोत्साहन
शास्त्र शास्त्री शस्त्र पश्चात पश्चिम निश्चय निश्चित आश्चर्य तत्पश्चात
""".split())

_WORD_START = r"(^|[\s\u0964\u0965()\[\]{}\"'\u201c\u201d\u2018\u2019\-/|,;:])"
_DEVANAGARI = re.compile(r"[\u0900-\u097f\u200c\u200d]")


@dataclass(frozen=True)
class Flag:
    """One line a person should look at.  Nothing was changed here."""

    where: str          # "Line 12" or "Line 40 (table 2, row 1, cell 3)"
    issue: str          # what looks wrong
    suggestion: str     # what to compare it with
    word: str           # the word the pattern sits in
    text: str           # the whole line, so it can be read out in full
    severity: str       # "check" or "probably fine"

    def spoken(self) -> str:
        """One sentence a screen reader can read as a list item."""
        return "%s. %s. Word: %s." % (self.where, self.issue, self.word or "-")

    def as_row(self) -> dict:
        return {"where": self.where, "issue": self.issue,
                "suggestion": self.suggestion, "word": self.word,
                "severity": self.severity, "text": self.text}


@dataclass
class NormalizeReport:
    changes: dict = field(default_factory=dict)
    flags: list = field(default_factory=list)
    lines: int = 0

    @property
    def fixed(self) -> int:
        return sum(self.changes.values())

    def summary(self) -> str:
        parts = []
        if self.fixed:
            parts.append("Repaired %d spot%s in the Hindi text (%s)." % (
                self.fixed, "" if self.fixed == 1 else "s",
                ", ".join("%s: %d" % (name, count)
                          for name, count in sorted(self.changes.items()))))
        if self.flags:
            parts.append("%d line%s to review." % (
                len(self.flags), "" if len(self.flags) == 1 else "s"))
        return " ".join(parts)

    def as_dict(self) -> dict:
        return {"changes": dict(self.changes), "fixed": self.fixed,
                "lines_checked": self.lines,
                "flags": [flag.as_row() for flag in self.flags]}


# --------------------------------------------------------------- safe repairs
def _joiners(s, changes):
    """Drop zero-width joiners where they only break a conjunct."""
    s, n = re.subn(VIRAMA + ZWJ, VIRAMA, s)
    changes["zero-width joiner removed"] += n
    s, n = re.subn(ZWJ + VIRAMA, VIRAMA, s)
    changes["zero-width joiner removed"] += n
    # A ZWNJ straight after a halant is a real explicit halant and stays.
    s, n = re.subn("(?<!" + VIRAMA + ")" + ZWNJ, "", s)
    changes["zero-width non-joiner removed"] += n
    return s


def _initial_matra(s, changes):
    """ि cannot start a word: move it after the consonant it belongs to."""
    pattern = _WORD_START + "\u093f([" + CONSONANT_CLASS + "])"
    s, n = re.subn(pattern, lambda m: m.group(1) + m.group(2) + "\u093f", s)
    changes["vowel sign moved after its consonant"] += n
    return s


def _halant_before_matra(s, changes):
    """A vowel sign needs a consonant to sit on, never a halant."""
    s, n = re.subn(VIRAMA + "(?=[" + MATRA_CLASS + "])", "", s)
    changes["halant dropped before a vowel sign"] += n
    return s


def _double_halant(s, changes):
    s, n = re.subn(VIRAMA + "{2,}", VIRAMA, s)
    changes["repeated halant"] += n
    return s


def _nukta(s, changes, original):
    """One character instead of two, where the pair is really one letter.

    NFC splits these pairs apart (they are composition exclusions), so the count
    comes from the text as it arrived: a document that already used the single
    character has nothing repaired, even though it passes through the pair.
    """
    pattern = "([" + "".join(COMPOSED_NUKTA) + "])" + NUKTA
    changes["nukta written as a separate mark"] += len(re.findall(pattern, original))
    return re.sub(pattern, lambda m: COMPOSED_NUKTA[m.group(1)], s)


def _danda(s, changes):
    s, n = re.subn(r"[ \t]+([" + DANDA + DDANDA + "])", r"\1", s)
    changes["space before a danda"] += n
    s, n = re.subn("([" + DANDA + DDANDA + "])[ \t]{2,}", r"\1 ", s)
    changes["double space after a danda"] += n
    s, n = re.subn("([" + DANDA + DDANDA + "])(?=[^\\s" + DANDA + DDANDA +
                   r")\]}\"'\u201d\u2019|])", r"\1 ", s)
    changes["missing space after a danda"] += n
    return s


def normalize_text(text: str) -> tuple[str, dict]:
    """Apply every safe repair.  Returns (text, what changed and how often)."""
    original = text or ""
    changes = collections.Counter()
    s = unicodedata.normalize("NFC", original)
    s = _joiners(s, changes)
    s = _initial_matra(s, changes)
    s = _double_halant(s, changes)
    s = _halant_before_matra(s, changes)
    s = _nukta(s, changes, original)
    s = _danda(s, changes)
    if s == original:
        return s, {}
    return s, {name: count for name, count in changes.items() if count}


# ---------------------------------------------------------------------- flags
def load_wordlist(extra_path=None) -> frozenset:
    """The built-in list plus, if it exists, the user's own words.txt."""
    words = set(KNOWN_WORDS)
    paths = []
    if extra_path:
        paths.append(Path(extra_path))
    try:
        from . import paths as paths_module

        paths.append(paths_module.data_dir() / "words.txt")
    except Exception:
        pass
    for path in paths:
        try:
            for line in Path(path).read_text(encoding="utf-8").splitlines():
                word = line.strip()
                if word and not word.startswith("#"):
                    words.add(word)
        except OSError:
            continue
    return frozenset(words)


def _word_at(text: str, start: int, end: int) -> str:
    a = start
    while a > 0 and _DEVANAGARI.match(text[a - 1]):
        a -= 1
    b = end
    while b < len(text) and _DEVANAGARI.match(text[b]):
        b += 1
    return text[a:b]


def find_flags(text: str, where: str = "", wordlist=None) -> list:
    """Every pattern worth a human look, in the order it appears."""
    text = text or ""
    if not text:
        return []
    words = wordlist if wordlist is not None else load_wordlist()
    flags, seen = [], set()
    for pattern, issue, suggestion in FLAG_PATTERNS:
        for match in re.finditer(re.escape(pattern), text):
            if (match.start(), pattern) in seen:
                continue
            seen.add((match.start(), pattern))
            word = _word_at(text, match.start(), match.end())
            severity = "probably fine" if word in words else "check"
            flags.append(Flag(where=where, issue=issue, suggestion=suggestion,
                              word=word, text=text.strip(), severity=severity))
    flags.sort(key=lambda flag: (flag.severity != "check",))
    return flags


def _repair_flags(original: str, where: str, wordlist) -> list:
    """A halant dropped in front of a vowel sign is worth a second look."""
    flags = []
    for match in re.finditer(VIRAMA + "(?=[" + MATRA_CLASS + "])", original or ""):
        word = _word_at(original, match.start(), match.end() + 1)
        flags.append(Flag(
            where=where,
            issue="a vowel sign came straight after a halant here; the halant "
                  "was dropped so the letter is readable again",
            suggestion="check this word against the page",
            word=word, text=original.strip(),
            severity="probably fine" if word in wordlist else "check"))
    return flags


def normalize_line(text: str, where: str = "", wordlist=None) -> tuple[str, dict, list]:
    """One line of text in, the repaired line and its flags out."""
    original = text or ""
    fixed, changes = normalize_text(original)
    words = wordlist if wordlist is not None else load_wordlist()
    flags = find_flags(original, where, words)
    flags += _repair_flags(original, where, words)
    return fixed, changes, flags


# ------------------------------------------------------------------ elements
def normalize_elements(elements, wordlist=None) -> tuple[list, NormalizeReport]:
    """Walk the document elements and repair every piece of text in them.

    Elements are the tuples blocks.build_elements produces: ("para", text),
    ("heading", level, text), ("list", fmt, [items]), ("table", rows).
    """
    words = wordlist if wordlist is not None else load_wordlist()
    report = NormalizeReport()
    counter = {"line": 0}

    def one(text, where):
        counter["line"] += 1
        label = "Line %d" % counter["line"]
        if where:
            label = "%s (%s)" % (label, where)
        fixed, changes, flags = normalize_line(text, label, words)
        for name, count in changes.items():
            report.changes[name] = report.changes.get(name, 0) + count
        report.flags.extend(flags)
        report.lines += 1
        return fixed

    out = []
    for element in elements:
        kind = element[0]
        if kind in ("title", "para", "caption"):
            out.append((kind, one(element[1], "")))
        elif kind == "heading":
            out.append((kind, element[1], one(element[2], "")))
        elif kind == "list":
            items = [one(item, "") for item in element[2]]
            out.append((kind, element[1], items))
        elif kind == "table":
            rows = []
            for row_index, row in enumerate(element[1], 1):
                cells = []
                for cell_index, cell in enumerate(row, 1):
                    is_header, text = cell[0], cell[1]
                    where = "table row %d, cell %d" % (row_index, cell_index)
                    cells.append((is_header, one(text, where)))
                rows.append(cells)
            out.append((kind, rows))
        else:
            out.append(element)
    report.flags.sort(key=lambda flag: flag.severity != "check")
    return out, report
