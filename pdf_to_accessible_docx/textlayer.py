"""Read the real font sizes of a PDF's text layer.

Indra OCR says which block is a heading, but not which level.  The PDF's own
text layer still carries the font size of every line, so headings can be ranked
by size.  This module only reads geometry; it never decides anything about
content, and it is safe to call on a PDF with no text layer at all (a scan):
it then returns no lines and the caller falls back to numbering depth.
"""

from __future__ import annotations

import ctypes
import difflib
import math
from pathlib import Path

from .util import norm


def page_count(pdf_path) -> int:
    """Number of pages, or 0 when the file cannot be opened as a PDF."""
    try:
        import pypdfium2 as pdfium

        doc = pdfium.PdfDocument(str(pdf_path))
        try:
            return len(doc)
        finally:
            doc.close()
    except Exception:
        return 0


def pdf_page_lines(pdf_path, page_index):
    """Return (lines, page_height_pt) for one page's text layer.

    lines = [(text, font_size_pt, baseline_y_pt)], one entry per visual line.
    Font size is font size x text matrix scale, because many Indian PDF
    producers draw text at size 1 with a scaled matrix.  Line grouping uses
    glyph box heights so Devanagari matras do not split a line.
    """
    import pypdfium2 as pdfium
    from pypdfium2 import raw

    doc = pdfium.PdfDocument(str(pdf_path))
    try:
        if page_index >= len(doc):
            return [], 0.0
        page = doc[page_index]
        tp = page.get_textpage()
        chars = []
        for i in range(tp.count_chars()):
            ch = tp.get_text_range(i, 1)
            if not ch or ch.isspace():
                continue
            left, bottom, _right, top = tp.get_charbox(i)
            height = top - bottom
            if height <= 0.5:
                continue
            try:
                size = float(raw.FPDFText_GetFontSize(tp.raw, i))
                matrix = raw.FS_MATRIX()
                if raw.FPDFText_GetMatrix(tp.raw, i, ctypes.byref(matrix)):
                    size *= math.hypot(matrix.a, matrix.b) or 1.0
            except Exception:
                size = 0.0
            chars.append((bottom, left, height, ch, size))

        clusters = []
        for bottom, left, height, ch, size in sorted(chars, key=lambda c: (-c[0], c[1])):
            for cl in clusters:
                if abs(cl["b"] - bottom) <= 0.6 * max(height, cl["h"]):
                    cl["chars"].append((left, ch, size))
                    cl["h"] = max(cl["h"], height)
                    break
            else:
                clusters.append({"b": bottom, "h": height, "chars": [(left, ch, size)]})

        out = []
        for cl in clusters:
            cs = sorted(cl["chars"])
            txt = "".join(c[1] for c in cs)
            sizes = sorted(c[2] for c in cs)
            median = sizes[len(sizes) // 2]
            out.append((txt, round(median, 1), cl["b"]))
        return out, float(page.get_size()[1])
    finally:
        doc.close()


def size_for_block(block_text, page_lines, bbox=None, page_height_pt=None, dpi=200):
    """Font size of the PDF text line that corresponds to this OCR block.

    First tries matching the text (cheap, exact on clean pages).  If OCR
    misread a few characters it falls back to the block's position on the page,
    which does not care about the characters at all.
    """
    nb = norm(block_text)
    best_ratio, best_size = 0.0, None
    for item in page_lines:
        nt = norm(item[0])
        if not nb or not nt:
            continue
        ratio = difflib.SequenceMatcher(None, nb, nt).ratio()
        if ratio > best_ratio:
            best_ratio, best_size = ratio, item[1]
    if best_ratio >= 0.6:
        return best_size

    if bbox and page_height_pt:
        y_img = (bbox[1] + bbox[3]) / 2.0
        y_pt = page_height_pt - y_img * 72.0 / float(dpi)
        nearest, dist = None, 1e9
        for item in page_lines:
            if item[1] < 3.0:
                continue
            d = abs(item[2] - y_pt)
            if d < dist:
                nearest, dist = item, d
        if nearest is not None and dist <= max(8.0, 0.9 * nearest[1]):
            return nearest[1]
    return None
