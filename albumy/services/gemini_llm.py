import os, json, re
from dotenv import load_dotenv
load_dotenv()

from google import genai
from google.genai import types

_GEMINI_CLIENT = None

def get_gemini_client():
    """Return a cached google.genai Client."""
    global _GEMINI_CLIENT
    if _GEMINI_CLIENT is None:
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not set (.env)")
        _GEMINI_CLIENT = genai.Client(api_key=key)
    return _GEMINI_CLIENT

def _img_part(path: str):
    mime = "image/jpeg"
    ext = os.path.splitext(path)[1].lower()
    if ext in {".png"}: mime = "image/png"
    elif ext in {".webp"}: mime = "image/webp"
    with open(path, "rb") as f:
        data = f.read()
    return types.Part.from_bytes(data=data, mime_type=mime)

def generate_alt_text(image_path: str, model: str = "gemini-2.5-flash") -> str:
    """Return one concise alt-text sentence for the given image."""
    prompt = (
        "Write ONE concise alt-text sentence (8–25 words), objective and specific. "
        "Do not start with 'image of' or 'photo of'."
    )
    resp = get_gemini_client().models.generate_content(
        model=model,
        contents=[_img_part(image_path), prompt]
    )
    text = (resp.text or "").strip()
    return " ".join(text.split())

def generate_caption_and_hashtags(image_path: str, model: str = "gemini-2.5-flash"):
    """Return dict: {'caption': str, 'hashtags': ['#tag', ...]} for the given image."""
    prompt = (
        'Return STRICT JSON: {"caption": str, "hashtags": [str,...]} (no extra text). '
        "Caption 15–25 words; 5–10 short hashtags."
    )
    resp = get_gemini_client().models.generate_content(
        model=model,
        contents=[_img_part(image_path), prompt]
    )
    raw = (resp.text or "").strip()
    try:
        data = json.loads(raw)
    except Exception:
        m = re.search(r"\{.*\}", raw, re.S)
        data = json.loads(m.group(0)) if m else {"caption": raw, "hashtags": []}
    tags = ["#" + str(t).strip().lstrip("#").replace(" ", "") for t in data.get("hashtags", [])][:10]
    return {"caption": str(data.get("caption", "")).strip(), "hashtags": tags}
