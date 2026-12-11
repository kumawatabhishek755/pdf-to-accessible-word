"""Small helpers the window needs that do not need a window to be tested."""

from __future__ import annotations


def step_dialog(dialog, text, fraction=None):
    """Tell the progress window, unless the user has already closed it.

    After a cancel the window can be gone while the worker is still finishing a
    page.  A bare CallAfter would then raise inside the main loop, and that ends
    the whole app mid-conversion.
    """
    try:
        dialog.step(text, fraction)
    except Exception:
        pass


def bounded_answer(start, report, seconds=90, call_after=None, call_later=None):
    """Answer the user exactly once, even if the work never comes back.

    start(done) runs on a worker thread and calls done(message) when it has
    finished.  If nothing comes back within `seconds`, the user is told it is
    taking too long instead, because a Windows speech call on a machine with no
    audio device can block for minutes while the window says "please wait".

    call_after and call_later exist so this can be tested without a window;
    they default to calling straight through.
    """
    import threading

    state = {"answered": False, "finished": False}
    call_after = call_after or (lambda function, *args: function(*args))
    call_later = call_later or (lambda _ms, function, *args: function(*args))

    def answer(message):
        if state["answered"]:
            return
        state["answered"] = True
        report(message)

    def done(message):
        state["finished"] = True
        call_after(answer, message)

    def too_long():
        if state["finished"]:
            return
        answer("Still writing after %d seconds, so the audio file may not have been "
               "written. This machine may have no audio device; the Word file itself "
               "is fine." % seconds)

    threading.Thread(target=start, args=(done,), daemon=True).start()
    call_later(seconds * 1000, too_long)
