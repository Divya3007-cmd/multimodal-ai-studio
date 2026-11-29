"""Text-to-Text (deepseek-r1:1.5b) and Image-to-Text (llava) via the local Ollama server."""
import base64
import re
import requests
from flask import current_app
from . import ServiceError


def _chat(model, messages, timeout=300):
    url = current_app.config["OLLAMA_URL"].rstrip("/") + "/api/chat"
    try:
        r = requests.post(url, json={"model": model, "messages": messages, "stream": False}, timeout=timeout)
    except requests.exceptions.ConnectionError:
        raise ServiceError("Cannot reach Ollama. Install Ollama and make sure it is running (ollama serve).")
    except requests.exceptions.Timeout:
        raise ServiceError("Ollama took too long to respond. Try a shorter prompt.")
    if r.status_code == 404:
        raise ServiceError(f"Ollama model '{model}' not found. Run: ollama pull {model}")
    if not r.ok:
        raise ServiceError(f"Ollama error {r.status_code}: {r.text[:200]}")
    return r.json().get("message", {}).get("content", "").strip()


def generate_text(prompt):
    model = current_app.config["OLLAMA_TEXT_MODEL"]
    reply = _chat(model, [
        {"role": "system", "content": "You are a helpful assistant. Answer in English unless the user clearly asks for another language. Be clear and concise."},
        {"role": "user", "content": prompt}])
    # deepseek-r1 prints its reasoning inside <think>...</think>; hide it
    reply = re.sub(r"<think>.*?</think>", "", reply, flags=re.S).strip()
    return reply or "(empty response)"


def describe_image(image_path, prompt=None):
    model = current_app.config["OLLAMA_VISION_MODEL"]
    with open(image_path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    question = prompt or "Describe this image in detail."
    return _chat(model, [{"role": "user", "content": question, "images": [b64]}])
