"""Run inside the Kaggle notebook after kaggle_go.py. The 4-bit version reads the 12 bills of the demo store, so the public demo shows Patram's own replies.
These pages are never scored. eval/save_demo.py puts the replies where the app looks for them."""


def go_demo(F=None):
    import pathlib
    new = [(p.name, p.read_bytes()) for p in sorted(pathlib.Path(D + "/demo").glob("*.png"))]; print(len(new), "demo pages")
    F = F or load("4bit"); K.run(model, processor, new, "first", APP, OUT + "/demo_4bit", F); K.run(model, processor, new, "zoom", CLOSER, OUT + "/demo_4bit", F)
