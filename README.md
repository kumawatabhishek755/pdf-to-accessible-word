# PDF to Accessible Word

Turn any PDF into a Word file that a screen reader can actually read: real
heading levels, real tables with a marked header row, real lists, a document
title and the document language. It runs entirely on your own Windows computer.
No account, no cloud, nothing uploaded.

**Source:** https://github.com/kumawatabhishek755/pdf-to-accessible-word

---

## हिन्दी में (Hindi)

यह ऐप किसी भी पीडीएफ़ को ऐसी वर्ड फ़ाइल में बदलता है जिसे स्क्रीन रीडर ठीक से
पढ़ सके: असली हेडिंग स्तर, असली टेबल जिनकी हेडर पंक्ति चिह्नित होती है, असली
सूचियाँ, दस्तावेज़ का शीर्षक और दस्तावेज़ की भाषा। सब कुछ आपके कंप्यूटर पर ही
होता है। कोई अकाउंट नहीं, कोई क्लाउड नहीं, कुछ भी अपलोड नहीं होता।

**डाउनलोड**

इंस्टॉलर यहाँ से डाउनलोड कीजिए:

    https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases/download/v1.0.0/PDF-to-Accessible-Word-Setup-1.0.0.exe

सारे रिलीज़: https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases

इंस्टॉलर पर हस्ताक्षर (code sign) नहीं हैं, इसलिए विंडोज़ "Windows protected
your PC" दिखाएगा। **More info** दबाइए, फिर **Run anyway** दबाइए। यह चेतावनी
हस्ताक्षर की कमी के बारे में है, फ़ाइल के बारे में नहीं।

अगर आप खुद बनाना चाहें, तो हर सफल CI रन की Actions टैब पर ऐप फ़ोल्डर और
इंस्टॉलर आर्टिफ़ैक्ट के रूप में भी रहते हैं; वह वैकल्पिक रास्ता है।

**कैसे चलाएँ**

1. इंस्टॉलर चलाइए। फिर स्टार्ट मेन्यू से "PDF to Accessible Word" खोलिए।
2. पहली बार ऐप पूछेगा कि ओसीआर मॉडल (लगभग 89 मेगाबाइट) डाउनलोड करें या नहीं।
   "Download now" चुनिए। यह एक ही बार होता है, इसके बाद इंटरनेट की ज़रूरत नहीं।
   आप "Not now" भी चुन सकते हैं; बाद में Convert मेन्यू से डाउनलोड कर सकते हैं।
3. **Add PDF files** (Ctrl+O) दबाकर पीडीएफ़ चुनिए।
4. **Convert** (Ctrl+Enter) दबाइए। प्रगति की जानकारी सुनाई देती है और स्क्रीन पर
   दिखती भी है।
5. बनने के बाद **Listen** (Ctrl+L) से दस्तावेज़ सुनिए, या **Save audio** (Ctrl+S)
   से उसे WAV फ़ाइल में सेव कीजिए।

**कीबोर्ड:** Alt से मेन्यू, Tab से बटन, Delete से चुनी हुई फ़ाइल हटाइए,
Escape से कन्वर्ज़न रद्द, F1 से सारे शॉर्टकट।

**ज़रूरी बात:** ऐप आपका डेटा कहीं नहीं भेजता। एकमात्र इंटरनेट उपयोग ओसीआर मॉडल
का एक बार का डाउनलोड है।

**मुफ़्त और ओपन सोर्स:** यह ऐप MIT लाइसेंस के तहत मुफ़्त है, (c) 2026 अभिषेक
कुमावत। कोई भी इसे इस्तेमाल, बदलाव और बाँट सकता है।

**क्या जाँचा गया है:** विंडोज़ पर हमारी टेस्टिंग से यह साबित होता है कि पैकेज
किया हुआ ऐप चलता है, सब कुछ लोड करता है और पीडीएफ़ बदलता है।

विंडो को अभी तक सिर्फ़ लिनक्स डिस्प्ले पर (वर्चुअल एक्स सर्वर पर) देखा गया है;
विंडोज़ डेस्कटॉप पर किसी ने इसे नहीं देखा। विंडोज़ पर ऐप खोलने की कोशिश एक
GitHub रनर पर की गई और वह अटक गई, क्योंकि रनर पर कोई असली डेस्कटॉप नहीं होता।
वह जाँच बाकी है। पहली बार चलाते समय इसे जाँच मानिए, वादा नहीं।

---

## English

### What it does

1. Reads the PDF with [Indra OCR](https://github.com/datalab-to/indra) on the
   CPU. It uses the PDF's own text layer where that layer is good and OCRs the
   pages where it is not, which is what makes old Kruti Dev / DevLys Hindi PDFs
   readable at all.
2. Rebuilds the document from the OCR layout: headings, paragraphs, lists,
   tables, captions.
3. Writes a real `.docx`: `Heading 1/2/3` paragraph styles, `w:tbl` tables with
   `w:tblHeader` on the first row and a table caption, `w:numPr` list numbering,
   a document title and a document language (`hi-IN` by default, `--lang` to
   change it).

### Keyboard only, screen reader only

* The window opens with focus on a label that says how to drive it.
* Every button has its shortcut in its label (`Convert<TAB>Ctrl+Enter`).
* The chosen files are one flat list, read one per line.
* Progress is a list of live steps ("Read page 4 of 20"), so it can be re-read
  at any time, and each change is also written to the status line and spoken.
* `F1` lists every shortcut. `Alt` reaches the menu bar.

### Requirements

* Windows 10 or 11, 64-bit.
* About 1 GB of RAM is enough: one worker, one thread, one page at a time
  (Indra peaks around 600 MB for an A4 page).
* The OCR models (about 89 MB) are downloaded once, on your say-so.

### Install

Download and run the installer:

    https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases/download/v1.0.0/PDF-to-Accessible-Word-Setup-1.0.0.exe

All releases: https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases

Windows will show "Windows protected your PC" when you run it, because the
installer is not code-signed. Click **More info**, then **Run anyway**. That
warning is about the missing signature, not about the file.

Then start "PDF to Accessible Word" from the Start menu. If you would rather
build it yourself, every green CI run also leaves the raw app folder and the
installer as artifacts on the Actions tab; that is the fallback, not the normal
way in.

### Build from source

```bash
pip install -r requirements.txt
python -m pdf_to_accessible_docx in.pdf -o out.docx     # headless
python app.py                                            # the window
pytest tests                                             # real conversions
```

Windows installer, built on a Windows machine:

```bat
pip install -r requirements-build.txt
pyinstaller packaging\pdf_to_accessible_word.spec
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" packaging\installer.iss
```

GitHub Actions does both jobs on `windows-latest` (`.github/workflows/build-windows.yml`):
the headless tests run first, and the installer is built only if they pass.

### Speech (the Listen feature)

The shipped default is the speech engine that is already part of Windows
(SAPI). Nothing is downloaded for it and nothing is redistributed. The app
lists the voices it finds; Hindi needs a Hindi voice installed in Windows
settings (Settings, Time and language, Language and region, Add Hindi).

Optional engines, none bundled, all offline:

* **Phonon** (`phonon-40m-hi`): good Hindi, CPU, small. The weights are
  **CC BY-NC 4.0** (non-commercial) and gated on Hugging Face, so the app can
  never fetch them itself: install `ptts`, download the model under your own
  Hugging Face account, and point `PHONON_MODEL_DIR` at the folder.
* **Piper** Hindi voices: also non-commercial. Not bundled for the same reason.

### Free and open source

This app is free software under the MIT licence, (c) 2026 Abhishek Kumawat.
Anyone can use it, copy it, change it and share it. The licence covers this
app's own code only, so nothing here restricts what you do with your own Phonon
or Piper models.

### What the CI proves, and what it does not

The Windows CI job runs the headless tests on real PDFs, builds the app, runs
the packaged exe's self test, and builds the installer. That proves the packaged
exe starts, imports everything and converts on Windows.

The window itself has only been seen on a Linux display, under a virtual X
server: nobody has looked at it on a Windows desktop yet. A Windows GUI launch
was attempted on a GitHub runner and stalled - the runner has no interactive
desktop, and a first-run dialog had nothing to click. That test is pending.
Treat the first run as a check, not a promise.

### What is not verified

* The window has not been launched on a Windows desktop yet (see above).
* Indra OCR says it is tested on Linux and macOS only. It is not a supported
  Windows platform upstream. It does install and run on Windows in CI (see the
  Actions tab), but that is our test, not the upstream project's promise.
* Complex tables (merged cells, multi-level headers) can lose structure. That
  is an Indra limitation, not something this app can fix.
* Scanned handwriting and degraded scans read poorly.
* There is no spelling checker. Known Hindi confusions (`श्च`→`श्ि`, `ज्ञ`→`जा`,
  `प्र`→`पर`, dropped or added anusvara) are not flagged yet.

### Licence

The app's code is MIT (see `LICENSE`). The Indra OCR models are not covered by
that licence; see `THIRD_PARTY.md`.
