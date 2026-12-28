"""Runs on Kaggle, next to the pages. Reads each page once per pass and saves every reply at once, so a stopped run carries on where it was.
Passes: first  = the app's prompt on the photo
        second = the same prompt on the same photo, slightly smaller and shifted
        zoom   = the table rows found by the first read, straightened and enlarged, up to 6 at a time under the column headings.
                 It is told nothing about what the first read said. If the rows cannot be found, there is no second look
        receipt = the public benchmark (CORD v2), its own prompt"""
import hashlib, io, json, pathlib, re, time


def small(im):
    im = im.copy(); im.thumbnail((1800, 1800)); return im                 # same limit as the app


def pictures(im, pas, raw=None, first=None):
    from PIL import Image
    if pas == "second":
        w, h = im.size; c = Image.new("RGB", (w, h), im.getpixel((2, 2))); s = im.resize((round(w * .93), round(h * .93)), Image.LANCZOS); c.paste(s, (round(w * .045), round(h * .02))); return [small(c)]
    if pas == "zoom":
        from lines import row_outlines, strips                            # app/lines.py, the same file the app uses
        nums = [int(x) for x in re.findall(r'"sr"\s*:\s*"?(\d{1,3})', first or "")]; found = row_outlines(io.BytesIO(raw), max(nums)) if nums else {}
        return strips(im, found) if found else []
    return [small(im)]


def ask(model, processor, im, prompt, most):
    import torch
    x = processor.apply_chat_template([{"role": "user", "content": [{"type": "image", "image": im}, {"type": "text", "text": prompt}]}], tokenize=True, add_generation_prompt=True, return_tensors="pt", return_dict=True)
    x = {k: (v.to(model.device, dtype=model.dtype) if v.is_floating_point() else v.to(model.device)) if hasattr(v, "to") else v for k, v in x.items()}
    with torch.inference_mode(): y = model.generate(**x, max_new_tokens=most, do_sample=False, max_time=900)
    n = x["input_ids"].shape[1]; return processor.tokenizer.decode(y[0][n:], skip_special_tokens=True), int(n), len(y[0]) - n


def run(model, processor, jobs, pas, prompt, out, facts, most=3000):
    """jobs: [(name, image bytes)]. Writes out/<pass>/<name>.json."""
    from PIL import Image, ImageOps
    out = pathlib.Path(out) / pas; out.mkdir(parents=True, exist_ok=True); done = 0
    for name, raw in jobs:
        f = out / f"{pathlib.Path(name).stem}.json"
        if f.exists(): print("already read", pas, name); continue
        im = ImageOps.exif_transpose(Image.open(io.BytesIO(raw))).convert("RGB"); parts = []; one = out.parent / "first" / f.name
        before = json.loads(one.read_text(encoding="utf-8"))["parts"][0]["raw"] if pas == "zoom" and one.exists() else None; t = time.time()
        for p in pictures(im, pas, raw, before): s = time.time(); text, n_in, n_out = ask(model, processor, p, prompt, most); parts.append({"raw": text, "seconds": round(time.time() - s, 2), "tokens_in": n_in, "tokens_out": n_out, "size": p.size})
        d = {"page": name, "sha": hashlib.sha256(raw).hexdigest(), "prompt": hashlib.sha256(prompt.encode()).hexdigest()[:16], "pass": pas, "seconds": round(time.time() - t, 2), "parts": parts, **facts}
        tmp = f.with_suffix(".part"); tmp.write_text(json.dumps(d, indent=1, ensure_ascii=False), encoding="utf-8"); tmp.rename(f); done += 1
        print(f"{pas} {name}: {d['seconds']}s, {[(p['tokens_in'], p['tokens_out']) for p in parts]}", flush=True)
    print("DONE", pas, done, "read now,", len(jobs), "asked for", flush=True)


def pages(folder): return [(p.name, p.read_bytes()) for p in sorted(pathlib.Path(folder).glob("*.jpg"))]


def receipts(split, count):
    """CORD v2 (CC BY 4.0), by NAVER CLOVA, at a fixed revision. The first `count` pictures of a split, in file order."""
    import glob, pyarrow.parquet as pq
    from huggingface_hub import snapshot_download
    d = snapshot_download("naver-clova-ix/cord-v2", repo_type="dataset", revision="7f0115a4b758a71d6473b8d085751692da2fef98", allow_patterns=[f"data/{split}-*"], local_dir="/tmp/cord")
    t = pq.read_table(sorted(glob.glob(f"{d}/data/{split}-*"))[0]).slice(0, count).to_pylist()
    return [(f"cord_{split}_{i:03d}.jpg", r["image"]["bytes"]) for i, r in enumerate(t)], {f"cord_{split}_{i:03d}.jpg": json.loads(r["ground_truth"])["gt_parse"] for i, r in enumerate(t)}
