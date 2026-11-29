import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
_env = os.path.join(BASE_DIR, ".env")
if not os.path.exists(_env) and os.path.exists(_env + ".example"):
    import shutil
    shutil.copy(_env + ".example", _env)
load_dotenv(_env)


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-key")

    INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
    SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(INSTANCE_DIR, "studio.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(BASE_DIR, "backend", "uploads")
    GENERATED_FOLDER = os.path.join(BASE_DIR, "backend", "generated")
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB

    OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434")
    OLLAMA_TEXT_MODEL = os.getenv("OLLAMA_TEXT_MODEL", "deepseek-r1:1.5b")
    OLLAMA_VISION_MODEL = os.getenv("OLLAMA_VISION_MODEL", "llava")
    SD_MODEL_ID = os.getenv("SD_MODEL_ID", "stabilityai/sd-turbo")
    WHISPER_MODEL = os.getenv("WHISPER_MODEL", "base")

    ALLOWED_IMAGE_EXT = {"png", "jpg", "jpeg", "webp", "bmp"}
    ALLOWED_AUDIO_EXT = {"wav", "mp3", "m4a", "ogg", "flac", "webm"}
