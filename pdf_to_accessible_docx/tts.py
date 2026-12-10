"""Speech for the Listen feature: a small interface, pluggable engines.

Why the default is the Windows speech engine: every Hindi neural voice I could
find either cannot be redistributed (CC BY-NC) or needs a gated download, and
the installer has to stay small and shippable.  Windows already ships a speech
engine; if the Hindi voice is installed it speaks Hindi, and if it is not the
app says so plainly and lists what is installed.  Phonon is offered as an
optional engine the user points at their own model folder.

Every engine here is offline.  Nothing in this module opens a network
connection.
"""

from __future__ import annotations

import os
import sys
import tempfile
import threading
from pathlib import Path


class Speaker:
    """One engine.  speak() must not block the caller for long."""

    name = "none"
    description = "No speech engine"
    licence = ""
    available = False

    def speak(self, text: str) -> None:
        raise NotImplementedError

    def stop(self) -> None:
        pass

    def save_wav(self, text: str, path) -> None:
        raise NotImplementedError

    def voices(self) -> list[str]:
        return []


class NullSpeaker(Speaker):
    name = "none"
    description = "No speech engine on this machine"
    available = False

    def speak(self, text: str) -> None:
        print("[speech] %s" % text)

    def save_wav(self, text: str, path) -> None:
        raise RuntimeError("There is no speech engine to record with.")


class SapiSpeaker(Speaker):
    """The speech engine built into Windows (SAPI5).  Nothing to download."""

    name = "windows"
    description = "Windows speech (built in)"
    licence = "part of Windows"

    def __init__(self):
        if os.name != "nt":
            raise RuntimeError("Windows speech is only available on Windows.")
        import comtypes.client  # noqa: F401  (fails fast if missing)

        self._comtypes = comtypes.client
        self._voice = comtypes.client.CreateObject("SAPI.SpVoice")
        self._lock = threading.Lock()

    @property
    def available(self):
        return True

    def voices(self):
        try:
            return [v.GetDescription() for v in self._voice.GetVoices()]
        except Exception:
            return []

    def speak(self, text: str) -> None:
        # 1 = SVSFlagsAsync: return at once, the engine speaks in the background.
        self._voice.Speak(text, 1)

    def stop(self) -> None:
        # 3 = SVSFlagsAsync | SVSFPurgeBeforeSpeak
        self._voice.Speak("", 3)

    def save_wav(self, text: str, path) -> None:
        stream = self._comtypes.CreateObject("SAPI.SpFileStream")
        # 3 = SSFMCreateForWrite.  Do not pass a format: an explicit None or
        # False here is rejected with a COM error, the stream uses its default.
        stream.Open(str(path), 3)
        previous = self._voice.AudioOutputStream
        try:
            self._voice.AudioOutputStream = stream
            self._voice.Speak(text, 0)  # synchronous
        finally:
            self._voice.AudioOutputStream = previous
            stream.Close()


class PhononSpeaker(Speaker):
    """Phonon (ptts) with a model folder the user provides.

    The Hindi weights are CC BY-NC 4.0 and are gated on Hugging Face, so this
    engine never downloads anything by itself: it uses a local folder.
    """

    name = "phonon"
    description = "Phonon (needs a local model folder)"
    licence = "runtime MIT OR Apache-2.0; Hindi weights CC BY-NC 4.0 (non-commercial)"

    def __init__(self, model_dir: str | None = None, lang: str = "hi", quant: str = "q8"):
        import ptts  # noqa: F401  (raises ImportError when not installed)

        self._ptts = ptts
        self.model_dir = model_dir or os.environ.get("PHONON_MODEL_DIR", "")
        if not self.model_dir or not Path(self.model_dir).exists():
            raise RuntimeError("No Phonon model folder is set.")
        self._tts = ptts.TTS(self.model_dir, lang=lang, quant=quant, device="cpu")
        self._playing = None

    @property
    def available(self):
        return True

    def speak(self, text: str) -> None:
        path = Path(tempfile.mkdtemp()) / "say.wav"
        self._tts.save(str(path), text)
        self._play(path)

    def _play(self, path: Path) -> None:
        if os.name == "nt":
            import winsound

            winsound.PlaySound(str(path), winsound.SND_FILENAME | winsound.SND_ASYNC)
        else:
            self._playing = path

    def stop(self) -> None:
        if os.name == "nt":
            import winsound

            winsound.PlaySound(None, winsound.SND_PURGE)

    def save_wav(self, text: str, path) -> None:
        self._tts.save(str(path), text)


def available_speakers() -> list[Speaker]:
    found = []
    if os.name == "nt":
        try:
            found.append(SapiSpeaker())
        except Exception:
            pass
    model_dir = os.environ.get("PHONON_MODEL_DIR")
    if model_dir:
        try:
            found.append(PhononSpeaker(model_dir))
        except Exception:
            pass
    return found


def default_speaker() -> Speaker:
    for speaker in available_speakers():
        return speaker
    return NullSpeaker()


def describe() -> str:
    """What the app says in its About / speech settings."""
    parts = []
    for speaker in available_speakers():
        voices = speaker.voices()
        parts.append("%s (%s)%s" % (
            speaker.description, speaker.licence,
            ": " + ", ".join(voices) if voices else ""))
    return "\n".join(parts) or "No speech engine found."
