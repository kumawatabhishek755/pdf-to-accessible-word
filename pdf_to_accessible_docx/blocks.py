"""Turn Indra OCR pages into a flat list of document elements.

An element is a small tuple so it stays readable in a debugger and cheap to
serialise for the --keep-md dump:

    ("title", text)
    ("heading", level, text)
    ("para", text)
    ("caption", text)
    ("list", "bullet"|"number", [item, ...])
    ("table", [[(is_header, text), ...], ...])
"""

from __future__ import annotations

import collections
import html as htmlmod
import re
from dataclasses import dataclass, field

from .textlayer import pdf_page_lines, size_for_block
from .util import clean_inline, has_marker, numbering_depth, strip_bullet

SKIP_LABELS = {"Page-Header", "Page-Footer"}

# "Table 1: ..." / "तालिका 2 ..." beside a table is that table's caption, even
# when Indra labels it as ordinary text.  Word wants the caption on the table
# itself for its accessibility checker.
#
# The number has to be followed by a colon, a full stop, a dash or the end of
# the paragraph.  A sentence that happens to open with "Table 1 lists the ..."
# is a cross-reference in the text, not the table's caption, and making it one
# tells a screen reader that sentence is what the table is called.
CAPTION_RE = re.compile(
    r"^\s*(?:table|figure|chart|map|\u0924\u093e\u0932\u093f\u0915\u093e|"
    r"\u091a\u093f\u0924\u094d\u0930|\u0906\u0915\u0943\u0924\u093f)"
    r"\s*[\d\u0966-\u096fIVXivx]+\s*(?:[:.\-\u2013\u2014]|$)", re.I)

# A caption is a label, not a paragraph: past this length it is prose.
MAX_CAPTION_CHARS = 200

# A round bullet read by OCR comes back as one of these instead of a bullet.
CONFUSED_BULLETS = set("DdeEoO\u00a9\u00ae*\u2022\u25cf\u25aa-\u2013\u2014vV")


def parse_html_table(table_html):
    """[[(is_header, text), ...], ...] from Indra's <table> HTML."""
    rows = []
    for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", table_html, re.S | re.I):
        cells = []
        for m in re.finditer(r"<t([hd])([^>]*)>(.*?)</t\1>", tr, re.S | re.I):
            txt = re.sub(r"<[^>]+>", " ", m.group(3))
            txt = htmlmod.unescape(txt)
            txt = re.sub(r"\s*\n\s*", " ", txt)
            cells.append((m.group(1).lower() == "h", clean_inline(txt)))
        if cells:
            rows.append(cells)
    return rows


def _first_token(line):
    t = (line or "").lstrip()
    m = re.match(r"^(\S)\s+", t)
    return m.group(1) if m else None


def split_list_block(raw_lines):
    """('bullet'|'number', [item, ...]) when these lines are a list, else None.

    Two cases: a real bullet or number marker, and the common OCR confusion
    where every line starts with the same look-alike character (a round bullet
    often comes back as "D", "o" or "e").
    """
    if not raw_lines:
        return None, [], None
    marked = [has_marker(l) for l in raw_lines]
    if any(marked):
        numbered = sum(1 for l, m in zip(raw_lines, marked)
                       if m and re.match(r"^\(?[\d\u0966-\u096f]{1,3}[.)]", l))
        fmt = "number" if numbered * 2 >= sum(marked) else "bullet"
        items = []
        for line, is_marked in zip(raw_lines, marked):
            if is_marked:
                items.append(strip_bullet(line))
            elif items:
                items[-1] = (items[-1] + " " + line).strip()
            else:
                items.append(strip_bullet(line))
        return fmt, items, None

    if len(raw_lines) >= 2:
        tokens = [_first_token(l) for l in raw_lines]
        counts = collections.Counter(t for t in tokens if t)
        if counts:
            token, hits = counts.most_common(1)[0]
            if token in CONFUSED_BULLETS and hits >= max(2, int(0.6 * len(raw_lines))):
                items = []
                for line in raw_lines:
                    t = line.lstrip()
                    if t.startswith(token) and t[len(token):len(token) + 1].isspace():
                        t = t[len(token):].lstrip()
                    items.append(t.strip())
                return "bullet", items, token
    return None, [], None


@dataclass
class ElementSet:
    elements: list = field(default_factory=list)
    headings_seen: list = field(default_factory=list)
    body_size: float | None = None
    heading_sizes: list = field(default_factory=list)
    title: str | None = None
    # How many page headers and footers were dropped, so the result can say so
    # instead of losing them silently.
    furniture_dropped: int = 0
    # False when the heading levels are a guess: a scan has no font sizes to
    # rank headings by, so the result must not imply a structure it invented.
    heading_levels_inferred: bool = True

    @property
    def levels(self):
        return sorted({lv for lv, _ in self.headings_seen})


def _heading_levels(pages, pdf_path, dpi, verbose):
    """Decide H1/H2/H3 for every Section-Header block.

    Indra says "this is a heading" but not which level.  Font size from the PDF
    text layer is the strongest signal; numbering depth ("1." vs "1.1") is the
    fallback on scans, and the document's own numbering is used to learn what
    each depth means before it is applied.
    """
    all_sizes = collections.Counter()
    for pno, page in enumerate(pages):
        try:
            for txt, size, _y in pdf_page_lines(pdf_path, pno)[0]:
                all_sizes[size] += len(txt)
        except Exception:
            pass
    body_size_guess = all_sizes.most_common(1)[0][0] if all_sizes else None

    header_blocks = []  # (page_no, block_no, text, size_or_None)
    for pno, page in enumerate(pages):
        try:
            lines, page_h = pdf_page_lines(pdf_path, pno)
        except Exception:
            lines, page_h = [], 0.0
        for bno, block in enumerate(page.blocks):
            label = block["label"]
            size = (size_for_block(block["text"], lines, block.get("bbox"), page_h, dpi)
                    if lines else None)
            if (label == "List-Group" and lines and size and body_size_guess
                    and size > body_size_guess * 1.05):
                # Indra sometimes labels a real heading as a list line when the
                # text layer mangles it.  Bigger than body text = heading.
                text = block["text"].strip()
                if "\n" not in text and not re.match(r"^\s*[\u2022\uf0b7\-*\d]", text):
                    label = "Section-Header"
            if label == "Section-Header":
                header_blocks.append((pno, bno, block["text"], size))

    distinct = sorted({round(h[3], 1) for h in header_blocks if h[3]}, reverse=True)
    merged = []
    for size in distinct:
        if merged and abs(merged[-1] - size) / max(merged[-1], 0.1) <= 0.04:
            continue
        merged.append(size)

    # A document title is one line, set much larger than any heading, at the top
    # of page 1.  Letting it eat Heading 1 would push every real section down a
    # level, so it becomes the Word "Title" style and the sections keep theirs.
    title_key = None
    if len(merged) >= 2 and merged[0] >= merged[1] * 1.3:
        top = [h for h in header_blocks if h[3] and abs(h[3] - merged[0]) <= 0.5]
        if len(top) == 1 and top[0][0] == 0 and top[0][1] == header_blocks[0][1]:
            title_key = (top[0][0], top[0][1])
            merged = merged[1:]

    level_by_size = {size: min(3, i + 1) for i, size in enumerate(merged)}

    def level_for(size):
        if size is None or not merged:
            return None
        nearest = min(merged, key=lambda s: abs(s - size))
        return level_by_size[nearest]

    default_level = collections.Counter(
        lv for lv in (level_for(h[3]) for h in header_blocks) if lv
    ).most_common(1)
    default_level = default_level[0][0] if default_level else 1

    depth_votes = collections.defaultdict(collections.Counter)
    for _p, _b, text, size in header_blocks:
        lv, depth = level_for(size), numbering_depth(text)
        if lv and depth:
            depth_votes[depth][lv] += 1
    depth_level = {d: c.most_common(1)[0][0] for d, c in depth_votes.items()}

    levels = {}
    for pno, bno, text, size in header_blocks:
        if title_key and (pno, bno) == title_key:
            continue
        lv = level_for(size)
        if lv is None:
            depth = numbering_depth(text)
            lv = depth_level.get(depth) or (min(3, depth) if depth else None) or default_level
        levels[(pno, bno)] = lv
        if verbose:
            print("  heading p%d size=%s level=%d :: %s"
                  % (pno + 1, size, lv, clean_inline(text)[:60]))
    return levels, body_size_guess, merged, title_key


def build_elements(pages, pdf_path, *, dpi=200, keep_furniture=False, verbose=False):
    levels, body_size, sizes, title_key = _heading_levels(pages, pdf_path, dpi, verbose)

    out = ElementSet(body_size=body_size, heading_sizes=sizes,
                     heading_levels_inferred=bool(sizes))
    for pno, page in enumerate(pages):
        if getattr(page, "source", "") == "error":
            # Indra could not read this page at all.  Saying nothing would leave
            # a blind reader with a document that silently skips it.
            note = getattr(page, "note", "") or "the reader gave no reason"
            out.elements.append((
                "note",
                "Page %d of this PDF could not be read, so its text is missing "
                "here. The reader said: %s" % (pno + 1, note)))
            continue
        tables_html = re.findall(r"<table>.*?</table>", page.markdown or "", re.S | re.I)
        table_i = 0
        list_buffer = {"fmt": None, "items": [], "token": None}

        def flush_list():
            if list_buffer["items"]:
                out.elements.append(("list", list_buffer["fmt"], list_buffer["items"]))
                list_buffer["items"] = []
                list_buffer["fmt"] = None
                list_buffer["token"] = None

        def add_list(fmt, items, token=None):
            if list_buffer["fmt"] and list_buffer["fmt"] != fmt:
                flush_list()
            list_buffer["fmt"] = fmt
            if token:
                list_buffer["token"] = token
            list_buffer["items"].extend(items)

        for bno, block in enumerate(page.blocks):
            label = block["label"]
            text = block["text"] or ""
            if label in SKIP_LABELS and not keep_furniture:
                out.furniture_dropped += 1
                continue
            raw_lines = [clean_inline(l) for l in text.split("\n") if l.strip()]

            if label == "Section-Header":
                flush_list()
                clean = clean_inline(text.replace("\n", " "))
                if not clean:
                    continue
                if title_key and (pno, bno) == title_key:
                    out.elements.append(("title", clean))
                    out.title = clean
                    continue
                lv = levels.get((pno, bno), 1)
                out.elements.append(("heading", lv, clean))
                out.headings_seen.append((lv, clean))
            elif label == "List-Group":
                found = split_list_block(raw_lines)
                if found[0] is None:
                    # No bullet or number anywhere: justified prose that Indra
                    # grouped as a list.  Keep it a paragraph instead.
                    flush_list()
                    para = clean_inline(" ".join(raw_lines))
                    if para:
                        out.elements.append(("para", para))
                    continue
                add_list(*found)
            elif label == "Table":
                flush_list()
                if table_i < len(tables_html):
                    rows = parse_html_table(tables_html[table_i])
                    table_i += 1
                    if rows:
                        out.elements.append(("table", rows))
            elif label == "Caption":
                flush_list()
                out.elements.append(("caption", clean_inline(text.replace("\n", " "))))
            else:  # Text, Footnote, Table-Of-Contents, Form, anything else
                found = split_list_block(raw_lines) if len(raw_lines) > 1 else (None, [], None)
                if found[0] is None and len(raw_lines) == 1 and list_buffer["token"]:
                    # One more bullet read as the same look-alike character:
                    # it belongs to the list that is still open.
                    line = raw_lines[0]
                    token = list_buffer["token"]
                    if line.startswith(token + " "):
                        found = ("bullet", [line[len(token):].strip()], None)
                if found[0] is not None:
                    add_list(*found)
                    continue
                flush_list()
                para = clean_inline(" ".join(text.split("\n")))
                if para:
                    out.elements.append(("para", para))
        flush_list()
    _mark_captions(out.elements)
    return out


def _mark_captions(elements):
    """Turn a real "Table 3: ..." label beside a table into a caption.

    A caption that follows its table wins: a sentence that precedes a table is
    more likely to be a cross-reference in the text, and if the table already
    has a caption of its own, the sentence stays a sentence.
    """
    for i, el in enumerate(elements):
        if el[0] != "para" or len(el[1]) > MAX_CAPTION_CHARS or not CAPTION_RE.match(el[1]):
            continue
        before = elements[i - 1][0] if i else None
        after = elements[i + 1][0] if i + 1 < len(elements) else None
        if before == "table":
            # It follows a table, which is where a caption belongs.
            elements[i] = ("caption", el[1])
        elif after == "table":
            # It precedes one: only a caption when that table has none of its own.
            following = elements[i + 2][0] if i + 2 < len(elements) else None
            if following != "caption":
                elements[i] = ("caption", el[1])


def elements_to_markdown(elements) -> str:
    chunks = []
    for el in elements:
        if el[0] == "title":
            chunks.append("# " + el[1] + "\n")
        elif el[0] == "heading":
            chunks.append("#" * el[1] + " " + el[2] + "\n")
        elif el[0] in ("para", "caption"):
            chunks.append(el[1] + "\n")
        elif el[0] == "note":
            chunks.append("> " + el[1] + "\n")
        elif el[0] == "list":
            for item in el[2]:
                chunks.append(("- " if el[1] == "bullet" else "") + item)
            chunks.append("")
        elif el[0] == "table":
            for row in el[1]:
                chunks.append(" | ".join(c[1] for c in row))
            chunks.append("")
    return "\n".join(chunks) + "\n"
