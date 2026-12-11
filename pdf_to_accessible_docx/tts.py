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
import tempfile
import threading
from pathlib import Path

from .util import short_error


NO_HINDI_VOICE_TEXT = (
    "Windows has no Hindi voice installed, so this would read Hindi text in an "
    "English voice, which is worse than silence. To add one: Settings, Time and "
    "language, Language and region, Add a language, Hindi, then install its "
    "speech pack. Or press Phonon model folder and point the app at a Phonon "
    "Hindi model you already have (its weights are CC BY-NC 4.0).\n"
    "\u0935\u093f\u0902\u0921\u094b\u091c\u093c \u092e\u0947\u0902 "
    "\u0939\u093f\u0928\u094d\u0926\u0940 \u0915\u0940 "
    "\u0906\u0935\u093e\u091c\u093c \u0907\u0902\u0938\u094d\u091f\u0949\u0932 "
    "\u0928\u0939\u0940\u0902 \u0939\u0948\u0964 \u091c\u094b\u0921\u093c\u0928\u0947 "
    "\u0915\u0947 \u0932\u093f\u090f: Settings, Time and language, "
    "Language and region, Add a language, \u0939\u093f\u0928\u094d\u0926\u0940 "
    "\u091c\u094b\u0921\u093c\u0947\u0902\u0964 \u092f\u093e Phonon model "
    "folder \u0926\u092c\u093e\u0915\u0930 \u0905\u092a\u0928\u093e Phonon "
    "\u0939\u093f\u0928\u094d\u0926\u0940 \u092e\u0949\u0921\u0932 "
    "\u0926\u093f\u0916\u093e\u090f\u0902\u0964"
)


# SAPI's "audio device not found".  A blind user was read the raw tuple instead.
SPEECH_NO_AUDIO = 0x8004503A


def speech_error(exc):
    """A sentence for a speech failure, never a COM tuple."""
    code = exc[0] if isinstance(exc, tuple) and exc else getattr(exc, "hresult", None)
    if isinstance(code, int) and (code & 0xFFFFFFFF) == SPEECH_NO_AUDIO:
        return ("Windows speech has no audio device to write to. Plug in headphones "
                "or a speaker, or make one the default playback device, then try "
                "again. The Word file itself is fine.")
    return ("Windows speech could not write the file. %s Check that the folder can "
            "be written to and that an audio device is available, then try again."
            % short_error(exc))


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

    def close(self) -> None:
        """Release anything the engine keeps open.  Safe to call twice."""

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

    # -- voice matching is by language, never by name: Windows 11 offers the
    #    Hindi voice as "Microsoft Swara", but a user may install any voice.
    HINDI_LCID = 0x0439

    @staticmethod
    def _lcid(attribute):
        try:
            return int(str(attribute), 16) & 0xFFFF
        except Exception:
            return None

    def voice_details(self):
        details = []
        try:
            for voice in self._voice.GetVoices():
                try:
                    language = voice.GetAttribute("Language")
                except Exception:
                    language = ""
                details.append({"name": voice.GetDescription(),
                                "language": language,
                                "lcid": self._lcid(language)})
        except Exception:
            pass
        return details

    def hindi_voice_name(self):
        for detail in self.voice_details():
            if detail["lcid"] == self.HINDI_LCID:
                return detail["name"]
        return None

    def select_hindi_voice(self):
        """Switch to the Hindi voice if Windows has one; return its name."""
        try:
            for voice in self._voice.GetVoices():
                if self._lcid(voice.GetAttribute("Language")) == self.HINDI_LCID:
                    self._voice.Voice = voice
                    return voice.GetDescription()
        except Exception:
            return None
        return None

    def speak(self, text: str) -> None:
        # 1 = SVSFlagsAsync: return at once, the engine speaks in the background.
        self._voice.Speak(text, 1)

    def stop(self) -> None:
        # 3 = SVSFlagsAsync | SVSFPurgeBeforeSpeak
        self._voice.Speak("", 3)

    def save_wav(self, text: str, path) -> None:
        """Write the text to a WAV file.

        This runs on a worker thread, and a COM object belongs to the thread
        that made it: the voice created on the window thread cannot be used
        here, and SAPI would fail with "CoInitialize has not been called" and
        leave no file at all.  So the thread makes its own objects and releases
        COM when it is done.
        """
        import comtypes
        import comtypes.client

        comtypes.CoInitialize()
        try:
            voice = comtypes.client.CreateObject("SAPI.SpVoice")
            stream = comtypes.client.CreateObject("SAPI.SpFileStream")
            # 3 = SSFMCreateForWrite.  Do not pass a format: an explicit None or
            # False here is rejected with a COM error, the stream uses its default.
            stream.Open(str(path), 3)
            previous = voice.AudioOutputStream
            try:
                voice.AudioOutputStream = stream
                voice.Speak(text, 0)  # synchronous
            finally:
                voice.AudioOutputStream = previous
                stream.Close()
        finally:
            comtypes.CoUninitialize()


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
        # One folder for this speaker, not one per spoken paragraph: a book read
        # aloud used to leave a temp folder behind for every sentence.
        self._workdir = None

    @property
    def available(self):
        return True

    def speak(self, text: str) -> None:
        if self._workdir is None:
            self._workdir = Path(tempfile.mkdtemp(prefix="pdf2aw-speech-"))
        path = self._workdir / "say.wav"
        self._tts.save(str(path), text)
        self._play(path)

    def close(self) -> None:
        import shutil

        if self._workdir is not None:
            shutil.rmtree(self._workdir, ignore_errors=True)
            self._workdir = None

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


def hindi_voice_name():
    """The installed Hindi voice, if any, whatever it is called."""
    for speaker in available_speakers():
        if isinstance(speaker, SapiSpeaker):
            return speaker.hindi_voice_name()
    return None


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
