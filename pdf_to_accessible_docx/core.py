"""The conversion core: a PDF in, a checked .docx out.  No display, no GUI."""

from __future__ import annotations

import collections
import re
import time
from dataclasses import dataclass, field
from pathlib import Path

from .blocks import build_elements, elements_to_markdown
from .docxwriter import build_docx
from .normalize import normalize_elements, normalize_text
from .textlayer import page_count


class ConversionError(RuntimeError):
    """The PDF could not be turned into a document."""


@dataclass
class ConvertOptions:
    mode: str = "auto"          # auto | ocr | text
    dpi: int = 200
    max_pages: int | None = None
    threads: int = 1            # one worker, one thread: 1 GB laptops
    keep_furniture: bool = False
    title: str | None = None
    lang: str = "hi-IN"
    font: str = "Nirmala UI"
    keep_md: str | None = None
    verbose: bool = False
    normalize: bool = True     # repair impossible Devanagari, flag doubtful words


@dataclass
class ConvertResult:
    output_path: Path
    pages: int
    title: str
    report: dict = field(default_factory=dict)
    seconds: float = 0.0
    flags: list = field(default_factory=list)
    normalization: dict = field(default_factory=dict)

    def summary(self) -> str:
        r = self.report
        heads = ", ".join("Heading %d: %d" % (k, v) for k, v in sorted(r.get("headings", {}).items()))
        return ("%d page%s. %s. %d list item%s. %d table%s. Language %s."
                % (self.pages, "" if self.pages == 1 else "s",
                   heads or "No headings found",
                   r.get("list_paragraphs", 0), "" if r.get("list_paragraphs") == 1 else "s",
                   r.get("tables", 0), "" if r.get("tables") == 1 else "s",
                   r.get("language") or "unset"))


def convert_pdf(pdf_path, out_path, options=None, progress=None, cancel=None,
                engine=None) -> ConvertResult:
    """Convert one PDF.  progress(fraction_or_None, message) reports progress.

    Raises ConversionError when nothing readable was found, ConversionCancelled
    when cancel() returns True between pages.
    """
    from .engine import ConversionCancelled, IndraEngine

    opts = options or ConvertOptions()
    pdf_path = Path(pdf_path)
    out_path = Path(out_path)
    say = progress or (lambda fraction, message: None)
    started = time.time()

    if not pdf_path.exists():
        raise ConversionError("The file %s does not exist." % pdf_path.name)

    total = page_count(pdf_path) or None
    if engine is None:
        engine = IndraEngine(threads=opts.threads, mode=opts.mode, dpi=opts.dpi,
                             furniture=opts.keep_furniture)

    say(0.01 if total else None, "Reading %s" % pdf_path.name)
    pages = []
    for index, page in engine.iter_pages(pdf_path, max_pages=opts.max_pages):
        if cancel and cancel():
            raise ConversionCancelled("The conversion was cancelled.")
        pages.append(page)
        done = index + 1
        fraction = (done / float(total)) * 0.85 if total else None
        say(fraction, "Read page %d of %s" % (done, total or "?"))

    if not pages:
        raise ConversionError("Nothing could be read from %s." % pdf_path.name)

    say(0.9, "Building the Word document")
    elements = build_elements(pages, pdf_path, dpi=opts.dpi,
                              keep_furniture=opts.keep_furniture, verbose=opts.verbose)
    if not elements.elements:
        raise ConversionError("The pages of %s held no readable text." % pdf_path.name)

    flags = []
    normalization = {}
    if opts.normalize:
        say(0.92, "Checking the Hindi text")
        elements.elements, report_norm = normalize_elements(elements.elements)
        flags = report_norm.flags
        normalization = report_norm.as_dict()

    title = (opts.title or elements.title
             or (elements.headings_seen[0][1] if elements.headings_seen else pdf_path.stem))
    if opts.normalize:
        title = normalize_text(title)[0]
    build_docx(elements.elements, out_path, title, opts.lang, opts.font)

    if opts.keep_md:
        Path(opts.keep_md).write_text(elements_to_markdown(elements.elements), encoding="utf-8")

    say(0.97, "Checking the Word file")
    report = verify_docx(out_path)
    report["body_size"] = elements.body_size
    report["heading_sizes"] = elements.heading_sizes
    report["normalization"] = normalization
    say(1.0, "Finished")
    return ConvertResult(output_path=out_path, pages=len(pages), title=title,
                         report=report, seconds=round(time.time() - started, 1),
                         flags=flags, normalization=normalization)


def verify_docx(path) -> dict:
    """Read the .docx back and count the structure that a screen reader uses."""
    from docx import Document
    from docx.oxml.ns import qn

    doc = Document(str(path))
    headings = collections.Counter()
    list_paras = 0
    for p in doc.paragraphs:
        m = re.match(r"Heading (\d)", p.style.name)
        if m:
            headings[int(m.group(1))] += 1
        ppr = p._p.find(qn("w:pPr"))
        if ppr is not None and ppr.find(qn("w:numPr")) is not None:
            list_paras += 1

    tables = doc.tables
    cells = empty = header_rows = captions = 0
    for t in tables:
        for row in t.rows:
            for c in row.cells:
                cells += 1
                if not c.text.strip():
                    empty += 1
        trpr = t.rows[0]._tr.find(qn("w:trPr"))
        if trpr is not None and trpr.find(qn("w:tblHeader")) is not None:
            header_rows += 1
        if t._tbl.tblPr.find(qn("w:tblCaption")) is not None:
            captions += 1

    lang = None
    rpr = doc.styles["Normal"].element.find(qn("w:rPr"))
    if rpr is not None:
        el = rpr.find(qn("w:lang"))
        if el is not None:
            lang = el.get(qn("w:bidi")) or el.get(qn("w:val"))

    heading_styles = set()
    for name in ("Heading 1", "Heading 2", "Heading 3"):
        try:
            heading_styles.add(doc.styles[name].name)
        except KeyError:
            pass

    return {
        "headings": dict(headings),
        "list_paragraphs": list_paras,
        "tables": len(tables),
        "table_cells": cells,
        "empty_cells": empty,
        "tables_with_header_row": header_rows,
        "tables_with_caption": captions,
        "title": doc.core_properties.title,
        "language": lang,
        "heading_styles_defined": sorted(heading_styles),
    }
