"""helpers.py — the brain (text) + vision. PROVIDED: call make_brain / look_at_image."""
from dotenv import load_dotenv
import os, base64, json, requests
from langchain_openai import ChatOpenAI
load_dotenv()
BASE = os.environ.get("OPENAI_BASE", "https://api.openai.com")
TOKEN = os.environ["OPENAI_TOKEN"]
MODEL = "gpt-4o-mini"

def make_brain(temperature=0.7, max_tokens=2048):
    return ChatOpenAI(model=MODEL, openai_api_key=TOKEN,
        temperature=temperature, max_tokens=max_tokens,
        
        )

def _img_block(path):
    ext = os.path.splitext(path)[1].lower().lstrip(".") or "png"
    media = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    with open(path, "rb") as f:
        return {"type": "image", "source": {"type": "base64", "media_type": media,
                                            "data": base64.b64encode(f.read()).decode()}}

def _vision(content, max_tokens=1500, temperature=0):
    r = requests.post(f"{BASE}/v1/messages",
        headers={"Authorization": f"Bearer {TOKEN}", "anthropic-version": "2023-06-01",
                 "content-type": "application/json"},
        json={"model": MODEL, "max_tokens": max_tokens, "temperature": temperature,
              "chat_template_kwargs": {"enable_thinking": False},
              "messages": [{"role": "user", "content": content}]}, timeout=180)
    r.raise_for_status()
    blocks = r.json()["content"]
    return "".join(b["text"] for b in blocks if b.get("type") == "text").strip()

def look_at_image(image_path, question, max_tokens=1500):
    return _vision([{"type": "text", "text": question}, _img_block(image_path)], max_tokens)

def look_at_images(image_paths, question, max_tokens=2000):
    """Ask about SEVERAL images at once (useful for identity: original vs edited)."""
    return _vision([{"type": "text", "text": question}] + [_img_block(p) for p in image_paths], max_tokens)


import re

def extract_json(text):
    text = text.strip()
    candidates = [i for i in (text.find("{"), text.find("[")) if i != -1]
    if not candidates:
        raise ValueError(f"No JSON found in model reply: {text[:200]!r}")

    start = min(candidates)
    open_ch = text[start]
    close_ch = "}" if open_ch == "{" else "]"
    end = text.rfind(close_ch)
    if end == -1:
        raise ValueError(f"JSON looks truncated (no closing '{close_ch}') in: {text[:200]!r}")

    snippet = text[start:end + 1]
    snippet = re.sub(r'\bTrue\b', 'true', snippet)
    snippet = re.sub(r'\bFalse\b', 'false', snippet)
    snippet = re.sub(r'\bNone\b', 'null', snippet)

    return json.loads(snippet)