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
