"""Audio-to-Text (faster-whisper) and Text-to-Audio (gTTS, offline pyttsx3 fallback)."""
import os
import re
import uuid
from flask import current_app
from . import ServiceError

_whisper = None


def _get_whisper():
    global _whisper
    if _whisper is None:
        try:
            from faster_whisper import WhisperModel
        except ImportError:
            raise ServiceError("faster-whisper is not installed. Run: pip install faster-whisper")
        size = current_app.config["WHISPER_MODEL"]
        try:
            _whisper = WhisperModel(size, device="cpu", compute_type="int8")
        except Exception as e:
            raise ServiceError(
                f"Could not load the Whisper '{size}' model ({type(e).__name__}: {e}). "
                "The first run needs internet to download it (~150 MB). Check your connection "
                "and try again; if it keeps failing, run:  pip install -U huggingface_hub faster-whisper")
    return _whisper


def transcribe(audio_path):
    model = _get_whisper()
    try:
        segments, info = model.transcribe(audio_path, beam_size=5)
        text = " ".join(s.text.strip() for s in segments).strip()
    except Exception as e:
        raise ServiceError(f"Could not transcribe audio: {e}")
    return text or "(no speech detected)", info.language


def _chunks(text, limit=400):
    """Split text into pieces <= limit chars on sentence boundaries."""
    parts, cur = [], ""
    for sent in re.split(r"(?<=[.!?।])\s+|\n+", text.strip()):
        if not sent:
            continue
        if len(cur) + len(sent) + 1 > limit and cur:
            parts.append(cur); cur = sent
        else:
            cur = (cur + " " + sent).strip()
    if cur:
        parts.append(cur)
    return parts or [text]


def _google_gtx(piece, lang):
    import requests
    r = requests.get("https://translate.googleapis.com/translate_a/single",
                     params={"client": "gtx", "sl": "auto", "tl": lang, "dt": "t", "q": piece},
                     headers={"User-Agent": "Mozilla/5.0"}, timeout=15)
    r.raise_for_status()
    return "".join(seg[0] for seg in r.json()[0] if seg and seg[0])


def _deep_translator(piece, lang):
    from deep_translator import GoogleTranslator
    return GoogleTranslator(source="auto", target=lang).translate(piece)


def _mymemory(piece, lang):
    import requests
    r = requests.get("https://api.mymemory.translated.net/get",
                     params={"q": piece, "langpair": f"Autodetect|{lang}"}, timeout=15)
    r.raise_for_status()
    data = r.json()
    out = (data.get("responseData") or {}).get("translatedText")
    if not out or "MYMEMORY WARNING" in out.upper():
        raise RuntimeError(out or "empty response")
    return out


NON_LATIN = {"ta", "hi", "ml", "te", "kn", "bn", "mr", "gu", "pa", "ur", "ru", "ja", "ko", "zh-CN", "ar"}

LANG_NAMES = {
    "english": "en", "tamil": "ta", "hindi": "hi", "malayalam": "ml", "telugu": "te", "kannada": "kn",
    "bengali": "bn", "marathi": "mr", "gujarati": "gu", "punjabi": "pa", "urdu": "ur",
    "french": "fr", "german": "de", "spanish": "es", "italian": "it", "portuguese": "pt",
    "russian": "ru", "japanese": "ja", "korean": "ko", "chinese": "zh-CN", "arabic": "ar",
}


def _script_ok(out, lang):
    """Reject results that are still in English letters for a non-Latin language."""
    if lang not in NON_LATIN:
        return True
    letters = [c for c in out if c.isalpha()]
    if not letters:
        return False
    return sum(1 for c in letters if ord(c) > 127) / len(letters) > 0.6


def translate(text, lang):
    """Translate `text` into `lang` ('ta', 'hi', ...). Returns (translated_text, engine_name)."""
    text = text.strip()
    errors = []
    for name, fn in (("Google", _google_gtx), ("Google (deep-translator)", _deep_translator), ("MyMemory", _mymemory)):
        try:
            out = " ".join(fn(piece, lang) for piece in _chunks(text)).strip()
            if out and _script_ok(out, lang):
                return out, name
            errors.append(f"{name}: bad result '{out[:40]}'")
        except ImportError:
            errors.append(f"{name}: not installed")
        except Exception as e:
            errors.append(f"{name}: {type(e).__name__}: {str(e)[:120]}")
    raise ServiceError("Translation failed - check your internet connection. Details: " + " | ".join(errors))


def synthesize(text, lang="en"):
    out_dir = current_app.config["GENERATED_FOLDER"]
    try:
        from gtts import gTTS
        name = f"tts_{uuid.uuid4().hex}.mp3"
        gTTS(text=text, lang=lang).save(os.path.join(out_dir, name))
        return name
    except Exception as online_err:
        # gTTS needs internet -> fall back to offline pyttsx3
        try:
            import pyttsx3
            name = f"tts_{uuid.uuid4().hex}.wav"
            engine = pyttsx3.init()
            engine.save_to_file(text, os.path.join(out_dir, name))
            engine.runAndWait()
            return name
        except Exception as offline_err:
            raise ServiceError(f"Text-to-speech failed (gTTS: {online_err}; pyttsx3: {offline_err})")
