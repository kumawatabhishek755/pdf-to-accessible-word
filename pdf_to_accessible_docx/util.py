"""Small text helpers shared by the reader, the builder and the writer."""

from __future__ import annotations

import re

BULLET_CHARS = "\u2022\u25cf\u25aa\u25e6\u2023\u2219\u00b7\uf0b7\uf0a7\uf0d8\uf0fc\uf0a8\uf076"

_WS = re.compile(r"[\s\u200b\u200c\u200d\ufeff]+")


def norm(s):
    """Strip everything that layout noise changes: spaces, ZWJ, punctuation."""
    return _WS.sub("", s or "")


def clean_inline(s):
    s = (s or "").replace("\u200b", "").replace("\u200c", "").replace("\uf0b7", "\u2022")
    s = re.sub(r"[ \t]+", " ", s)
    return s.strip()


def has_marker(line):
    """Does this line really start a list item?"""
    t = (line or "").lstrip()
    if not t:
        return False
    if t[0] in BULLET_CHARS:
        return True
    if re.match(r"^[-*\u2013\u2014]\s", t):
        return True
    if re.match(r"^\(?\d{1,3}[.)](\s|$)", t):
        return True
    if re.match(r"^\(?[\u0966-\u096f]{1,3}[.)](\s|$)", t):
        return True
    return False


def strip_bullet(text):
    t = (text or "").lstrip()
    while t and t[0] in BULLET_CHARS:
        t = t[1:].lstrip()
    t = re.sub(r"^[-*\u2022]\s+", "", t)
    return t.strip()


def numbering_depth(text):
    """'1.' -> 1, '2.3' -> 2, '4.1.2' -> 3, else None."""
    m = re.match(r"^\s*\(?(\d{1,3}(?:\.\d{1,3})*)[.)]?(?:\s|$)", text or "")
    if not m:
        return None
    return min(3, m.group(1).count(".") + 1)
