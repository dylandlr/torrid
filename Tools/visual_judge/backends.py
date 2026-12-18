"""Model backends. Every backend exposes ask(images, prompt, temperature, seed) -> str.

spec strings for the CLI (--model, repeatable; several = ensemble):
  openai:<model>@<base_url>     any OpenAI-compatible server: llama.cpp llama-server, Ollama (/v1), vLLM,
                                LM Studio, Lemonade, Hugging Face router (https://router.huggingface.co/v1)
                                key from $VJ_API_KEY (or $HF_TOKEN for the HF router); free for a local server
  anthropic:<model>             Anthropic Messages API, key $ANTHROPIC_API_KEY. PAID: needs --allow-paid
  hf:<repo_id>                  transformers, in-process, CPU or GPU. Free, slow on CPU
  mock                          deterministic stand-in for tests; never use it for a real verdict
"""
from __future__ import annotations

import base64
import io
import json
import os
import re
import urllib.request

from PIL import Image

# rough USD per call for the paid backends, for the budget guard only (verify against current pricing)
PAID_USD_PER_IMAGE_CALL = {"anthropic": 0.006}


def png_b64(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "PNG")
    return base64.b64encode(buf.getvalue()).decode()


def extract_json(text: str):
    """Pull the last well-formed JSON object out of a model reply (thinking text may precede it)."""
    best = None
    for m in re.finditer(r"\{", text):
        depth = 0
        for j in range(m.start(), len(text)):
            depth += text[j] == "{"
            depth -= text[j] == "}"
            if depth == 0:
                try:
                    best = json.loads(text[m.start():j + 1])
                except Exception:
                    pass
                break
    return best


class Backend:
    paid = False
    name = "base"

    def ask(self, images, prompt, temperature=0.0, seed=0, max_tokens=400) -> str:
        raise NotImplementedError


class OpenAICompat(Backend):
    def __init__(self, model, base_url, key=None):
        self.model, self.base = model, base_url.rstrip("/")
        self.key = key or os.environ.get("VJ_API_KEY") or (os.environ.get("HF_TOKEN") if "huggingface" in base_url else "") or "none"
        self.name = f"openai:{model}"
        self.paid = "huggingface.co" in base_url or "openai.com" in base_url

    def ask(self, images, prompt, temperature=0.0, seed=0, max_tokens=400):
        content = [{"type": "image_url", "image_url": {"url": "data:image/png;base64," + png_b64(i)}} for i in images]
        content.append({"type": "text", "text": prompt})
        body = {"model": self.model, "messages": [{"role": "user", "content": content}],
                "temperature": temperature, "max_tokens": max_tokens, "seed": seed}
        req = urllib.request.Request(self.base + "/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "Authorization": "Bearer " + self.key})
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.load(r)["choices"][0]["message"]["content"]


class AnthropicAPI(Backend):
    paid = True

    def __init__(self, model):
        self.model, self.name = model, f"anthropic:{model}"
        self.key = os.environ.get("ANTHROPIC_API_KEY")
        if not self.key:
            raise RuntimeError("ANTHROPIC_API_KEY not set")

    def ask(self, images, prompt, temperature=0.0, seed=0, max_tokens=400):
        content = [{"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": png_b64(i)}} for i in images]
        content.append({"type": "text", "text": prompt})
        body = {"model": self.model, "max_tokens": max_tokens, "temperature": temperature,
                "messages": [{"role": "user", "content": content}]}
        req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(),
                                     {"Content-Type": "application/json", "x-api-key": self.key, "anthropic-version": "2023-06-01"})
        with urllib.request.urlopen(req, timeout=300) as r:
            return "".join(b.get("text", "") for b in json.load(r)["content"])


class HFLocal(Backend):
    def __init__(self, repo, max_pixels=640 * 28 * 28):
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor
        self.torch = torch
        self.name = f"hf:{repo}"
        self.proc = AutoProcessor.from_pretrained(repo, min_pixels=64 * 28 * 28, max_pixels=max_pixels)
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        self.model = AutoModelForImageTextToText.from_pretrained(
            repo, dtype=torch.bfloat16 if dev == "cuda" else torch.float32).to(dev).eval()
        self.dev = dev

    def ask(self, images, prompt, temperature=0.0, seed=0, max_tokens=120):
        msg = [{"role": "user", "content": [{"type": "image", "image": i} for i in images] + [{"type": "text", "text": prompt}]}]
        inputs = self.proc.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                               return_dict=True, return_tensors="pt").to(self.dev)
        self.torch.manual_seed(seed)
        kw = dict(max_new_tokens=max_tokens)
        kw.update(do_sample=True, temperature=temperature, top_p=0.9) if temperature > 0 else kw.update(do_sample=False)
        with self.torch.no_grad():
            out = self.model.generate(**inputs, **kw)
        return self.proc.batch_decode(out[:, inputs["input_ids"].shape[1]:], skip_special_tokens=True)[0]


class Mock(Backend):
    """Answers from image statistics only. Exists so the pipeline can be tested without a model."""
    name = "mock"

    def ask(self, images, prompt, temperature=0.0, seed=0, max_tokens=400):
        import numpy as np
        a = np.asarray(images[0].convert("L"), dtype=np.float32) / 255.0
        defect = bool(a.std() < 0.05)
        return json.dumps({"defect": defect, "confidence": 0.6, "evidence": "mock: low luma variance" if defect else "mock", "box": None})


def make(spec: str, allow_paid=False) -> Backend:
    kind, _, rest = spec.partition(":")
    if kind == "mock":
        return Mock()
    if kind == "hf":
        return HFLocal(rest)
    if kind == "anthropic":
        if not allow_paid:
            raise SystemExit("anthropic backend is paid; pass --allow-paid after the owner has approved the estimate")
        return AnthropicAPI(rest)
    if kind == "openai":
        model, _, base = rest.partition("@")
        b = OpenAICompat(model, base or "http://localhost:8080/v1")
        if b.paid and not allow_paid:
            raise SystemExit("this endpoint bills per call; pass --allow-paid after the owner has approved the estimate")
        return b
    raise SystemExit(f"unknown backend spec: {spec}")
