"""Tests for the pluggable storage backends.

Covers the SQL backend (SQLAlchemyDB over a temp-file SQLite URL), the
MongoDB backend (MongoDB with an injected in-memory fake client, so no
server is needed), and make_db routing (one URL env var + typed backend
name picks the adapter, unknown values fail fast).
"""

import pytest

from app.core.collections import USERS
from app.core.config import settings
from app.core.db import (
    FirestoreDB,
    MongoDB,
    SQLAlchemyDB,
    SQLiteDB,
    make_db,
    normalize_database_url,
)

# ─── SQLAlchemyDB (SQLite URL) ──────────────────────────────────────


@pytest.fixture
def sql_db(tmp_path):
    return SQLAlchemyDB(url=f"sqlite:///{tmp_path}/agentos.db")


def test_sql_set_get_roundtrip(sql_db):
    sql_db.set("users", "u1", {"id": "u1", "email": "a@example.com", "n": 3})
    got = sql_db.get("users", "u1")
    assert got["id"] == "u1" and got["email"] == "a@example.com" and got["n"] == 3
    # Writes are stamped, like FirestoreDB.
    assert got["created_at"] and got["updated_at"]
    assert sql_db.get("users", "missing") is None


def test_sql_add_assigns_id_and_query_filters(sql_db):
    sql_db.add("agents", {"name": "A", "owner": "x"})
    sql_db.add("agents", {"name": "B", "owner": "y"})
    sql_db.add("agents", {"name": "C", "owner": "x"})
    assert sql_db.count("agents") == 3
    mine = sql_db.query("agents", "owner", "x")
    assert {r["name"] for r in mine} == {"A", "C"}
    assert sql_db.query("agents", "owner", "nobody") == []


def test_sql_overwrite_and_delete(sql_db):
    sql_db.set("tools", "t1", {"id": "t1", "v": 1})
    sql_db.set("tools", "t1", {"id": "t1", "v": 2})
    assert sql_db.get("tools", "t1")["v"] == 2
    sql_db.delete("tools", "t1")
    assert sql_db.get("tools", "t1") is None
    assert sql_db.count("tools") == 0


def test_sql_query_since_and_top(sql_db):
    sql_db.set("memory_entries", "m1", {"id": "m1", "created_at": "2026-01-01T00:00:00Z"})
    sql_db.set("memory_entries", "m2", {"id": "m2", "created_at": "2026-06-01T00:00:00Z"})
    sql_db.set("memory_entries", "m3", {"id": "m3", "created_at": "2026-12-01T00:00:00Z"})
    recent = sql_db.query_since("memory_entries", None, None, "2026-05-01T00:00:00Z")
    assert [r["id"] for r in recent] == ["m2", "m3"]
    top = sql_db.query_top("memory_entries", None, None, 2)
    assert [r["id"] for r in top] == ["m3", "m2"]


def test_sql_invalid_collection_name(sql_db):
    with pytest.raises(ValueError):
        sql_db.set("users; DROP TABLE users", "u1", {"id": "u1"})


def test_sql_needs_url(monkeypatch):
    monkeypatch.setattr(settings, "DATABASE_URL", "")
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "sql")
    with pytest.raises(RuntimeError, match="DATABASE_URL is not set"):
        SQLAlchemyDB()


@pytest.mark.parametrize(
    "given, expected",
    [
        ("postgres://db:5432/agentos", "postgresql+psycopg://db:5432/agentos"),
        (
            "postgresql://db:5432/agentos?sslmode=require",
            "postgresql+psycopg://db:5432/agentos?sslmode=require",
        ),
        ("POSTGRES://db:5432/agentos", "postgresql+psycopg://db:5432/agentos"),
        ("PostgreSQL://db:5432/agentos", "postgresql+psycopg://db:5432/agentos"),
        ("postgresql+psycopg://db:5432/agentos", "postgresql+psycopg://db:5432/agentos"),
        ("mysql://db:3306/agentos", "mysql+pymysql://db:3306/agentos"),
        ("MySQL://db:3306/agentos", "mysql+pymysql://db:3306/agentos"),
        ("mysql+pymysql://db:3306/agentos", "mysql+pymysql://db:3306/agentos"),
        ("sqlite:///data/agentos.db", "sqlite:///data/agentos.db"),
        ("  ", ""),
        (None, ""),
    ],
)
def test_normalize_database_url(given, expected):
    assert normalize_database_url(given) == expected


@pytest.mark.parametrize(
    "url, dialect, driver",
    [
        ("postgres://db:5432/agentos", "postgresql", "psycopg"),
        ("POSTGRESQL://db:5432/agentos", "postgresql", "psycopg"),
        ("mysql://db:3306/agentos", "mysql", "pymysql"),
    ],
)
def test_sql_url_argument_uses_installed_driver(url, dialect, driver):
    """SQLAlchemyDB(url=...), the path migrate_storage.py takes, builds an
    engine on the installed driver. Building an engine does not connect."""
    db = SQLAlchemyDB(url=url)
    assert db._engine.dialect.name == dialect
    assert db._engine.dialect.driver == driver


def test_sql_env_url_uses_installed_driver(monkeypatch):
    """A host-provided postgres:// DATABASE_URL builds a psycopg engine."""
    monkeypatch.setattr(settings, "DATABASE_URL", "postgres://db:5432/agentos")
    db = SQLAlchemyDB()
    assert db._engine.dialect.name == "postgresql"
    assert db._engine.dialect.driver == "psycopg"


def test_sql_and_sqlite_agree(tmp_path):
    """Same operations on both SQL-shaped backends give the same rows."""
    rows = [
        ("users", "u1", {"id": "u1", "email": "a@example.com"}),
        ("users", "u2", {"id": "u2", "email": "b@example.com"}),
    ]
    sql = SQLAlchemyDB(url=f"sqlite:///{tmp_path}/a.db")
    lite = SQLiteDB(path=tmp_path / "b.db")
    for coll, doc_id, doc in rows:
        sql.set(coll, doc_id, doc)
        lite.set(coll, doc_id, doc)
    # Same ids and fields (created_at stamps differ by write time).
    assert [(r["id"], r["email"]) for r in sql.query("users")] == [
        (r["id"], r["email"]) for r in lite.query("users")
    ]
    assert sql.count("users") == lite.count("users")


# ─── MongoDB (fake in-memory client) ────────────────────────────────


class _FakeCursor:
    def __init__(self, docs):
        self._docs = list(docs)

    def sort(self, field, direction):
        self._docs.sort(key=lambda d: d.get(field), reverse=direction < 0)
        return self

    def limit(self, n):
        self._docs = self._docs[:n]
        return self

    def __iter__(self):
        return iter(self._docs)


def _match(doc, filt):
    for key, want in filt.items():
        if isinstance(want, dict) and "$gte" in want:
            if str(doc.get(key, "")) < str(want["$gte"]):
                return False
        elif doc.get(key) != want:
            return False
    return True


class _FakeCollection:
    def __init__(self):
        self._docs = {}

    def find_one(self, filt):
        for doc in self._docs.values():
            if _match(doc, filt):
                return dict(doc)
        return None

    def find(self, filt=None):
        return _FakeCursor(d for d in self._docs.values() if _match(d, filt or {}))

    def replace_one(self, filt, payload, upsert=False):
        key = filt.get("_id")
        if key in self._docs or upsert:
            self._docs[key] = dict(payload)

    def delete_one(self, filt):
        key = filt.get("_id")
        self._docs.pop(key, None)

    def count_documents(self, filt=None):
        return sum(1 for d in self._docs.values() if _match(d, filt or {}))


class _FakeMongoClient:
    def __init__(self):
        self._dbs = {}

    def __getitem__(self, name):
        return self._dbs.setdefault(name, {})

    def close(self):
        pass


class _FakeMongoDb(dict):
    def __getitem__(self, name):
        if name not in self:
            self[name] = _FakeCollection()
        return super().__getitem__(name)


@pytest.fixture
def mongo_db():
    client = _FakeMongoClient()
    # The client returns plain dicts as "databases"; swap in the collection
    # holder so _db[name] gives a _FakeCollection.
    client._dbs["agentos"] = _FakeMongoDb()
    return MongoDB(uri="mongodb://localhost:27017/agentos", client=client)


def test_mongo_set_get_roundtrip(mongo_db):
    mongo_db.set("users", "u1", {"id": "u1", "email": "a@example.com"})
    got = mongo_db.get("users", "u1")
    assert got["id"] == "u1" and got["email"] == "a@example.com"
    assert mongo_db.get("users", "missing") is None


def test_mongo_query_and_count(mongo_db):
    mongo_db.add("agents", {"name": "A", "owner": "x"})
    mongo_db.add("agents", {"name": "B", "owner": "y"})
    assert mongo_db.count("agents") == 2
    assert [r["name"] for r in mongo_db.query("agents", "owner", "x")] == ["A"]
    assert mongo_db.count("agents", "owner", "y") == 1


def test_mongo_delete_and_top(mongo_db):
    mongo_db.set("memory_entries", "m1", {"id": "m1", "created_at": "2026-01-01T00:00:00Z"})
    mongo_db.set("memory_entries", "m2", {"id": "m2", "created_at": "2026-12-01T00:00:00Z"})
    top = mongo_db.query_top("memory_entries", None, None, 1)
    assert [r["id"] for r in top] == ["m2"]
    mongo_db.delete("memory_entries", "m1")
    assert mongo_db.count("memory_entries") == 1


def test_mongo_client_is_shared_across_instances():
    # get_db builds a fresh handle per request; the MongoClient pool
    # underneath must be shared, or every request pays the full Atlas
    # connection setup on its first query. Construction is lazy, so no
    # live server is needed here.
    uri = "mongodb://localhost:27099/agentos-shared-pool-test"
    first = MongoDB(uri=uri)
    second = MongoDB(uri=uri)
    assert first._client is second._client
    # Closing a per-request handle must not tear down the shared pool.
    first.close()
    third = MongoDB(uri=uri)
    assert third._client is second._client


def test_mongo_needs_uri(monkeypatch):
    monkeypatch.setattr(settings, "MONGODB_URI", "")
    monkeypatch.setattr(settings, "DATABASE_URL", "")
    with pytest.raises(RuntimeError, match="MONGODB_URI is not set"):
        MongoDB()


# ─── make_db routing ────────────────────────────────────────────────


def test_make_db_routes_sqlite(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "sqlite")
    db = make_db(path=tmp_path / "x.db")
    assert isinstance(db, SQLiteDB)


def test_make_db_routes_sql(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "postgres")
    monkeypatch.setattr(settings, "DATABASE_URL", f"sqlite:///{tmp_path}/p.db")
    db = make_db()
    assert isinstance(db, SQLAlchemyDB)
    db.set(USERS, "u1", {"id": "u1"})
    assert db.get(USERS, "u1")["id"] == "u1"


def test_make_db_routes_mongo(monkeypatch):
    # MongoClient construction is lazy: routing to MongoDB needs no live
    # server, the first query is what connects. (Live behaviour of the
    # adapter is covered by the injected-client mongo tests above.)
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "mongo")
    monkeypatch.setattr(settings, "MONGODB_URI", "mongodb://localhost:27017/agentos")
    db = make_db()
    assert isinstance(db, MongoDB)


def test_make_db_unknown_backend_fails_fast(monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "oracle")
    with pytest.raises(ValueError, match="Invalid STORAGE_BACKEND"):
        make_db()


def test_make_db_default_is_firestore(monkeypatch):
    monkeypatch.setattr(settings, "STORAGE_BACKEND", "")
    monkeypatch.delenv("AGENTOS_MODE", raising=False)
    monkeypatch.delenv("LOCAL_MODE", raising=False)
    db = make_db()
    assert isinstance(db, FirestoreDB)
