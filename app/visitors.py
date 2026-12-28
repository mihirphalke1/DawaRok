"""The public demo. With DAWAROK_DEMO=1 every visitor works in a private copy of the practice store, so nobody sees or uses up another person's.
A copy is deleted a day after it was last used. The number of copies and of new pages sent to Patram are both limited."""
import asyncio, datetime, os, pathlib, re, secrets, shutil, threading, time
from . import base

ON = os.environ.get("DAWAROK_DEMO") == "1"
KEEP, MOST = 24 * 3600, int(os.environ.get("DAWAROK_DEMO_COPIES", "120")); PAGES = int(os.environ.get("DAWAROK_DEMO_PAGES", "60"))      # new pages a day, over all visitors
NAME = "dawarok_visitor"; _lock, _sent, _done = threading.Lock(), {}, {}


def seed(): return base.DATA / "seed"


def prepare():
    """Build the practice store that every visitor starts from. It is built once."""
    if (seed() / "ready").exists(): return
    from . import demo
    shutil.rmtree(seed(), ignore_errors=True); mark = base.here.set(seed())
    try: c = base.connect(); demo.build(c); c.close(); (seed() / "ready").touch()
    finally: base.here.reset(mark)


def open_copy(who):
    d = base.DATA / "visitors" / who
    with _lock:
        if not (d / "ready").exists():
            old = sorted((p for p in d.parent.glob("*") if p.is_dir()), key=lambda p: p.stat().st_mtime); now = time.time()
            for i, p in enumerate(old):
                if now - p.stat().st_mtime > KEEP or len(old) - i >= MOST: shutil.rmtree(p, ignore_errors=True)
            shutil.copytree(seed(), d, dirs_exist_ok=True)
        os.utime(d)
    return d


def start_again():
    """Give this visitor a fresh copy."""
    with _lock: shutil.rmtree(base.data(), ignore_errors=True)
    open_copy(base.data().name)


def shared_list(db):
    """Every copy starts from the same list, and the button adds the same saved one. Those are held in memory once for everybody.
    Returns None if this visitor has loaded a file of their own."""
    v = [tuple(r) for r in db.execute("SELECT id, name, source, added FROM list_versions ORDER BY id")]
    return ("shared", *v) if ON and len(v) <= 2 and not any(r[2] == "file" for r in v) else None


def once(key, work):
    """Many visitors open the same sample. Its rows are looked for once."""
    if not ON: return work()
    if key not in _done:
        while len(_done) >= 60: _done.pop(next(iter(_done)), None)
        _done[key] = work()
    return _done[key]


def may_read():
    """Count one new page. The owner of the demo pays for each one."""
    if not ON: return True
    day = datetime.date.today()
    with _lock:
        n = _sent.get(day, 0); _sent.clear(); _sent[day] = n + (n < PAGES)
        return n < PAGES


class PerVisitor:
    def __init__(self, app): self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http": return await self.app(scope, receive, send)
        head = {k.decode().lower(): v.decode("latin-1") for k, v in scope["headers"]}; m = re.search(NAME + r"=([0-9a-f]{32})(?:;|$)", head.get("cookie", "")); who = m[1] if m else secrets.token_hex(16)
        safe = "; Secure; SameSite=None; Partitioned" if "https" in (scope.get("scheme"), head.get("x-forwarded-proto", "").split(",")[0].strip()) else "; SameSite=Lax"      # some hosts show the app inside their own page

        async def reply(message):
            if message["type"] == "http.response.start" and not m: message = {**message, "headers": [*message["headers"], (b"set-cookie", f"{NAME}={who}; Path=/; Max-Age={KEEP}; HttpOnly{safe}".encode())]}
            await send(message)
        if not scope["path"].startswith("/api/"): return await self.app(scope, receive, reply)
        mark = base.here.set(await asyncio.to_thread(open_copy, who))
        try: await self.app(scope, receive, reply)
        finally: base.here.reset(mark)
