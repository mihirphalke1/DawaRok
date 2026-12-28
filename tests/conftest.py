import json, pathlib, shutil, sys
import pytest
ROOT = pathlib.Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT))
from app import base, lists, pretend, reader, store

@pytest.fixture
def db(tmp_path, monkeypatch):
    """A store with no stock, checked against the bundled 60-row sample, with no Patram connected. It has bought from the sellers on the synthetic bills before."""
    monkeypatch.setattr(base, "DATA", tmp_path / "data"); monkeypatch.setattr(lists, "FULL", tmp_path / "none.csv")
    monkeypatch.setattr(reader, "REAL", tmp_path / "real"); monkeypatch.setattr(reader, "live", lambda: False)
    c = base.connect()
    for name in sorted({h[0] for h in pretend.HEAD.values()}): c.execute("INSERT INTO distributors (name, name_key) VALUES (?,?)", (name, store.seller_key(name)))
    c.commit(); yield c; c.close()

@pytest.fixture(scope="session")
def key(): return json.loads((ROOT / "bills/dev/answers.json").read_text())

@pytest.fixture
def page(): return lambda name: (ROOT / "bills/dev" / f"{name}.png").read_bytes()

@pytest.fixture(scope="session")
def demo_files(tmp_path_factory):
    """The demo store, built once. Each test gets its own copy."""
    from app import demo
    with pytest.MonkeyPatch.context() as m:
        d = tmp_path_factory.mktemp("demo") / "data"; m.setattr(base, "DATA", d); m.setattr(lists, "FULL", d / "none.csv"); m.setattr(reader, "REAL", d / "none"); m.setattr(reader, "live", lambda: False)
        c = base.connect(); demo.build(c); c.close()
    return d

@pytest.fixture
def demo(db, demo_files):
    """Five bills in stock and ten ward issues, checked only against the list up to August 2026."""
    db.close(); shutil.copytree(demo_files, base.DATA, dirs_exist_ok=True); lists._cache.clear(); c = base.connect(); yield c; c.close()
