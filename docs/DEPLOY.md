# Dawa Rok: put it online for free
Aakanksha Singh and Mihir Phalke

This puts the public demo on the internet, so anyone can open it from a link. It needs no GPU and no key.

There are two ways. **Way 1 is enough for the hackathon.** Way 2 is for when you want the frontend and the backend in separate places.

| | Way 1: one place | Way 2: two places |
|---|---|---|
| Frontend (React) | Render | Vercel |
| Backend (FastAPI and SQLite) | Render | Render |
| Accounts needed | 1 | 2 |
| Links | One link for everything | One link for people, one for the backend |
| First visit after a quiet spell | Waits about a minute | The page opens at once, its data waits about a minute |

## Before you start
1. The newest code must be on the `main` branch on GitHub.
2. Have your GitHub login ready. Both sites let you sign up with it.

## Way 1: frontend and backend together on Render
The `Dockerfile` builds the frontend and puts it inside the backend, so one free server runs both. `render.yaml` already holds the settings.

1. Go to <https://dashboard.render.com/register> and sign up with GitHub.
2. Choose **New**, then **Blueprint**.
3. Find **DawaRok** in the list and choose **Connect**. If it is not there, let Render see the repository when it asks.
4. Type any name for the Blueprint, and keep the branch as `main`.
5. Render shows one web service, `dawa-rok`, on the **Free** plan. Choose **Deploy Blueprint**.
6. Open the service and watch the log. The first build takes a few minutes. When it says **Live**, copy the link at the top. It ends in `.onrender.com`.

That is all. The link opens the whole app.

## Way 2: frontend on Vercel, backend on Render
**First do Way 1.** That gives you the backend. Then:

1. In the project folder, put your own Render link in the first line below, and run it. It writes `web/vercel.json`, which sends everything under `/api` to your backend.
```bash
BACKEND=https://YOUR-APP.onrender.com
cat > web/vercel.json <<END
{
  "rewrites": [{ "source": "/api/:path*", "destination": "$BACKEND/api/:path*" }],
  "headers": [{ "source": "/api/:path*", "headers": [{ "key": "x-vercel-enable-rewrite-caching", "value": "0" }] }]
}
END
```
2. Commit that file and push it to `main`.
3. Go to <https://vercel.com/signup>, sign up with GitHub, and choose the free **Hobby** plan.
4. Choose **Add New**, then **Project**, and import **DawaRok**.
5. Set **Root Directory** to `web`. This matters: the frontend lives there. Vercel then recognises Vite by itself.
6. Choose **Deploy**. Your link ends in `.vercel.app`.

**Why it is done this way.** The browser only ever talks to the Vercel link, and Vercel passes `/api` on. So the cookie that gives each visitor a private copy keeps working, and the code needs no change. The `headers` line stops Vercel from keeping one visitor's data and showing it to another.

## Check that it works
1. **Today** opens and shows two failed batches on hold.
2. In **Bills**, the sample pictures appear. Open **Sample 4** and answer its questions.
3. In **Recall**, press **Load the newest CDSCO list**. Four more batches turn up.
4. Open the link in a private window. You should get a fresh copy, without the changes you just made.
5. Open it on a phone.

## What free means here
- **It sleeps.** Render stops a free server after 15 minutes without visitors, and the next visitor waits about a minute. Open the link yourself a few minutes before somebody important does.
- **It forgets.** When the server sleeps or restarts, everything typed into it is gone, and the practice store starts fresh. That is fine for a demo. **Do not keep a real store's records on it.**
- **It is small.** The free server has 512 MB of memory and a tenth of a processor. With those limits set on our own computer, the demo used about 100 MB and opened in 13 seconds.
- **It has a monthly limit.** Render gives 750 free hours a month, which covers one server running all the time. Without a payment card on file, Render pauses the service when a limit is reached and does not bill you.
- **Vercel's free plan** is for personal, non-commercial use.

## Reading new photos with Patram
The online demo uses the replies Patram really gave on the sample bills. To read a **new** photo it needs a running Patram, and that needs a 16 GB GPU, which neither Render nor Vercel gives for free.

If you have such a machine, start Patram on it as in part 3 of [HOW_TO_RUN.md](https://github.com/mihirphalke1/DawaRok/blob/main/docs/HOW_TO_RUN.md). Then, in Render, open the service, choose **Environment**, and add:

| Name | Value |
|---|---|
| `PATRAM_API_URL` | The `https` address of your Patram server, ending in `/v1` |
| `PATRAM_API_KEY` | The same key the Patram server was started with |
| `DAWAROK_DEMO_PAGES` | How many new pages a day all visitors together may send. It is 60 if you leave it out |

Put the key only there, never in GitHub.

## If something goes wrong
| What you see | What to do |
|---|---|
| The first page takes about a minute | The server was asleep. This is normal on the free plan |
| Render says the build failed | Read the last lines of the log. Then choose **Manual Deploy** to try again |
| Render does not list the repository | In GitHub, open **Settings**, **Applications**, **Render**, and allow DawaRok |
| On Vercel the page opens but shows no data | Open your `.onrender.com` link first and wait until it loads. If that works, check the address in `web/vercel.json` |
| Vercel says it cannot find a build | **Root Directory** is not set to `web` |
| "Patram is not connected" | Expected in the demo. The sample bills still work |
| My changes are gone | The server slept or restarted. See "What free means here" |

Limits read on 28 December 2026 from [Render](https://render.com/docs/free) and [Vercel](https://vercel.com/docs/rewrites). They can change.
