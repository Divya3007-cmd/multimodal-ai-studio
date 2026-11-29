from flask import Blueprint, render_template, abort

pages_bp = Blueprint("pages", __name__)

FEATURES = {
    "text-to-text": {
        "title": "Text → Text", "icon": "💬", "subtitle": "",
        "card": "Chat, Q&A, code, translation",
        "input": "text", "output": "text",
        "input_label": "Your prompt", "placeholder": "Ask anything…",
        "examples": [("", "Explain quantum computing", "Explain quantum computing in simple terms"),
                     ("", "Python function", "Write a Python function to check if a number is prime"),
                     ("", "Productivity tips", "Give me 5 productivity tips for students"),
                     ("", "Translate text", "Translate 'Good morning, how are you?' into Tamil")],
        "button": "✨ Generate", "output_label": "Response",
        "copy_label": "📋 Copy", "hint": "",
    },
    "text-to-image": {
        "title": "Text → Image", "icon": "🎨", "subtitle": "Generate high-quality AI images from text prompts",
        "card": "Generate high-quality AI images from text prompts",
        "input": "text", "output": "image",
        "input_label": "Image description", "placeholder": "Describe the image you want…",
        "examples": [("🏔️", "Mountain lake", "A serene mountain lake at golden hour, reflections, ultra realistic, 4K"),
                     ("🌆", "Cyberpunk city", "A neon cyberpunk city street at night, rain, cinematic lighting"),
                     ("☕", "Coffee shop", "A cozy coffee shop interior, warm lights, watercolor style"),
                     ("🦁", "Lion portrait", "A majestic lion portrait, golden mane, studio lighting, highly detailed")],
        "button": "🎨 Generate Image", "output_label": "Generated image",
        "hint": "Requires the image generation dependency. First run downloads the model (~2 GB).",
    },
    "image-to-text": {
        "title": "Image → Text", "icon": "🔍", "subtitle": "Describe, analyze or caption any image",
        "card": "Describe, analyze or caption any image",
        "input": "image", "output": "text",
        "input_label": "Upload image", "placeholder": "Ask something about the image (optional)…",
        "examples": [("📝", "Describe", "Describe this image in detail."),
                     ("🏷️", "Caption", "Write a short one-line caption for this image."),
                     ("🔢", "Count objects", "List and count the objects in this image."),
                     ("🔤", "Read text", "Read any text visible in this image.")],
        "button": "🔍 Analyze Image", "output_label": "Description",
        "copy_label": "📋 Copy", "hint": "Requires the vision model (llava) in Ollama.",
    },
    "audio-to-text": {
        "title": "Audio → Text", "icon": "🎙️", "subtitle": "Convert audio into accurate text transcripts",
        "card": "Convert speech to accurate text",
        "input": "audio", "output": "text",
        "input_label": "Upload audio file", "examples": [],
        "button": "📝 Transcribe", "output_label": "Transcript",
        "copy_label": "📋 Copy transcript",
        "hint": "Requires the speech-to-text dependency. First run may download a model (~150MB).",
    },
    "text-to-audio": {
        "title": "Text → Audio", "icon": "🔊", "subtitle": "Convert text to natural speech",
        "card": "Convert any text to natural speech",
        "input": "text", "output": "audio",
        "input_label": "Text to speak", "placeholder": "Type the text to speak…",
        "examples": [("👋", "Welcome", "Hello! Welcome to AI Studio. Your multimodal AI assistant is ready."),
                     ("🦊", "Pangram", "The quick brown fox jumps over the lazy dog."),
                     ("🤖", "AI quote", "Artificial intelligence is the new electricity.")],
        "button": "🔊 Generate Audio", "output_label": "Generated audio",
        "hint": "Requires the text-to-speech dependency. Your text is translated to the chosen language, then spoken. Needs internet.",
    },
    "image-to-image": {
        "title": "Image → Image", "icon": "🖼️", "subtitle": "Transform images with AI style transfer",
        "card": "Transform images with AI style transfer",
        "input": "image", "output": "image",
        "input_label": "Upload image", "placeholder": "Tell the AI what to do, e.g. turn it into an oil painting / make the car red",
        "examples": [("🎨", "Oil painting", "turn it into a classic oil painting", 0.7, "edit"),
                     ("💧", "Watercolor", "turn it into a soft watercolor painting", 0.7, "edit"),
                     ("🌸", "Anime", "turn it into an anime illustration", 0.7, "edit"),
                     ("✏️", "Pencil sketch", "turn it into a pencil sketch drawing", 0.7, "edit"),
                     ("🌇", "Sunset", "make it look like a sunset", 0.7, "edit"),
                     ("❄️", "Snow", "make it snowing", 0.7, "edit"),
                     ("🎩", "Add hat", "put a small red hat on it", 0.7, "edit"),
                     ("🚗", "Change color", "make the main object white", 0.7, "edit")],
        "button": "🖼️ Transform Image", "output_label": "Transformed image",
        "hint": "Your photo is edited, so the subject stays the same. Use commands like 'turn it into an oil painting' or 'make the car red'. First use downloads ~4 GB; each image takes 3-5 min on CPU.",
    },
}

LANGUAGES = [("en", "🇬🇧 English"), ("ta", "🇮🇳 Tamil"), ("hi", "🇮🇳 Hindi"), ("ml", "🇮🇳 Malayalam"),
             ("te", "🇮🇳 Telugu"), ("kn", "🇮🇳 Kannada"), ("fr", "🇫🇷 French"), ("de", "🇩🇪 German"),
             ("es", "🇪🇸 Spanish"), ("it", "🇮🇹 Italian"), ("pt", "🇵🇹 Portuguese"), ("ru", "🇷🇺 Russian"),
             ("ja", "🇯🇵 Japanese"), ("ko", "🇰🇷 Korean"), ("zh-CN", "🇨🇳 Chinese"), ("ar", "🇸🇦 Arabic")]


@pages_bp.app_context_processor
def inject_nav():
    from flask import current_app
    return {"nav_features": FEATURES, "build": current_app.config.get("BUILD", "?")}


@pages_bp.get("/")
def home():
    return render_template("home.html", features=FEATURES, active="home")


@pages_bp.get("/status")
def status():
    return render_template("status.html", active="status")


@pages_bp.get("/<slug>")
def feature(slug):
    f = FEATURES.get(slug)
    if not f:
        abort(404)
    return render_template("feature.html", slug=slug, f=f, active=slug, languages=LANGUAGES)
