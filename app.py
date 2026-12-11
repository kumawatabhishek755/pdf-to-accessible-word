#!/usr/bin/env python3
"""Entry point for the desktop app (and for PyInstaller)."""

import sys

from pdf_to_accessible_docx import paths

# Before anything can import huggingface_hub: a portable copy keeps its OCR
# models beside itself, and HF_HOME is read when that library is first imported.
paths.bootstrap()

from pdf_to_accessible_docx.gui import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
