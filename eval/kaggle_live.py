"""Run inside the Kaggle notebook, after the first cell of kaggle/eval_pages.ipynb has fetched the weights. D is the folder of a private dataset with
  live/      app/, serve/, data/, common.py, 1_get_list.py, 3_read_bills.py and requirements.txt from this repository
  practice/  the pages in bills/eval_practice
Starts serve/patram_server.py on the second GPU, points the real app at it, and adds a photo the app has no reply for.
This checks the whole product on self-hosted Patram: photo in, first read, enlarged second look, questions, all through the app's own web address."""
import os, pathlib, shutil, subprocess, sys, time, urllib.request
LIVE = "/tmp/live"; shutil.rmtree(LIVE, ignore_errors=True); shutil.copytree(D + "/live", LIVE)
print(subprocess.run([sys.executable, "-m", "pip", "install", "-q", "-r", LIVE + "/requirements.txt"], capture_output=True, text=True).stderr[-600:])
env = {**os.environ, "PATRAM_API_KEY": "only-for-this-test"}; log = open("/tmp/server.log", "w")
server = subprocess.Popen([sys.executable, LIVE + "/serve/patram_server.py", "--port", "8100", "--model", "/tmp/patram15"], env={**env, "CUDA_VISIBLE_DEVICES": "1"}, stdout=log, stderr=log)
try:
    for i in range(100):
        time.sleep(3)
        if server.poll() is not None: break
        try: print(urllib.request.urlopen("http://127.0.0.1:8100/v1/models", timeout=2).read()[:120], "after", 3 * i, "s"); break
        except Exception: pass
    code = '''
import json, sys, time; sys.path.insert(0, ".")
from fastapi.testclient import TestClient
from app.main import app
c = TestClient(app); print("connected:", c.get("/api/status").json()["patram"])
for f in sys.argv[1:]:
    t = time.time(); r = c.post("/api/bills", files={"photo": open(f, "rb")}); b = r.json(); print(f.split("/")[-1], r.status_code, b.get("message") or (b["source"], b["second"], len(b["rows"]), "rows", round(time.time() - t), "s"), flush=True)
    b = c.post(f"/api/bills/{b['id']}/second").json(); print("second look:", b["second"], round(time.time() - t), "s in all,", len(b["doubts"]), "questions"); print(json.dumps([[x["sr"], x["batch"], x["expiry"], x["qty"], x["list"]["status"]] for x in b["rows"]]))
    for d in b["doubts"]: print("  ", d["sr"], d["grp"], "|", " / ".join(x["text"] for x in d["reasons"])[:170])
'''
    r = subprocess.run([sys.executable, "-c", code, D + "/practice/practice_002.jpg", D + "/practice/practice_005.jpg"], cwd=LIVE, env={**env, "PATRAM_API_URL": "http://127.0.0.1:8100/v1", "DAWAROK_DATA": "/tmp/live_store"}, capture_output=True, text=True); print(r.stdout[-6000:]); print(r.stderr[-1500:])
finally: server.terminate(); print(open("/tmp/server.log").read()[-900:]); print("FINISHED live")
