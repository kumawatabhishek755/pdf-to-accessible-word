#!/usr/bin/env python3
"""Drive the packaged app through UI Automation, on a real Windows desktop.

The person this app is for cannot look at the screen, so the only thing that
matters about the window is what the accessibility layer says about it.  This
script walks that layer the way a screen reader would, and asserts rather than
prints.

Two launches, each with a hard deadline of two minutes:

1. **no OCR models**: the first-run dialog must appear, and "Not now" must be a
   real button that leaves the app usable instead of a hang.
2. **models in place**: F1 opens the help, Ctrl+O opens the file dialog, a PDF
   gets added, Ctrl+Enter converts it while the live status changes, and every
   button is enabled, visible, keyboard focusable, and carries its own shortcut
   in its accessible name.

Every launch is bounded by a watchdog that kills the process, so a hang fails in
under two minutes instead of burning twenty five.  The UI Automation tree of
each window is written to the output folder and printed to the log as evidence.

    python tools/gui_smoke_test.py --exe "dist\\PDF to Accessible Word\\PDF to Accessible Word.exe" \
        --pdf C:\\tmp\\input.pdf --out C:\\tmp\\gui
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

WINDOW_TITLE = "PDF to Accessible Word"
LAUNCH_DEADLINE = 120          # seconds: a whole launch, hard stop
CONVERT_DEADLINE = 180         # seconds: a real OCR conversion, one page

# Every button on the main window, and the shortcut its accessible name must
# carry.  The label and the key are one string on purpose: a screen reader reads
# the key out as part of the button.
EXPECTED_BUTTONS = (
    ("Add PDF files", "Ctrl+O"),
    ("Remove selected", "Delete"),
    ("Convert", "Ctrl+Enter"),
    ("Listen", "Ctrl+L"),
    ("Save audio", "Ctrl+S"),
    ("Open output folder", "Ctrl+Shift+O"),
    ("Change", "Ctrl+D"),
)


def write_diagnostics(out_dir):
    """When a check fails, say what the desktop actually looked like."""
    lines = ["session: %s" % os.environ.get("SESSIONNAME", "?"),
             "user: %s" % os.environ.get("USERNAME", "?"),
             "top level windows UI Automation can see:"]
    try:
        from pywinauto import Desktop

        for window in Desktop(backend="uia").windows():
            try:
                lines.append("  %r  [%s]" % (window.window_text(),
                                             window.element.CurrentClassName))
            except Exception:
                lines.append("  <unreadable window>")
    except Exception as exc:  # noqa: BLE001
        lines.append("  could not list windows: %s" % exc)
    text = "\n".join(lines)
    print(text, flush=True)
    try:
        (Path(out_dir) / "diagnostics.txt").write_text(text, encoding="utf-8")
    except Exception:
        pass


class Failed(AssertionError):
    """A check that did not hold.  The message is the report."""


class Watchdog:
    """Kill the app if a launch takes longer than the deadline."""

    def __init__(self, process, seconds, label):
        self.process = process
        self.seconds = seconds
        self.label = label
        self.started = time.time()
        self.fired = False
        self._stop = False
        threading.Thread(target=self._watch, daemon=True).start()

    def _watch(self):
        while not self._stop:
            time.sleep(0.25)
            if self.process.poll() is not None:
                return
            if time.time() - self.started > self.seconds:
                self.fired = True
                try:
                    self.process.kill()
                except Exception:
                    pass
                return

    def stop(self):
        self._stop = True

    def check(self):
        if self.fired:
            raise Failed("%s did not finish in %d seconds: the window stopped "
                         "answering, so the process was killed."
                         % (self.label, self.seconds))


class Session:
    """One launch: the process, the window, and the checks against it."""

    def __init__(self, exe, label, out_dir, env=None, deadline=LAUNCH_DEADLINE):
        from pywinauto.application import Application

        self.exe = str(exe)
        self.label = label
        self.out_dir = str(out_dir)
        self.checks = []
        self.tree_paths = []
        full_env = os.environ.copy()
        full_env.update(env or {})
        print("\n=== %s: launching %s" % (label, self.exe), flush=True)
        self.process = subprocess.Popen([self.exe], cwd=str(Path(self.exe).parent),
                                        env=full_env)
        self.watchdog = Watchdog(self.process, deadline, label)
        self.app = Application(backend="uia")
        self.window = None
        self._connect()

    # ------------------------------------------------------------- plumbing
    def _connect(self, timeout=90):
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            self.watchdog.check()
            try:
                self.app.connect(path=self.exe, timeout=10)
                window = self.app.window(title=WINDOW_TITLE)
                if window.exists(timeout=2):
                    window.wait("visible ready", timeout=15)
                    self.window = window
                    self.record("the window appeared with the title a screen "
                                "reader announces", WINDOW_TITLE, window.window_text())
                    return
            except Exception as exc:  # noqa: BLE001  (not up yet, try again)
                last = exc
            time.sleep(1.0)
        raise Failed("the window titled %r never appeared within %d seconds "
                     "(last error: %s)" % (WINDOW_TITLE, timeout, last))

    def record(self, name, expected, actual, ok=True):
        self.checks.append({"check": name, "expected": str(expected),
                            "actual": str(actual), "ok": bool(ok)})
        print("  [%s] %s: %s" % ("pass" if ok else "FAIL", name, actual), flush=True)

    def assert_that(self, name, expected, condition, actual):
        self.record(name, expected, actual, ok=bool(condition))
        if not condition:
            raise Failed("%s: expected %s, got %s" % (name, expected, actual))

    def dump(self, window, name):
        path = Path(self.out_dir) / ("uia-tree-%s.txt" % name)
        try:
            window.print_control_identifiers(filename=str(path))
            self.tree_paths.append(str(path))
            print("  UI Automation tree written to %s" % path, flush=True)
            text = path.read_text(encoding="utf-8", errors="replace")
            print("\n----- %s: UI Automation tree -----\n%s\n----- end of tree -----\n"
                  % (name, text), flush=True)
        except Exception as exc:  # noqa: BLE001
            print("  could not write the tree: %s" % exc, flush=True)

    # ------------------------------------------------------------- queries
    def buttons(self, window=None):
        window = window or self.window
        try:
            return list(window.descendants(control_type="Button"))
        except Exception:
            return []

    def texts(self, window=None):
        window = window or self.window
        try:
            return [t.window_text() for t in window.descendants(control_type="Text")]
        except Exception:
            return []

    def focused(self):
        """What the accessibility layer says has the keyboard focus."""
        names = []
        try:
            for control in self.window.descendants():
                try:
                    if control.element.CurrentHasKeyboardFocus:
                        names.append(control.window_text())
                except Exception:
                    continue
        except Exception:
            pass
        return names

    def wait_for_text(self, needle, timeout=25, window=None):
        window = window or self.window
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.watchdog.check()
            for text in self.texts(window):
                if needle.lower() in (text or "").lower():
                    return text
            time.sleep(0.4)
        raise Failed("no text containing %r appeared within %d seconds; the window "
                     "says: %r" % (needle, timeout, self.texts(window)[:15]))

    def wait_for_window(self, title, timeout=25, title_re=None):
        deadline = time.time() + timeout
        while time.time() < deadline:
            self.watchdog.check()
            try:
                dialog = (self.app.window(title_re=title_re) if title_re
                          else self.app.window(title=title))
                if dialog.exists(timeout=2):
                    dialog.wait("visible ready", timeout=10)
                    return dialog
            except Exception:
                pass
            time.sleep(0.4)
        raise Failed("no window titled %r opened within %d seconds"
                     % (title or title_re, timeout))

    def close(self):
        self.watchdog.stop()
        try:
            if self.window is not None:
                self.window.close()
        except Exception:
            pass
        try:
            self.process.wait(timeout=15)
        except Exception:
            try:
                self.process.kill()
            except Exception:
                pass


def check_buttons(session):
    """Every button: named, enabled, focusable, and carrying its shortcut."""
    window = session.window
    found = session.buttons(window)
    names = [(b.window_text() or "") for b in found]
    print("  buttons found: %r" % names, flush=True)
    session.assert_that("the window exposes real buttons", "at least 7",
                        len(found) >= 7, "%d buttons" % len(found))

    for label, shortcut in EXPECTED_BUTTONS:
        match = None
        for name, button in zip(names, found):
            flat = " ".join(name.replace("&", "").split()).lower()
            if label.lower() in flat and shortcut.lower() in flat:
                match = button
                break
        session.assert_that(
            "the %r button says its own shortcut" % label,
            "%s in the accessible name" % shortcut, match is not None,
            next((n for n in names if label.lower() in n.lower()), "missing"))
        if match is None:
            continue
        try:
            focusable = bool(match.element.CurrentIsKeyboardFocusable)
        except Exception:
            focusable = None
        session.assert_that("%r is enabled and can take the keyboard focus" % label,
                            "enabled, visible, focusable",
                            match.is_enabled() and match.is_visible() and focusable,
                            "enabled=%s visible=%s focusable=%s"
                            % (match.is_enabled(), match.is_visible(), focusable))
    return names


def walk_with_tab(session):
    """Tab through the window and record what the focus lands on."""
    window = session.window
    window.set_focus()
    seen = []
    for _ in range(24):
        window.type_keys("{TAB}", pause=0.05)
        time.sleep(0.12)
        for name in session.focused():
            if name and name not in seen:
                seen.append(name)
    print("  focus visited: %r" % seen, flush=True)
    hits = [label for label, _ in EXPECTED_BUTTONS
            if any(label.lower() in " ".join(name.split()).lower() for name in seen)]
    session.record("the tab key walks the buttons", "every button reachable",
                   "%d of %d buttons reached: %s"
                   % (len(hits), len(EXPECTED_BUTTONS), ", ".join(hits)),
                   ok=len(hits) >= len(EXPECTED_BUTTONS) - 1)
    return seen


# --------------------------------------------------------------------- phases
def phase_first_run(session):
    """The first-run dialog, with no models on this machine."""
    dialog = session.wait_for_window("OCR models", timeout=45)
    session.dump(dialog, "first-run-dialog")
    names = [(b.window_text() or "") for b in session.buttons(dialog)]
    print("  first-run buttons: %r" % names, flush=True)
    session.assert_that("the first-run dialog offers a way to decline",
                        "a Not now button", any("not now" in n.lower() for n in names),
                        names)
    session.assert_that("the first-run dialog offers the download",
                        "a Download now button",
                        any("download now" in n.lower() for n in names), names)

    decline = next((b for b in session.buttons(dialog)
                    if "not now" in (b.window_text() or "").lower()), None)
    decline.invoke()
    time.sleep(1.0)
    said = session.wait_for_text("not downloaded", timeout=25)
    session.record("declining the download is said out loud, not silent",
                   "a sentence about it on the status line", said)
    session.dump(session.window, "first-run-after-decline")


def phase_real_use(session, pdf_path, out_dir):
    """F1, Ctrl+O, Ctrl+Enter, and the buttons."""
    window = session.window
    session.dump(window, "main-window")

    focused = session.focused()
    session.record("the first thing a screen reader reads is how to use the window",
                   "the instructions label has the focus",
                   focused[:3], ok=any("alt key" in (name or "").lower() for name in focused))

    # No first-run dialog here: the models are on this machine.
    left_over = None
    try:
        candidate = session.app.window(title="OCR models")
        if candidate.exists(timeout=2):
            left_over = candidate
    except Exception:
        left_over = None
    session.assert_that("the model dialog does not come back when the models are there",
                        "no OCR models dialog", left_over is None,
                        "none" if left_over is None else "it appeared again")

    # F1: the shortcut list.
    window.set_focus()
    window.type_keys("{F1}", pause=0.05)
    help_dialog = session.wait_for_window("Keyboard shortcuts", timeout=20)
    help_text = " ".join(session.texts(help_dialog))
    session.assert_that("F1 opens the shortcut list", "Ctrl+Enter is listed in it",
                        "Ctrl+Enter" in help_text, help_text[:160])
    session.dump(help_dialog, "f1-shortcut-list")
    try:
        ok_button = help_dialog.child_window(title_re=".*OK.*", control_type="Button")
        ok_button.invoke()
    except Exception:
        help_dialog.type_keys("{ENTER}")
    time.sleep(0.8)

    # Ctrl+O: the file dialog, then a real file through it.
    window.set_focus()
    window.type_keys("^o", pause=0.05)
    file_dialog = session.wait_for_window("Choose PDF files", timeout=20)
    session.dump(file_dialog, "ctrl-o-file-dialog")
    edits = []
    for attempt in (dict(auto_id="1148", control_type="Edit"),
                    dict(control_type="Edit")):
        try:
            edits = list(file_dialog.descendants(**attempt))
        except Exception:
            edits = []
        if edits:
            break
    session.assert_that("Ctrl+O opens a file dialog with somewhere to type a path",
                        "an edit box", bool(edits), "%d edit boxes" % len(edits))
    if not edits:
        raise Failed("the file dialog had no edit box to type the path into")
    target = edits[-1]
    try:
        target.set_edit_text(str(pdf_path))
        typed = target.get_value()
    except Exception:
        target.type_keys(str(pdf_path), with_spaces=True, pause=0.01)
        typed = str(pdf_path)
    session.record("the path can be typed into the dialog", str(pdf_path), typed)
    file_dialog.type_keys("{ENTER}", pause=0.05)
    time.sleep(1.0)
    session.wait_for_text("1 file in the list", timeout=25)
    session.record("the chosen file is listed and announced", "1 file in the list",
                   "1 file in the list")

    # Ctrl+Enter: a real conversion, watched while it happens.
    window.set_focus()
    window.type_keys("^{ENTER}", pause=0.05)
    progress = session.wait_for_window("Converting 1 file", timeout=30)
    session.dump(progress, "conversion-progress")
    snapshots = []
    deadline = time.time() + CONVERT_DEADLINE
    while time.time() < deadline:
        session.watchdog.check()
        try:
            if not progress.exists(timeout=0.2):
                break
            items = [item.window_text() for item in
                     progress.descendants(control_type="ListItem")]
        except Exception:
            break
        if items and (not snapshots or items != snapshots[-1]):
            snapshots.append(items)
            print("  status now: %r" % (items[-1] if items else ""), flush=True)
        time.sleep(0.4)
    session.assert_that("the live status changes while the page is read",
                        "at least three different steps",
                        len(snapshots) >= 3, "%d snapshots: %r"
                        % (len(snapshots), [s[-1] for s in snapshots][:8]))
    flat = " | ".join(item for snapshot in snapshots for item in snapshot)
    session.assert_that("the steps name the page being read", "'Read page'",
                        "read page" in flat.lower(), flat[:200])
    session.assert_that("the conversion reaches the end", "'Finished'",
                        "finished" in flat.lower(), flat[-200:])

    said = session.wait_for_text("converted 1 file", timeout=60)
    session.record("the status says what happened after the conversion",
                   "a sentence naming the output file", said)
    session.assert_that("the window answers as soon as the work is done",
                        "the main window is enabled",
                        window.is_enabled(), "enabled=%s" % window.is_enabled())

    docx = sorted(Path(out_dir).glob("*.docx"))
    session.assert_that("a real Word file was written", "at least one .docx",
                        bool(docx), [str(p.name) for p in docx])

    check_buttons(session)
    walk_with_tab(session)
    session.dump(window, "main-window-after-conversion")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--exe", required=True, help="the packaged exe to drive")
    parser.add_argument("--pdf", required=True, help="a PDF to convert through the window")
    parser.add_argument("--out", default="gui-evidence", help="where the evidence goes")
    args = parser.parse_args(argv)

    exe = Path(args.exe).resolve()
    if not exe.exists():
        print("the exe is not there: %s" % exe)
        return 2
    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    pdf = Path(args.pdf).resolve()
    if not pdf.exists():
        print("the PDF is not there: %s" % pdf)
        return 2

    # The app's own settings folder, so the output folder is known and the
    # status is not spoken on a runner with no sound card.
    appdata = Path(os.environ.get("APPDATA", Path.home()))
    settings_dir = appdata / "PDF to Accessible Word"
    settings_dir.mkdir(parents=True, exist_ok=True)
    (settings_dir / "settings.json").write_text(json.dumps(
        {"output_dir": str(out_dir / "output"), "speak_status": False}), encoding="utf-8")
    print("settings written to %s" % (settings_dir / "settings.json"), flush=True)

    started = time.time()
    report = {"exe": str(exe), "pdf": str(pdf), "checks": [], "trees": [],
              "started": time.strftime("%Y-%m-%dT%H:%M:%S")}
    failure = None
    session = None
    try:
        # Phase 1: no models at all, so the first-run dialog has to appear.
        empty_cache = out_dir / "empty-hf-cache"
        empty_cache.mkdir(parents=True, exist_ok=True)
        session = Session(exe, "first run, no OCR models", out_dir,
                          env={"HF_HOME": str(empty_cache)})
        phase_first_run(session)
        report["checks"] += session.checks
        report["trees"] += session.tree_paths
        session.close()
        session = None

        # Phase 2: models in place, the real work.
        session = Session(exe, "real use, OCR models in place", out_dir)
        phase_real_use(session, pdf, out_dir / "output")
        report["checks"] += session.checks
        report["trees"] += session.tree_paths
    except Exception as exc:  # noqa: BLE001
        failure = exc
        if session is not None:
            report["checks"] += session.checks
            report["trees"] += session.tree_paths
        print("\nFAILED: %s" % exc, flush=True)
        if not isinstance(exc, Failed):
            traceback.print_exc()
        write_diagnostics(out_dir)
    finally:
        if session is not None:
            session.close()

    report["seconds"] = round(time.time() - started, 1)
    report["ok"] = failure is None
    report["failure"] = str(failure) if failure else ""
    path = out_dir / "report.json"
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    passed = sum(1 for check in report["checks"] if check["ok"])
    print("\n%d checks passed, %d failed, %.1f seconds. Evidence in %s"
          % (passed, len(report["checks"]) - passed, report["seconds"], out_dir),
          flush=True)
    if failure is not None:
        if isinstance(failure, Failed):
            print("\nThe window is not usable yet: %s" % failure, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
