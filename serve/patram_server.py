"""Run Patram 1.5 on your own GPU, at an address the app can use.
  pip install -r serve/requirements.txt
  hf auth login                                           after accepting the terms on the bharatgenai/Patram1.5-7B page
  python serve/patram_server.py --port 8100               4-bit, one 16 GB GPU
  python serve/patram_server.py --port 8100 --full        full weights, 24 GB or two 16 GB GPUs
Then start the app with PATRAM_API_URL=http://<this machine>:8100/v1
It answers the part of the OpenAI chat format that the app uses: one picture and one question. It reads one picture at a time.
Set PATRAM_API_KEY on both sides to turn away anyone without the key. Without a key it only listens on this machine."""
import argparse, base64, io, os, pathlib, threading, time, uuid
import torch, transformers, uvicorn
from fastapi import FastAPI, Header, HTTPException
from PIL import Image
from pydantic import BaseModel

MODEL, REVISION = "bharatgenai/Patram1.5-7B", "02bef1fe7f87ee19288aacca852a7314567e3d96"
KEEP_16BIT = ["vision_tower", "vision", "visual", "image", "pool", "projector", "lm_head"]                 # Patram's own code cannot run its picture part in 4-bit


class Ask(BaseModel): messages: list[dict]; model: str = "patram"; max_tokens: int = 3000; temperature: float = 0


def load(where, full=False):
    q = None if full else transformers.BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16, llm_int8_skip_modules=KEEP_16BIT)
    k = dict(device_map="auto") if full else dict(quantization_config=q, device_map={"": 0}); r = {} if pathlib.Path(where).exists() else {"revision": REVISION}
    return transformers.AutoModelForImageTextToText.from_pretrained(where, trust_remote_code=True, torch_dtype=torch.float16, **k, **r).eval(), transformers.AutoProcessor.from_pretrained(where, trust_remote_code=True, **r)


def answer(model, processor, picture, question, most):
    x = processor.apply_chat_template([{"role": "user", "content": [{"type": "image", "image": picture}, {"type": "text", "text": question}]}], tokenize=True, add_generation_prompt=True, return_tensors="pt", return_dict=True)
    x = {k: (v.to(model.device, dtype=model.dtype) if v.is_floating_point() else v.to(model.device)) if hasattr(v, "to") else v for k, v in x.items()}
    with torch.inference_mode(): y = model.generate(**x, max_new_tokens=most, do_sample=False, max_time=280)
    n = x["input_ids"].shape[1]; return processor.tokenizer.decode(y[0][n:], skip_special_tokens=True), int(n), len(y[0]) - n


def build(model, processor, key=None):
    app, one = FastAPI(title="Patram 1.5"), threading.Lock()

    @app.get("/v1/models")
    def models(): return {"object": "list", "data": [{"id": "patram", "object": "model", "owned_by": "bharatgenai"}]}

    @app.post("/v1/chat/completions")
    def chat(a: Ask, authorization: str = Header("")):
        if key and authorization != f"Bearer {key}": raise HTTPException(401, "Wrong or missing key")
        parts = a.messages[-1].get("content") if a.messages else None; parts = parts if isinstance(parts, list) else []
        urls = [p["image_url"]["url"] for p in parts if p.get("type") == "image_url"]; text = " ".join(p["text"] for p in parts if p.get("type") == "text")
        if len(urls) != 1 or not urls[0].startswith("data:image/") or not text: raise HTTPException(422, "Send one picture as a data address, and one question")
        try: im = Image.open(io.BytesIO(base64.b64decode(urls[0].split(",", 1)[1]))).convert("RGB")
        except Exception: raise HTTPException(422, "The picture could not be opened")
        with one: said, n_in, n_out = answer(model, processor, im, text, min(a.max_tokens, 3000))
        return {"id": f"chatcmpl-{uuid.uuid4().hex[:12]}", "object": "chat.completion", "created": int(time.time()), "model": "patram", "choices": [{"index": 0, "finish_reason": "stop", "message": {"role": "assistant", "content": said}}],
                "usage": {"prompt_tokens": n_in, "completion_tokens": n_out, "total_tokens": n_in + n_out}}
    return app


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--port", type=int, default=8100); ap.add_argument("--full", action="store_true"); ap.add_argument("--model", default=MODEL, help="a Hugging Face name or a folder"); a = ap.parse_args()
    key = os.environ.get("PATRAM_API_KEY"); t = time.time(); m, p = load(a.model, a.full); print(f"Patram is ready after {time.time() - t:.0f} s")
    uvicorn.run(build(m, p, key), host="0.0.0.0" if key else "127.0.0.1", port=a.port)
