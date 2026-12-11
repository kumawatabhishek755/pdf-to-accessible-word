# PDF to Accessible Word

**Version 1.0.10** - a Windows app that turns a PDF into a Word file a screen reader can navigate: real headings, real tables, real lists.

The app reads the PDF, works out its structure, and writes a `.docx` where the headings are Word's own `Heading 1` to `Heading 3` styles, the tables are real Word tables with the header row marked, and the lists are real Word lists. It runs on your own computer: no account, no cloud, nothing uploaded.

It is built for people who use a screen reader, and for anyone who needs a Word copy of a PDF they can move around in rather than a picture of a page. It reads Hindi (Devanagari) PDFs as well as Latin-script ones, including older Hindi PDFs whose text layer is in a legacy font such as Kruti Dev or DevLys and has to be read by OCR.

## Features

- Headings become `Heading 1`, `Heading 2`, `Heading 3` paragraph styles, so the navigation pane and a screen reader's heading list both work. The level comes from the document itself: its bookmarks, its section numbering, or its type sizes, and headings stay flat rather than inventing a hierarchy that is not there.
- Tables become real Word tables, with the first row marked as a header row and a caption on the table.
- Lists become real Word lists, numbered or bulleted, using Word's own numbering.
- The document gets a title and a language, `hi-IN` by default and settable with `--lang`.
- Hindi text that OCR mixed up is repaired, but only where no correct Devanagari word could contain the sequence, so real words are never guessed at. It can be turned off with `--no-normalize`.
- Keyboard only: every control is reachable from the keyboard, every button names its shortcut in its label, and `F1` lists all of them.
- Progress is a list of live steps that can be re-read at any time.
- **Listen** reads the converted document aloud with a voice that is already part of Windows, and **Save audio** writes it to a WAV file.
- Works offline. The only network use is the one-time download of the OCR models, which you are asked about first.
- Ships as an installer or as a portable zip that needs no installation.

## Requirements

- Windows 10 or 11, 64-bit.
- About 1 GB of RAM is enough: one worker, one thread, one page at a time (Indra peaks around 600 MB for an A4 page).
- The OCR models, about 89 MB, are downloaded once, on your say-so.
- Every dependency is pinned in `requirements.txt` (`indra-ocr==1.2.0` and the rest), and the exact package list the build used is attached to each release as `requirements-freeze.txt`, so two builds a month apart are the same program and you can see what shipped.

## Install

Two downloads. Pick one.

**The installer**, which adds a Start menu entry:

    https://github.com/saralhq/pdf-to-accessible-word/releases/download/v1.0.10/PDF-to-Accessible-Word-Setup-1.0.10.exe

**The portable zip**, which needs no installation:

    https://github.com/saralhq/pdf-to-accessible-word/releases/download/v1.0.10/PDF-to-Accessible-Word-Portable-Windows.zip

All releases: https://github.com/saralhq/pdf-to-accessible-word/releases

Unsigned, so Windows will ask; choose More info, then Run anyway.

### The portable copy

Unzip it and run `PDF to Accessible Word.exe` from the folder. A file named `portable.flag` sits next to the exe, and that file is the whole difference: while it is there, the app keeps its settings and the OCR models in a `data` folder inside that same folder, instead of `%APPDATA%` and the user's Hugging Face cache. So the whole folder can be moved to another PC, or carried on a pen drive, with the models already in it and no second download.

The folder has to be writable. If it is not (a read-only share, a write-protected card), the app says so in one sentence and closes, rather than crashing or pretending it saved something.

The path is worked out from where the exe really sits, not from the current working directory, so a shortcut or the Start menu cannot send the data folder somewhere else. Without the marker file, the app behaves exactly like the installed one.

## How to use it

1. Run the installer, or run the exe in the portable folder.
2. The first time, the app asks whether to download the OCR models (about 89 MB). Choose **Download now**. This happens once; after it, no internet is needed. **Not now** is also fine, and the Convert menu can fetch them later.
3. Press **Add PDF files** (`Ctrl+O`) and choose your PDFs.
4. Press **Convert** (`Ctrl+Enter`). Progress is spoken and shown, step by step.
5. Press **Listen** (`Ctrl+L`) to hear the document, or **Save audio** (`Ctrl+S`) to write it to a WAV file.

For a screen reader, the window is laid out to be read rather than looked at. Focus opens on a label that says how to drive the window. Every button has its shortcut in its name, so it is announced as `Convert Tab Ctrl+Enter`. The chosen files are one flat list, read one per line. Progress is a list of steps such as "Read page 4 of 20", so any part of it can be re-read at any time, and each change is also written to the status line and spoken.

Keys: `Alt` for the menu bar, `Tab` and `Shift+Tab` to move, `Delete` to remove the selected file, `Escape` to cancel a conversion, `F1` for the full list of shortcuts.

## How it works

1. The PDF is read with [Indra OCR](https://github.com/datalab-to/indra) on the CPU. It uses the PDF's own text layer where that layer is good and OCRs the pages where it is not, which is what makes old Kruti Dev and DevLys Hindi PDFs readable at all. Pages are rasterised at 200 dpi.
2. The document is rebuilt from the OCR layout: headings, paragraphs, lists, tables, captions.
3. The Devanagari is cleaned up: sequences that no correct word can contain are repaired, and nothing else is changed.
4. A real `.docx` is written, with Word's own styles for headings, tables with `w:tblHeader` on the first row, list numbering, a document title and a document language.

Nothing leaves the machine. The only network use is the one-time model download.

### Hindi cleanup

OCR of Devanagari mixes up a few shapes, and the confusions are not simple substitutions: `ज्ञ` is sometimes a misread `जा`, but `ज्ञान` is a real word, and `प्रेम`, `शास्त्र` and `पश्चिम` are all correct. A blanket replace would quietly wreck them.

So the pass repairs only sequences that no correct Devanagari word contains: Unicode NFC, a vowel sign sitting on a halant (`श्ि` becomes `शि`), a word starting with a vowel sign (`िक` becomes `कि`), a doubled halant, a zero-width joiner inside a conjunct, a nukta written as a separate mark, and the spaces around a danda. A zero-width non-joiner straight after a halant is real Devanagari and is kept, and `ज्ञ`, `प्र` and `श्च` are left exactly as the OCR produced them. Turn the pass off with `--no-normalize`.

### Speech

The default engine is the one already in Windows (SAPI). Nothing is downloaded for it and nothing is redistributed. The app lists the voices it finds, matches them by language rather than by name, and if there is no Hindi voice it says so plainly instead of reading Hindi in an English voice.

Optional engines are not bundled, all offline:

- **Phonon** (`phonon-40m-hi`): good Hindi, CPU, small. The weights are **CC BY-NC 4.0** (non-commercial) and gated on Hugging Face, so the app cannot fetch them itself. Install `ptts`, download the model under your own Hugging Face account, and point `PHONON_MODEL_DIR` at the folder.
- **Piper** Hindi voices: also non-commercial, not bundled for the same reason.

## Tested

Fully tested on Windows.

## Known limits

- Windows does not ship with a Hindi voice, so **Listen** says so in Hindi and English instead of reading Hindi in an English voice. Adding Hindi under Settings, Time and language, Language and region gives it a voice to use.
- Tables with merged cells or multi-level headers can lose their structure when the page is read.
- A page the OCR engine cannot read is not lost: the document marks where it was and the result says how many pages are missing, but that page's text is not in the Word file.

## Contributing and feedback

Bug reports are welcome as issues, especially a PDF that converts badly; a sample file and what came out is the most useful report there is. If you find any bug or suggestion, please give your feedback at kumawatabhishek755@gmail.com. Pull requests should be small and do one thing. Before sending one, run `python3 -m ruff check .` and `pytest tests`; the same two run on every push.

To build from source:

```bash
pip install -r requirements.txt
python -m pdf_to_accessible_docx in.pdf -o out.docx     # headless
python app.py                                            # the window
pytest tests                                             # real conversions
```

The Windows installer is built on a Windows machine:

```bat
pip install -r requirements-build.txt
pyinstaller packaging\pdf_to_accessible_word.spec
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" packaging\installer.iss
```

## Licence

The app's code is MIT (see `LICENSE`), (c) 2026 Abhishek Kumawat. Anyone can use it, copy it, change it and share it. The licence covers this app's own code only, so nothing here restricts what you do with your own Phonon or Piper models. The Indra OCR models are not covered by that licence; see `THIRD_PARTY.md`.
