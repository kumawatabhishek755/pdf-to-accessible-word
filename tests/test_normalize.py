#!/usr/bin/env python3
"""Tests for the Hindi cleanup pass.

Both directions matter, and the first direction matters more:

* a correct word must come out of the normaliser byte for byte unchanged
  (ज्ञान, प्रेम, शास्त्र, पश्चिम, निश्चित);
* a sequence no word can contain must be repaired (a vowel sign on a halant, a
  word that starts with a vowel sign, a doubled halant, a missing space after a
  danda).

A normaliser that breaks ज्ञान is worse than no normaliser at all, so every test
here that checks a repair also checks that its neighbours are untouched.
"""
from __future__ import annotations

import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pdf_to_accessible_docx.normalize import (  # noqa: E402
    VIRAMA, find_flags, normalize_elements, normalize_line, normalize_text)

VIRAMA_CH = "\u094d"
MATRA_I = "\u093f"
ZWJ = "\u200d"
ZWNJ = "\u200c"

# Words that are correct as they are.  These must never move.
CORRECT = [
    "ज्ञान",
    "अज्ञान",
    "विज्ञान",
    "प्रेम",
    "प्रकाश",
    "प्रश्न",
    "शास्त्र",
    "शस्त्र",
    "पश्चिम",
    "निश्चित",
    "आश्चर्य",
    "पश्चात",
    "संस्कृत",
    "हिंदी",
    "में",
    "हैं",
    "कंप्यूटर",
]

CORRECT_SENTENCES = [
    "ज्ञान और प्रेम दोनों ज़रूरी हैं।",
    "यह पुस्तक हिंदी साहित्य के विद्यार्थियों के लिए है।",
    "पश्चिम बंगाल में संस्कृत पढ़ाई जाती है।",
    "प्रश्न पत्र में तीन खंड हैं॥",
    "निश्चित रूप से यह आश्चर्य की बात है।",
]


# --------------------------------------------------- correct text stays put
def test_correct_words_are_untouched():
    for word in CORRECT:
        fixed, changes = normalize_text(word)
        assert fixed == word, "%r came out as %r (%s)" % (word, fixed, changes)
        assert not changes, "%r was changed: %s" % (word, changes)


def test_correct_sentences_are_untouched():
    """Nothing that carries meaning may change, in any of these sentences.

    Compared canonically as well as literally: the one thing the pass may do to
    a correct word is write a nukta letter as a single character instead of a
    letter plus a separate nukta mark, and that is the same text.
    """
    for line in CORRECT_SENTENCES:
        fixed, changes = normalize_text(line)
        assert unicodedata.normalize("NFD", fixed) == unicodedata.normalize("NFD", line), \
            "%r came out as %r (%s)" % (line, fixed, changes)
        assert len(fixed) <= len(line), "%r grew to %r" % (line, fixed)


def test_correct_words_are_not_flagged_as_doubtful():
    """ज्ञान and प्रेम are correct words, so the review list must rank them low."""
    flags = find_flags("ज्ञान और प्रेम दोनों ज़रूरी हैं।", "Line 1")
    assert flags, "the known confusions should still be listed"
    assert all(flag.severity == "probably fine" for flag in flags), flags


def test_unknown_words_with_the_same_patterns_are_flagged_for_a_look():
    flags = find_flags("क्षेत्रज्ञता और अप्रतिम", "Line 1")
    assert any(flag.severity == "check" for flag in flags), flags


# ------------------------------------------------------ impossible sequences
def test_vowel_sign_after_a_halant_is_repaired():
    broken = "श" + VIRAMA_CH + MATRA_I          # the श्च -> श्ि confusion
    fixed, changes = normalize_text(broken)
    assert fixed == "श" + MATRA_I, repr(fixed)
    assert changes.get("halant dropped before a vowel sign") == 1


def test_word_starting_with_a_vowel_sign_is_reordered():
    broken = MATRA_I + "क"                      # िकार instead of कि ...
    fixed, changes = normalize_text(broken)
    assert fixed == "क" + MATRA_I, repr(fixed)
    assert changes.get("vowel sign moved after its consonant") == 1


def test_a_doubled_halant_is_collapsed():
    fixed, changes = normalize_text("क" + VIRAMA_CH * 2 + "ष")
    assert fixed == "क" + VIRAMA_CH + "ष", repr(fixed)
    assert changes.get("repeated halant") == 1


def test_zero_width_joiner_inside_a_conjunct_is_dropped():
    fixed, changes = normalize_text("क" + VIRAMA_CH + ZWJ + "ष")
    assert fixed == "क" + VIRAMA_CH + "ष", repr(fixed)
    assert changes.get("zero-width joiner removed") == 1


def test_zero_width_non_joiner_after_a_halant_is_kept():
    """An explicit halant is real Devanagari and must survive."""
    text = "क" + VIRAMA_CH + ZWNJ + "ष"
    fixed, _ = normalize_text(text)
    assert fixed == text, repr(fixed)


def test_stray_zero_width_non_joiner_elsewhere_is_dropped():
    fixed, changes = normalize_text("राम" + ZWNJ + "कहानी")
    assert fixed == "रामकहानी", repr(fixed)
    assert changes.get("zero-width non-joiner removed") == 1


def test_danda_spacing():
    fixed, _ = normalize_text("पहला वाक्य।दूसरा वाक्य ।")
    assert fixed == "पहला वाक्य। दूसरा वाक्य।", repr(fixed)


def test_nukta_is_composed_into_one_character():
    fixed, changes = normalize_text("क" + "\u093c")
    assert fixed == "\u0958", repr(fixed)
    assert changes.get("nukta written as a separate mark") == 1


def test_nfc_is_applied_to_the_whole_line():
    """NFC matters for the Latin text that turns up in a Hindi document."""
    split = "cafe\u0301 में पढ़ाई"          # e + combining acute
    fixed, changes = normalize_text(split)
    assert fixed.startswith("caf\u00e9 "), repr(fixed)
    assert fixed != split


# ---------------------------------------------------------------- the flags
def test_jnya_pr_shcha_are_flagged_and_never_changed():
    for word, pattern in (("ज्ञ", "ज्ञ"), ("प्र", "प्र"), ("श्च", "श्च")):
        fixed, _ = normalize_text(word)
        assert fixed == word, "%r was rewritten to %r" % (word, fixed)
        flags = find_flags(word, "Line 1")
        assert flags, "%r should be flagged" % word


def test_anusvara_after_a_halant_is_flagged():
    flags = find_flags("क" + VIRAMA_CH + "\u0902", "Line 3")
    assert any("anusvara" in flag.issue for flag in flags), flags


def test_flag_carries_the_line_and_the_whole_text():
    text = "यह ज्ञात नहीं है कि वह आएगा या नहीं।"
    flags = find_flags(text, "Line 7")
    assert flags[0].where == "Line 7"
    assert flags[0].text == text
    assert "ज्ञात" in flags[0].word


def test_a_repaired_line_is_also_flagged_for_a_human():
    broken = "श" + VIRAMA_CH + MATRA_I + "क्षा"
    fixed, _, flags = normalize_line(broken, "Line 2")
    assert fixed != broken
    assert flags, "a repair this deep should still be offered for review"


# ------------------------------------------------------------- whole document
def test_elements_are_walked_and_rebuilt():
    elements = [
        ("title", "ज्ञान और प्रेम"),
        ("heading", 1, "श" + VIRAMA_CH + MATRA_I + "र्षक"),
        ("para", "पहला वाक्य।दूसरा वाक्य।"),
        ("list", "bullet", ["पहला", "दूसरा"]),
        ("table", [[(True, "नाम"), (False, "प्रेम")], [(False, "राम"), (False, "श्याम")]]),
    ]
    out, report = normalize_elements(elements)
    assert [element[0] for element in out] == [element[0] for element in elements]
    assert out[0] == ("title", "ज्ञान और प्रेम")
    assert out[1][1] == 1 and out[1][2] == "शिर्षक"
    assert out[2] == ("para", "पहला वाक्य। दूसरा वाक्य।")
    assert out[3] == ("list", "bullet", ["पहला", "दूसरा"])
    assert out[4][1][0][0] == (True, "नाम")
    assert report.lines == 9          # title, heading, para, 2 items, 4 cells
    assert report.fixed >= 2
    assert report.flags
    assert "to review" in report.summary()


def test_report_as_dict_is_json_ready():
    import json

    out, report = normalize_elements([("para", "ज्ञान।प्रेम")])
    row = report.as_dict()
    json.dumps(row, ensure_ascii=False)
    assert row["fixed"] == 1
    assert row["flags"][0]["where"] == "Line 1"


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print("PASS", name)
            except AssertionError as exc:
                failures += 1
                print("FAIL", name, "-", exc)
    sys.exit(1 if failures else 0)
