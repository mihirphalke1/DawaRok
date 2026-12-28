"""The second test, run inside the Kaggle notebook after kaggle_go.py. The 4-bit version reads each new page once, and its enlarged rows once."""


def go_second():
    import hashlib
    frozen = json.load(open(D + "/FROZEN_2.json")); new = K.pages(D + "/test2")
    assert {f"bills/eval_test2/{n}": hashlib.sha256(b).hexdigest() for n, b in new} == {k: v for k, v in frozen["pages"].items() if k.endswith(".jpg")}, "These are not the frozen pages"
    print("frozen at", frozen["frozen_at"], len(new), "pages")
    F = load("4bit"); K.run(model, processor, new, "first", APP, OUT + "/eval_test2_4bit", F); K.run(model, processor, new, "zoom", CLOSER, OUT + "/eval_test2_4bit", F)
