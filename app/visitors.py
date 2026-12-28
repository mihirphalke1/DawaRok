"""The public demo. With DAWAROK_DEMO=1 every visitor works in a private copy of the practice store, so nobody sees or uses up another person's.
A copy is deleted a day after it was last used. The number of copies and of new pages sent to Patram are both limited."""
import asyncio, copy, datetime, hashlib, os, pathlib, pickle, re, secrets, shutil, threading, time
from . import base

ON = os.environ.get("DAWAROK_DEMO") == "1"
KEEP, MOST = 24 * 3600, int(os.environ.get("DAWAROK_DEMO_COPIES", "120")); PAGES = int(os.environ.get("DAWAROK_DEMO_PAGES", "60"))      # new pages a day, over all visitors
NAME = "dawarok_visitor"; _lock, _sent, _done = threading.Lock(), {}, {}


def seed(): return base.DATA / "seed"


def prepare():
    """Build the practice store that every visitor starts from. It is built once."""
    if (seed() / "ready").exists(): return remember()
    from . import demo, home, store
    shutil.rmtree(seed(), ignore_errors=True); mark = base.here.set(seed())
    try:
        c = base.connect(); demo.build(c); c.close()
        for p in store.samples().values(): home.thumb(p, store.sample_name(p))      # made once here, or every visitor waits while a slow server makes all twenty
        for p in (seed() / "pages").glob("*.*"): home.thumb(p, p.name.split(".")[0])
        (seed() / "ready").touch()
    finally: base.here.reset(mark)
    remember()


def remember():
    """Free hosting is slow. What comes out the same for every visitor is worked out once, kept in a file, and loaded at the next start."""
    f = base.DATA / "done.pickle"
    if f.exists(): _done.update(pickle.loads(f.read_bytes())); return
    from . import home, reader, recall, store
    d = base.DATA / "trial"; shutil.rmtree(d, ignore_errors=True); shutil.copytree(seed(), d); mark = base.here.set(d); c = base.connect()
    try:
        for n, p in store.samples().items():
            if reader.saved(hashlib.sha256(p.read_bytes()).hexdigest()): store.add_page(c, p.read_bytes())
        for load in (lambda: None, lambda: recall.saved_cdsco(c)): load(); home.today(c); store.recent(c)
    finally: c.close(); base.here.reset(mark); shutil.rmtree(d, ignore_errors=True)
    f.write_bytes(pickle.dumps(_done))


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
    return ("shared", *v) if ON and v and all(r[2] == "cdsco" for r in v[1:]) else None


def once(key, work):
    """Many visitors open the same sample. Its rows are looked for once."""
    if not ON: return work()
    if key not in _done:
        while len(_done) >= 200: _done.pop(next(iter(_done)), None)
        _done[key] = work()
    return _done[key]


class SharedList:
    """A failed list that remembers what it said about a batch. The answers are the list's own."""
    def __init__(self, failed): self.failed, self.rows, self.info, self.said = failed, failed.rows, failed.info, {}

    def _ask(self, how, row):
        k = (how, *(row.get(f) for f in ("batch", "product", "expiry")))
        if k not in self.said:
            if len(self.said) >= 5000: self.said.clear()
            self.said[k] = getattr(self.failed, how)(row)
        return self.said[k]

    def check(self, row): return self._ask("check", row)
    def matches(self, row): return self._ask("matches", row)


def shared(db, make):
    key = shared_list(db)
    if not key: return make()
    mine = copy.copy(once(key, lambda: SharedList(make()))); mine.info = {**mine.info, "loaded_at": db.execute("SELECT loaded_at FROM list_versions ORDER BY id DESC LIMIT 1").fetchone()[0]}      # when this visitor loaded it
    return mine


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
