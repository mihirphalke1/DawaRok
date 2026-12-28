# Dawa Rok: how to run it
Aakanksha Singh and Mihir Phalke

Live demo: <https://dawa-rok.onrender.com>. It runs on a free server. If nobody has used it for a while, the first page takes about a minute.

Repository: <https://github.com/mihirphalke1/DawaRok>

Results notebook on Kaggle: <https://www.kaggle.com/code/mihirphalke/dawa-rok-patram-evaluation>

There are three things to run: the demo, the results, and the app with your own Patram. The first two need no GPU and no key.

## 1. The demo, about two minutes
The quickest way is the live demo at <https://dawa-rok.onrender.com>. To run the same thing on your own computer, you need [Docker](https://docs.docker.com/get-docker/).
```bash
git clone https://github.com/mihirphalke1/DawaRok.git
cd DawaRok
docker build -t dawa-rok .
docker run -p 7860:7860 dawa-rok
```
Open http://localhost:7860.

**Without Docker**, with Python 3.12 and Node 22:
```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
(cd web && npm install && npm run build)
DAWAROK_DEMO=1 DAWAROK_DATA=storage/public \
  .venv/bin/python -m uvicorn app.main:app --port 7860
```
On Windows, use Docker.

The bills are synthetic. Patram 1.5 really read them, and its saved replies are used as they came, mistakes included. A new photo needs Patram connected, as in part 3.

**What to try**

1. Open **Bills** and choose **Sample 4**, a poor photo. Patram made four mistakes on it. Answer each question from the strip of paper, then save the bill to stock.
2. Open **Recall** and press **Load the newest CDSCO list**. The practice store was last checked in August 2026. Four batches it bought in good faith have since failed.
3. Open batch **NON09** to see which wards have it, and press **Send a hold notice**. WhatsApp opens with the text. The app sends nothing.
4. Open **Expiry** and make a return note for a distributor.
5. On a phone, or in a narrow window, open **Bills** to see the camera button.

**Start again** at the bottom left gives you a fresh copy of the store.

## 2. The results, a few seconds
After the "Without Docker" install above (Node is not needed for this):
```bash
.venv/bin/python eval/run.py
```
This one script scores every reply Patram gave on both test sets and on the public benchmark, prints the tables, and says whether they match the saved ones. `RESULTS.md` and `RESULTS_2.md` also list every value Patram got wrong.

The app's own tests: `.venv/bin/python -m pytest tests`

## 3. Your own bills, with your own Patram
You need a machine with a 16 GB NVIDIA GPU, and a Hugging Face account that has accepted the terms on the [Patram 1.5 page](https://huggingface.co/bharatgenai/Patram1.5-7B). In the repository folder on that machine:
```bash
pip install -r serve/requirements.txt
hf auth login
python serve/patram_server.py --port 8100
```
Wait for "Patram is ready". Then, on the same machine and after the "Without Docker" install above, start an empty store of your own:
```bash
cp .env.example .env
.venv/bin/python -m uvicorn app.main:app --port 8000
```
Open http://localhost:8000, choose **Bills**, and add a photo. Both looks at a page take about 60 to 80 seconds on a T4.

- **Patram on another machine:** set the same `PATRAM_API_KEY` for the server and in `.env`, and put that machine's address in `PATRAM_API_URL`. Without a key the server listens only on its own machine.
- **Full weights:** add `--full`. This needs 24 GB, or two 16 GB GPUs.
- **No GPU of your own:** `eval/kaggle_live.py` runs the server and the app together on Kaggle's free T4 GPUs.
- Use only synthetic bills, or real ones with written permission and names covered.

## If something goes wrong
| What you see | What to do |
|---|---|
| Port 7860 is in use | `docker run -p 7870:7860 dawa-rok`, then open http://localhost:7870 |
| "Patram is not connected" | Expected in the demo. The sample bills still work. For new photos, do part 3 |
| "Patram did not answer" | Check that the server is still running, then try again. The photo itself is fine |
| The page is blank without Docker | Run the `npm run build` line again, then restart the app |
| No camera button | Browsers allow the camera only on `https` or `localhost`. Choose a photo instead |
