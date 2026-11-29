import os
import re
import uuid
from flask import Blueprint, request, jsonify, current_app, send_from_directory
from werkzeug.utils import secure_filename

from backend.extensions import db
from backend.models import PromptHistory
from backend.services import ServiceError
from backend.services import ollama_service, speech_service, diffusion_service

ai_bp = Blueprint("ai", __name__)


def _save_upload(field, allowed):
    f = request.files.get(field)
    if not f or not f.filename:
        raise ServiceError(f"Please upload a file ('{field}')")
    ext = f.filename.rsplit(".", 1)[-1].lower() if "." in f.filename else ""
    if ext not in allowed:
        raise ServiceError(f"Unsupported file type .{ext}. Allowed: {', '.join(sorted(allowed))}")
    name = f"{uuid.uuid4().hex}_{secure_filename(f.filename)}"
    path = os.path.join(current_app.config["UPLOAD_FOLDER"], name)
    f.save(path)
    return name, path


def _prompt(required=True):
    text = (request.form.get("prompt") if request.form else None) or \
           ((request.get_json(silent=True) or {}).get("prompt"))
    text = (text or "").strip()
    if required and not text:
        raise ServiceError("Please enter a prompt")
    if len(text) > 4000:
        raise ServiceError("Prompt is too long (max 4000 characters)")
    return text


def _log(op, prompt=None, input_file=None, output_text=None, output_file=None):
    db.session.add(PromptHistory(
        operation=op, prompt=prompt,
        input_file=input_file, output_text=output_text, output_file=output_file))
    db.session.commit()


@ai_bp.errorhandler(ServiceError)
def _service_error(e):
    return jsonify(error=str(e)), 400


@ai_bp.errorhandler(Exception)
def _unexpected(e):
    from werkzeug.exceptions import HTTPException
    if isinstance(e, HTTPException):
        return jsonify(error=e.description), e.code
    current_app.logger.exception("AI route failed")
    return jsonify(error=f"{type(e).__name__}: {e}"), 500


_TR1 = re.compile(r"^\s*translate\s+(?P<text>.+?)\s+(?:in|into|to)\s+(?P<lang>[A-Za-z]+)\s*[.?!]*\s*$", re.I | re.S)
_TR2 = re.compile(r"^\s*translate\s+(?:in|into|to)\s+(?P<lang>[A-Za-z]+)\s*[:\-]\s*(?P<text>.+)$", re.I | re.S)


def _translation_request(prompt):
    """'Translate "Good morning" into Tamil' -> ('Good morning', 'ta'), else None."""
    for rx in (_TR1, _TR2):
        m = rx.match(prompt)
        if m and m.group("lang").lower() in speech_service.LANG_NAMES:
            text = m.group("text").strip().strip("\"'\u2018\u2019\u201c\u201d").strip()
            if text:
                return text, speech_service.LANG_NAMES[m.group("lang").lower()]
    return None


@ai_bp.post("/text-to-text")
def text_to_text():
    prompt = _prompt()
    tr = _translation_request(prompt)
    if tr:   # real translator: the tiny local model is unreliable for Tamil, Hindi, etc.
        result, _engine = speech_service.translate(*tr)
    else:
        result = ollama_service.generate_text(prompt)
    _log("text-to-text", prompt=prompt, output_text=result)
    return jsonify(result=result)


@ai_bp.post("/image-to-text")
def image_to_text():
    name, path = _save_upload("image", current_app.config["ALLOWED_IMAGE_EXT"])
    prompt = _prompt(required=False)
    result = ollama_service.describe_image(path, prompt or None)
    _log("image-to-text", prompt=prompt, input_file=name, output_text=result)
    return jsonify(result=result)


@ai_bp.post("/audio-to-text")
def audio_to_text():
    name, path = _save_upload("audio", current_app.config["ALLOWED_AUDIO_EXT"])
    text, lang = speech_service.transcribe(path)
    _log("audio-to-text", input_file=name, output_text=text)
    return jsonify(result=text, language=lang)


@ai_bp.post("/text-to-audio")
def text_to_audio():
    prompt = _prompt()
    lang = (request.form.get("lang") or "en").strip() or "en"
    spoken, engine = speech_service.translate(prompt, lang)
    out = speech_service.synthesize(spoken, lang)
    _log("text-to-audio", prompt=prompt, output_text=spoken, output_file=out)
    return jsonify(file_url=f"/api/generated/{out}", translated=spoken, engine=engine, lang=lang)


@ai_bp.post("/text-to-image")
def text_to_image():
    prompt = _prompt()
    out = diffusion_service.text_to_image(prompt)
    _log("text-to-image", prompt=prompt, output_file=out)
    return jsonify(file_url=f"/api/generated/{out}")


@ai_bp.post("/image-to-image")
def image_to_image():
    name, path = _save_upload("image", current_app.config["ALLOWED_IMAGE_EXT"])
    prompt = _prompt()
    try:
        strength = min(max(float(request.form.get("strength", 0.7)), 0.2), 0.95)
    except ValueError:
        strength = 0.7
    mode = "edit"  # InstructPix2Pix keeps the photo's subject; turbo text-to-image redraws from scratch
    out = diffusion_service.image_to_image(path, prompt, strength, mode)
    _log("image-to-image", prompt=prompt, input_file=name, output_file=out)
    return jsonify(file_url=f"/api/generated/{out}")


@ai_bp.get("/generated/<path:filename>")
def generated(filename):
    return send_from_directory(current_app.config["GENERATED_FOLDER"], filename)


@ai_bp.get("/status")
def status():
    import importlib.util
    import requests
    cfg = current_app.config
    ollama, models = False, []
    try:
        r = requests.get(cfg["OLLAMA_URL"].rstrip("/") + "/api/tags", timeout=3)
        ollama = r.ok
        models = [m.get("name", "") for m in r.json().get("models", [])] if r.ok else []
    except Exception:
        pass

    def has(mod):
        return importlib.util.find_spec(mod) is not None

    def model_ok(name):
        return any(m == name or m.startswith(name + ":") for m in models)

    services = {
        "Ollama server": ollama,
        f"Text model ({cfg['OLLAMA_TEXT_MODEL']})": model_ok(cfg["OLLAMA_TEXT_MODEL"]),
        f"Vision model ({cfg['OLLAMA_VISION_MODEL']})": model_ok(cfg["OLLAMA_VISION_MODEL"]),
        "faster-whisper (Audio → Text)": has("faster_whisper"),
        "gTTS (Text → Audio)": has("gtts"),
        "torch + diffusers (Image generation)": has("torch") and has("diffusers"),
    }
    import os
    return jsonify(
        build=cfg.get("BUILD"),
        services=services,
        env_file=os.path.exists(os.path.join(current_app.root_path, ".env")),
        deps_ok=has("faster_whisper") and has("gtts") and has("torch") and has("diffusers"),
        all_ok=all(services.values()),
        ollama_ok=ollama,
    )
