# AI Studio

Flask web app with 6 local AI features:
Text→Text (Ollama deepseek-r1:1.5b), Image→Text (Ollama llava), Audio→Text (faster-whisper),
Text→Audio (gTTS / pyttsx3), Text→Image and Image→Image (Stable Diffusion via diffusers).
History is saved in `instance/studio.db` (SQLite, created automatically).

## Run (Windows)

1. Install **Python 3.10 or 3.11** (tick "Add to PATH") and **Ollama** (https://ollama.com).
2. Pull the Ollama models (one time):
   ```
   ollama pull deepseek-r1:1.5b
   ollama pull llava
   ```
3. Open a terminal in this folder and run:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   python app.py
   ```
4. Open http://127.0.0.1:5000 and pick a mode (no login needed).

Next time: `venv\Scripts\activate` then `python app.py` (keep Ollama running).

## Notes
- First use of Text→Image / Image→Image downloads the Stable Diffusion model (~2–5 GB) and is slow on CPU.
  Default is `stabilityai/sd-turbo` (fast). Change it in `.env` (auto-created from `.env.example` on first run).
- First Audio→Text use downloads the Whisper `base` model (~150 MB).
- Text→Audio uses gTTS (needs internet) and falls back to offline pyttsx3.
- If `pip install torch` fails, install it from https://pytorch.org first, then re-run step 3.

## Structure
```
app.py                 Flask entry point
config.py              settings (.env overrides)
backend/models/        PromptHistory (SQLite)
backend/routes/        ai.py (+ /api/status), history.py, pages.py
backend/services/      ollama_service, speech_service, diffusion_service
frontend/templates/    base (sidebar), home, feature, status
frontend/static/       css/style.css, js/feature.js
```
