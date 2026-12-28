"""The steps of a run, executed inside the Kaggle notebook after the model code is ready. D is the folder these files came from."""
import importlib, json, sys, traceback
sys.path.insert(0, D)
import kaggle_read as K, prompts as P
importlib.reload(K); importlib.reload(P); APP = open(D + "/app_prompt.txt").read(); CLOSER = open(D + "/closer_prompt.txt").read(); OUT = "/kaggle/working/eval"


def load(precision):
    """bf16 and fp16 are the full weights over both GPUs. 4bit is the language model in NF4 on one GPU. Its picture part and last layer stay in 16-bit,
    because Patram's own code cannot run the picture part in 4-bit."""
    global model
    import gc, time, torch, transformers
    model = None; gc.collect(); torch.cuda.empty_cache(); t = time.time()
    if precision == "4bit":
        q = transformers.BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.float16, llm_int8_skip_modules=["vision_tower", "vision", "visual", "image", "pool", "projector", "lm_head"])
        k = dict(quantization_config=q, device_map={"": 0}, torch_dtype=torch.float16)
    else: k = dict(torch_dtype={"bf16": torch.bfloat16, "fp16": torch.float16}[precision], device_map="auto")
    model = transformers.AutoModelForImageTextToText.from_pretrained(FOLDER, trust_remote_code=True, **k).eval()
    used = [round(torch.cuda.memory_allocated(i) / 2**30, 1) for i in range(torch.cuda.device_count())]; small = [n for n, m in model.named_modules() if "4bit" in type(m).__name__.lower()]
    print(f"{precision} loaded in {time.time() - t:.0f}s, GiB per GPU {used}, attention {getattr(model.config, '_attn_implementation', '?')}, {len(small)} layers in 4-bit, first and last: {small[:1]} {small[-1:]}")
    if small: print("top parts:", [n for n, _ in model.named_modules() if 0 < len(n) and n.count(".") < 2])
    return {"model": MODEL_ID, "revision": REV, "precision": precision, "gpu": ", ".join(torch.cuda.get_device_name(i) for i in range(1 if precision == "4bit" else torch.cuda.device_count())), "torch": torch.__version__, "transformers": transformers.__version__}


def go_practice():
    practice = K.pages(D + "/practice")
    F = load("bf16"); K.run(model, processor, [practice[0], practice[4]], "first", APP, OUT + "/practice_bf16", F)
    F = load("fp16"); K.run(model, processor, practice, "first", APP, OUT + "/eval_practice", F)
    K.run(model, processor, practice, "zoom", CLOSER, OUT + "/eval_practice", F); K.run(model, processor, practice, "second", APP, OUT + "/eval_practice", F); go_receipts("validation", 6, "eval_practice", F)
    go_4bit()


def go_zoom():
    """Practice only: try the enlarged re-read again. The earlier try is kept beside it."""
    import pathlib
    old = pathlib.Path(OUT + "/eval_practice/zoom"); tries = len(list(old.parent.glob("zoom_try*"))); old.exists() and old.rename(old.parent / f"zoom_try{tries + 1}")
    F = load("fp16"); K.run(model, processor, K.pages(D + "/practice"), "zoom", CLOSER, OUT + "/eval_practice", F); go_4bit()


def go_4bit():
    F = load("4bit"); practice = K.pages(D + "/practice"); K.run(model, processor, practice, "first", APP, OUT + "/eval_practice_4bit", F); K.run(model, processor, practice, "zoom", CLOSER, OUT + "/eval_practice_4bit", F)


def go_receipts(split, count, folder, F):
    jobs, truth = K.receipts(split, count); K.run(model, processor, jobs, "receipt", P.RECEIPT, f"{OUT}/{folder}", F)
    open(f"{OUT}/{folder}/receipts_truth.json", "w").write(json.dumps(truth, ensure_ascii=False, indent=1))


def go_test(precision, receipts=50):
    """Every page once per pass. The pages must be the frozen ones."""
    import hashlib
    frozen = json.load(open(D + "/FROZEN.json")); test = K.pages(D + "/test")
    assert {f"bills/eval_test/{n}": hashlib.sha256(b).hexdigest() for n, b in test} == {k: v for k, v in frozen["pages"].items() if k.endswith(".jpg")}, "These are not the frozen pages"
    print("frozen at", frozen["frozen_at"], len(test), "pages")
    F = load(precision); K.run(model, processor, test, "first", APP, OUT + "/eval_test", F); K.run(model, processor, test, "zoom", CLOSER, OUT + "/eval_test", F)
    go_receipts("test", receipts, "eval_test", F); K.run(model, processor, test, "second", APP, OUT + "/eval_test", F)
    F = load("4bit"); K.run(model, processor, test, "first", APP, OUT + "/eval_test_4bit", F); K.run(model, processor, test, "zoom", CLOSER, OUT + "/eval_test_4bit", F)


def attempt(f, *a):
    try: f(*a)
    except Exception: traceback.print_exc(file=sys.stdout)
    print("FINISHED", f.__name__, flush=True)
