# PDF to Accessible Word

Turn any PDF into a Word file a screen reader can actually read: real heading
levels, real tables with a marked header row, real lists, a document title and
the document language. It runs entirely on your own Windows computer. No
account, no cloud, nothing uploaded.

**Source:** https://github.com/kumawatabhishek755/pdf-to-accessible-word

---

## हिन्दी में (Hindi)

यह ऐप किसी भी पीडीएफ़ को ऐसी वर्ड फ़ाइल में बदलता है जिसे स्क्रीन रीडर ठीक से
पढ़ सके: असली हेडिंग स्तर, असली टेबल जिनकी हेडर पंक्ति चिह्नित होती है, असली
सूचियाँ, दस्तावेज़ का शीर्षक और दस्तावेज़ की भाषा। सब कुछ आपके कंप्यूटर पर ही
होता है। कोई अकाउंट नहीं, कोई क्लाउड नहीं, कुछ भी अपलोड नहीं होता।

**डाउनलोड**

दो तरीके हैं, दोनों में से कोई एक चुनिए।

1. इंस्टॉलर (सामान्य तरीका)। स्टार्ट मेन्यू में ऐप जुड़ जाता है:

    https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases/download/v1.0.1/PDF-to-Accessible-Word-Setup-1.0.1.exe

2. पोर्टेबल ज़िप (इंस्टॉल किए बिना)। ज़िप खोलिए और अंदर की exe चलाइए:

    https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases/download/v1.0.1/PDF-to-Accessible-Word-Portable-Windows.zip

सारे रिलीज़: https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases

इंस्टॉलर पर हस्ताक्षर (code sign) नहीं हैं, इसलिए विंडोज़ "Windows protected
your PC" दिखाएगा। **More info** दबाइए, फिर **Run anyway** दबाइए। यह चेतावनी
हस्ताक्षर की कमी के बारे में है, फ़ाइल के बारे में नहीं। पोर्टेबल ज़िप की exe के
लिए भी यही बात है।

अगर आप खुद बनाना चाहें, तो हर सफल CI रन की Actions टैब पर ऐप फ़ोल्डर, इंस्टॉलर
और पोर्टेबल ज़िप आर्टिफ़ैक्ट के रूप में भी रहते हैं; वह वैकल्पिक रास्ता है।

**पोर्टेबल कॉपी**

ज़िप खोलने पर एक फ़ोल्डर मिलेगा। उसे जहाँ चाहें रखिए (डेस्कटॉप, दस्तावेज़, या
पेन ड्राइव) और अंदर की "PDF to Accessible Word" चलाइए। इसकी सेटिंग्स और ओसीआर
मॉडल उसी फ़ोल्डर के `data` में रहते हैं, `%APPDATA%` में नहीं। इसलिए पूरा फ़ोल्डर
दूसरे कंप्यूटर पर ले जाया जा सकता है और मॉडल साथ चलते हैं, दोबारा डाउनलोड नहीं
करने पड़ते। उस फ़ोल्डर में लिखने की अनुमति होनी चाहिए; अगर नहीं है तो ऐप साफ़
संदेश दिखाकर बंद हो जाता है, क्रैश नहीं होता।

**कैसे चलाएँ**

1. इंस्टॉलर चलाइए, या पोर्टेबल फ़ोल्डर की exe चलाइए।
2. पहली बार ऐप पूछेगा कि ओसीआर मॉडल (लगभग 89 मेगाबाइट) डाउनलोड करें या नहीं।
   "Download now" चुनिए। यह एक ही बार होता है, इसके बाद इंटरनेट की ज़रूरत नहीं।
   आप "Not now" भी चुन सकते हैं; बाद में Convert मेन्यू से डाउनलोड कर सकते हैं।
3. **Add PDF files** (Ctrl+O) दबाकर पीडीएफ़ चुनिए।
4. **Convert** (Ctrl+Enter) दबाइए। प्रगति की जानकारी सुनाई देती है और स्क्रीन पर
   दिखती भी है।
5. बनने के बाद **Listen** (Ctrl+L) से दस्तावेज़ सुनिए, या **Save audio** (Ctrl+S)
   से उसे WAV फ़ाइल में सेव कीजिए।

**जाँचने वाली पंक्तियाँ (Ctrl+R)**

ओसीआर कभी-कभी अक्षर बदल देता है: ज्ञ की जगह जा, प्र की जगह पर, श्च की जगह शि।
लेकिन ज्ञान, प्रेम और शास्त्र सही शब्द हैं, इसलिए ऐप इन्हें अपने आप नहीं बदलता।
वह ऐसी पंक्तियों की सूची दिखाता है जिन्हें इंसान को देखना चाहिए, और हर पंक्ति के
साथ बताता है कि कौन-सा शब्द संदिग्ध है। जो गलतियाँ किसी सही शब्द में हो ही नहीं
सकतीं (जैसे हलंत पर लगी मात्रा, दो हलंत, दंडे के आगे-पीछे की जगह), वे अपने आप
ठीक हो जाती हैं।

**कीबोर्ड:** Alt से मेन्यू, Tab से बटन, Delete से चुनी हुई फ़ाइल हटाइए,
Escape से कन्वर्ज़न रद्द, Ctrl+R से जाँचने वाली पंक्तियाँ, F1 से सारे शॉर्टकट।

**ज़रूरी बात:** ऐप आपका डेटा कहीं नहीं भेजता। एकमात्र इंटरनेट उपयोग ओसीआर मॉडल
का एक बार का डाउनलोड है।

**मुफ़्त और ओपन सोर्स:** यह ऐप MIT लाइसेंस के तहत मुफ़्त है, (c) 2026 अभिषेक
कुमावत। कोई भी इसे इस्तेमाल, बदलाव और बाँट सकता है।

**क्या जाँचा गया है:** हमारी विंडोज़ टेस्टिंग से यह साबित होता है कि पैकेज किया
हुआ ऐप चलता है, सब कुछ लोड करता है और पीडीएफ़ बदलता है। विंडो को विंडोज़ पर
UI Automation से चलाकर भी जाँचा गया है: हर बटन, F1, Ctrl+O, Ctrl+Enter और
कन्वर्ज़न के दौरान बदलता स्टेटस। यह वही जानकारी है जो स्क्रीन रीडर पढ़ता है।
किसी ने इसे अभी हाथ से, NVDA के साथ, असली डेस्कटॉप पर नहीं चलाया। पहली बार
चलाते समय इसे जाँच मानिए, वादा नहीं।

---

## English

### What it does

1. Reads the PDF with [Indra OCR](https://github.com/datalab-to/indra) on the
   CPU. It uses the PDF's own text layer where that layer is good and OCRs the
   pages where it is not, which is what makes old Kruti Dev / DevLys Hindi PDFs
   readable at all.
2. Rebuilds the document from the OCR layout: headings, paragraphs, lists,
   tables, captions.
3. Cleans up the Devanagari: repairs sequences no correct word can contain, and
   lists the doubtful words for a person instead of guessing (see
   [Hindi cleanup](#hindi-cleanup-what-is-repaired-and-what-is-only-flagged)).
4. Writes a real `.docx`: `Heading 1/2/3` paragraph styles, `w:tbl` tables with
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
* `Ctrl+R` opens the list of lines that may hold a misread word.

### Requirements

* Windows 10 or 11, 64-bit.
* About 1 GB of RAM is enough: one worker, one thread, one page at a time
  (Indra peaks around 600 MB for an A4 page).
* The OCR models (about 89 MB) are downloaded once, on your say-so.

### Install

Two downloads. Pick one.

**The installer**, which adds a Start menu entry:

    https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases/download/v1.0.1/PDF-to-Accessible-Word-Setup-1.0.1.exe

**The portable zip**, which needs no installation:

    https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases/download/v1.0.1/PDF-to-Accessible-Word-Portable-Windows.zip

All releases: https://github.com/kumawatabhishek755/pdf-to-accessible-word/releases

Windows will show "Windows protected your PC" when you run either one, because
they are not code-signed. Click **More info**, then **Run anyway**. That
warning is about the missing signature, not about the file.

If you would rather build it yourself, every green CI run also leaves the raw
app folder, the installer and the portable zip as artifacts on the Actions tab;
that is the fallback, not the normal way in.

### The portable copy

Unzip it and run `PDF to Accessible Word.exe` from the folder. A file named
`portable.flag` sits next to the exe, and that file is the whole difference:
while it is there, the app keeps its settings and the OCR models in a `data`
folder inside that same folder, instead of `%APPDATA%` and the user's Hugging
Face cache. So the whole folder can be moved to another PC, or carried on a pen
drive, with the models already in it and no second download.

The folder has to be writable. If it is not (a read-only share, a
write-protected card), the app says so in one sentence and closes, rather than
crashing or pretending it saved something.

The path is always worked out from where the exe really sits, not from the
current working directory, so a shortcut or the Start menu cannot send the data
folder somewhere else. Without the marker file, the app behaves exactly like the
installed one.

### Hindi cleanup: what is repaired and what is only flagged

OCR of Devanagari mixes up a few shapes, and the confusions are not
substitutions. `ज्ञ` is sometimes `जा`, and `ज्ञान` is also a real word. So the
pass is split in two, and the split is the point.

**Repaired automatically** - sequences no correct Devanagari word contains, so
fixing them cannot damage a good word:

| What | Example | Why it is safe |
| --- | --- | --- |
| Unicode NFC | `e` + combining acute becomes `é` | the same text, one spelling |
| A vowel sign sitting on a halant | `श्ि` becomes `शि` | a vowel sign needs a consonant, never a halant |
| A word starting with a vowel sign | `िक` becomes `कि` | `ि` is written before its consonant, but cannot start a word |
| A doubled halant | `क््ष` becomes `क्ष` | one consonant has one halant |
| A zero-width joiner inside a conjunct | `क्श` becomes `क्ष` | the joiner only breaks the conjunct |
| A nukta written as a separate mark | `क` + `़` becomes `क़` | the same letter, one character |
| Spaces around a danda | `राम।सीता` becomes `राम। सीता` | a danda takes no space before it and one after |

A zero-width non-joiner straight after a halant is real Devanagari (an explicit
halant) and is kept.

**Listed for a person, never changed** - correct words and misreads look the
same:

* `ज्ञ` (often a misread `जा`)
* `प्र` (often a misread `पर`)
* `श्च` (often a misread `शि`)
* an anusvara straight after a halant, and two anusvaras in a row

Each one becomes a line in the "lines to review" list with the line number, the
word and what to compare it with, and the list is ranked with a small built-in
list of common Hindi words: a word the list knows (`ज्ञान`, `प्रेम`, `शास्त्र`,
`पश्चिम`) is marked "probably fine" and sorted last, an unknown one is marked
"check". You can add your own words, one per line, in `data/words.txt` next to
the settings.

Turn the whole pass off with `--no-normalize` on the command line.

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

GitHub Actions (`.github/workflows/build-windows.yml`) does all of it on
`windows-latest`: the headless tests run first, then the app, the installer and
the portable zip are built, then the window is driven through UI Automation and
the extracted portable zip is used like a pen drive copy. The release is only
published when the headless tests and the UI Automation run both pass.

### Speech (the Listen feature)

The shipped default is the speech engine that is already part of Windows
(SAPI). Nothing is downloaded for it and nothing is redistributed. The app
lists the voices it finds; Hindi needs a Hindi voice installed in Windows
settings (Settings, Time and language, Language and region, Add Hindi). It
matches the voice by language, never by name, and if there is no Hindi voice it
says so plainly, in Hindi and English, instead of reading Hindi in an English
voice.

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

On `windows-latest`, every run:

* the headless tests convert four real PDFs, including one correct Hindi page
  that the cleanup pass must not damage;
* the packaged exe passes its self test;
* the installer and the portable zip are built, and the zip is checked to
  contain `portable.flag` beside the exe;
* the extracted portable zip runs with no installation, downloads its models
  into its own `data` folder and converts a PDF there;
* the window is driven through UI Automation: the first-run dialog appears and
  can be declined, every button is enabled, focusable and carries its shortcut
  in its accessible name, `F1` opens the shortcut list, `Ctrl+O` opens the file
  dialog and adds a file, `Ctrl+Enter` converts, the live status changes while
  it does, and the tree is written to the log as evidence. Each launch is killed
  if it takes longer than two minutes.

What that still does not prove: nobody has driven it by hand with NVDA or
Narrator on a real desktop. The automation says the accessibility tree is right;
it does not hear the voice. Treat the first run as a check, not a promise.

### What is not verified

* Nobody has used it by hand with a screen reader on a Windows desktop yet (see
  above).
* SAPI audio export (Save audio) runs, but the WAV it writes has not been
  listened to on a machine with a sound card.
* Indra OCR says it is tested on Linux and macOS only. It is not a supported
  Windows platform upstream. It does install and run on Windows in CI (see the
  Actions tab), but that is our test, not the upstream project's promise.
* Complex tables (merged cells, multi-level headers) can lose structure. That
  is an Indra limitation, not something this app can fix.
* Scanned handwriting and degraded scans read poorly.
* There is no spelling checker and no dictionary. The cleanup pass repairs only
  sequences that cannot be valid, and flags the confusions it cannot settle; it
  will miss misreads that do not fit one of those patterns.

### Licence

The app's code is MIT (see `LICENSE`). The Indra OCR models are not covered by
that licence; see `THIRD_PARTY.md`.
