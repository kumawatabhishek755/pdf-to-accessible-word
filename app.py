#!/usr/bin/env python3
"""Entry point for the desktop app (and for PyInstaller)."""

import sys

from pdf_to_accessible_docx.gui import main

if __name__ == "__main__":
    sys.exit(main())
