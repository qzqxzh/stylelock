"""helpers.py — the brain (text) + vision, all on OpenAI. PROVIDED: call make_brain / look_at_image."""
from dotenv import load_dotenv
import os, base64, json, re
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

load_dotenv()
TOKEN = os.environ["OPENAI_TOKEN"]   # your OpenAI API key in .env
MODEL = os.environ.get("BRAIN_MODEL", "gpt-4o-mini")    # text-only chains
# vision needs real spatial reasoning (judging rooms against floor plans);
# gpt-4o-mini scores everything ~the same, gpt-4.1 discriminates reliably
VISION_MODEL = os.environ.get("VISION_MODEL", "gpt-4.1")


def make_brain(temperature=0.7, max_tokens=2048):
    return ChatOpenAI(
        model=MODEL,
        api_key=TOKEN,
        temperature=temperature,
        max_tokens=max_tokens,
    )


def _img_block(path):
    """Build an OpenAI-style image block (base64 data URL)."""
    ext = os.path.splitext(path)[1].lower().lstrip(".") or "png"
    media = "image/jpeg" if ext in ("jpg", "jpeg") else f"image/{ext}"
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    return {
        "type": "image_url",
        "image_url": {"url": f"data:{media};base64,{b64}"},
    }


def _vision(content, max_tokens=1500, temperature=0):
    brain = ChatOpenAI(
        model=VISION_MODEL,
        api_key=TOKEN,
        temperature=temperature,
        max_tokens=max_tokens,
    )
    reply = brain.invoke([HumanMessage(content=content)])
    return reply.content.strip()


def look_at_image(image_path, question, max_tokens=1500, temperature=0):
    return _vision([{"type": "text", "text": question}, _img_block(image_path)], max_tokens, temperature)


def look_at_images(image_paths, question, max_tokens=2000, temperature=0):
    """Ask about SEVERAL images at once (useful for identity: original vs edited)."""
    return _vision([{"type": "text", "text": question}] + [_img_block(p) for p in image_paths], max_tokens, temperature)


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
    snippet = re.sub(r',\s*([}\]])', r'\1', snippet)   # models love trailing commas

    return json.loads(snippet)
