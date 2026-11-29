"""Text-to-Image and Image-to-Image with a local Stable Diffusion (diffusers) pipeline."""
import os
import uuid
import threading
from flask import current_app
from . import ServiceError

_lock = threading.Lock()
_txt2img = None
_img2img = None
_edit = None
EDIT_MODEL_ID = 'timbrooks/instruct-pix2pix'


def _device():
    import torch
    if torch.cuda.is_available():
        return "cuda", torch.float16
    return "cpu", torch.float32


def _load():
    global _txt2img, _img2img
    if _txt2img is not None:
        return
    try:
        from diffusers import AutoPipelineForText2Image, AutoPipelineForImage2Image
    except ImportError:
        raise ServiceError("diffusers/torch are not installed. Run: pip install torch diffusers transformers accelerate")
    model_id = current_app.config["SD_MODEL_ID"]
    device, dtype = _device()
    try:
        _txt2img = AutoPipelineForText2Image.from_pretrained(model_id, torch_dtype=dtype).to(device)
        _img2img = AutoPipelineForImage2Image.from_pipe(_txt2img)
    except Exception as e:
        raise ServiceError(f"Could not load Stable Diffusion model '{model_id}': {e}")


def _is_turbo():
    return "turbo" in current_app.config["SD_MODEL_ID"].lower()


def _save(image):
    name = f"img_{uuid.uuid4().hex}.png"
    image.save(os.path.join(current_app.config["GENERATED_FOLDER"], name))
    return name


def text_to_image(prompt):
    with _lock:
        _load()
        if _is_turbo():
            img = _txt2img(prompt=prompt, num_inference_steps=1, guidance_scale=0.0).images[0]
        else:
            img = _txt2img(prompt=prompt, num_inference_steps=25, guidance_scale=7.5).images[0]
    return _save(img)


def _fit(img, long_side=512):
    """Resize keeping the aspect ratio (no squashing); sides rounded to multiples of 8."""
    from PIL import Image
    w, h = img.size
    scale = long_side / max(w, h)
    nw = max(64, int(round(w * scale / 8)) * 8)
    nh = max(64, int(round(h * scale / 8)) * 8)
    return img.resize((nw, nh), Image.LANCZOS)


def _sharpen(img):
    """Light sharpening + a touch of contrast: SD output at 512px is a little soft."""
    from PIL import ImageFilter, ImageEnhance
    img = img.filter(ImageFilter.UnsharpMask(radius=1.4, percent=70, threshold=2))
    return ImageEnhance.Contrast(img).enhance(1.06)


def _load_edit():
    """InstructPix2Pix: follows commands like 'change the car color to white'."""
    global _edit
    if _edit is not None:
        return
    try:
        from diffusers import StableDiffusionInstructPix2PixPipeline, EulerAncestralDiscreteScheduler
    except ImportError:
        raise ServiceError("diffusers/torch are not installed. Run: pip install torch diffusers transformers accelerate")
    device, dtype = _device()
    try:
        pipe = StableDiffusionInstructPix2PixPipeline.from_pretrained(
            EDIT_MODEL_ID, torch_dtype=dtype, safety_checker=None)
        pipe.scheduler = EulerAncestralDiscreteScheduler.from_config(pipe.scheduler.config)
        _edit = pipe.to(device)
    except Exception as e:
        raise ServiceError(f"Could not load the edit model '{EDIT_MODEL_ID}' (first run downloads ~4 GB): {e}")


_VERBS = ("make", "turn", "change", "add", "remove", "give", "paint", "convert", "replace", "transform",
          "apply", "put", "draw", "render", "set", "let", "swap", "fill", "color", "colour", "darken",
          "lighten", "brighten", "turn", "cartoonize", "stylize", "restyle", "redraw", "show")


def as_instruction(prompt):
    """InstructPix2Pix needs commands. Turn 'a classic oil painting' into 'turn it into a classic oil painting'."""
    p = prompt.strip().rstrip(".")
    if p.lower().split(" ")[0] in _VERBS:
        return p
    return f"turn it into {p}"


def image_to_image(image_path, prompt, strength=0.7, mode="edit"):
    import math
    from PIL import Image, ImageOps
    init = ImageOps.exif_transpose(Image.open(image_path)).convert("RGB")
    init = _fit(init)
    strength = min(max(strength, 0.2), 0.95)

    if mode == "edit":
        # slider -> how strongly to change the picture (lower image_guidance = bigger change)
        image_guidance = round(2.2 - strength, 2)          # 0.7 -> 1.5 (keeps details), 0.9 -> 1.3
        with _lock:
            _load_edit()
            img = _edit(prompt=as_instruction(prompt), image=init, num_inference_steps=25,
                        guidance_scale=8.5, image_guidance_scale=image_guidance,
                        negative_prompt="blurry, low quality, washed out, distorted, deformed").images[0]
        return _save(_sharpen(img))

    # ---- style mode (fast sd-turbo) ----
    full_prompt = f"{prompt}, strongly stylized artwork, {prompt}, highly detailed"
    with _lock:
        _load()
        if _is_turbo():
            steps = max(5, math.ceil(4 / strength))
            img = _img2img(prompt=full_prompt, image=init, num_inference_steps=steps,
                           strength=strength, guidance_scale=0.0).images[0]
        else:
            img = _img2img(prompt=full_prompt, image=init, num_inference_steps=30,
                           strength=strength, guidance_scale=7.5,
                           negative_prompt="photo, photograph, realistic, blurry, low quality").images[0]
    return _save(img)
