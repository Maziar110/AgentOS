"""Pluggable data access layer for AgentOS Studio.

Every backend implements the same document-store interface (collections of
plain dicts with ``id`` plus ISO-8601 ``created_at``/``updated_at``), so
services run unchanged on any of them. Backends:

- :class:`FirestoreDB` - Cloud Firestore (shared mode default).
- :class:`SQLiteDB` - local SQLite file (local mode default, stdlib only).
- :class:`SQLAlchemyDB` - any SQL database behind a ``DATABASE_URL``
  (Postgres, MySQL, SQLite) - the Open WebUI / Langflow pattern.
- :class:`MongoDB` - MongoDB, one collection per AgentOS collection.

Design rules that keep the migration simple and index-free:

- Documents are plain dicts that ALWAYS include ``id`` plus ISO-8601
  ``created_at``/``updated_at`` strings and an optional ``deleted_at`` -
  matching the field names the public API schemas already expose, so the API
  contract (and the frontend) does not change.
- At most ONE equality filter is pushed down to the store. All additional
  filtering, ordering, pagination and aggregation happen in Python - this
  avoids composite-index setup entirely, so a brand-new database works
  with zero console work.
- ``set`` persists every key (including explicit ``None``) so reads mirror
  the old relational rows (every column present).
"""

import json
import re
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from app.core.firebase import get_firestore_db


class AttrDict(dict):
    """A dict that also exposes its keys as attributes (read/write).

    The routers historically used ``current_user.id`` style attribute access
    on ORM objects; documents are dicts now, so this shim keeps both styles
    working (``user.id`` and ``user["id"]``).
    """

    def __getattr__(self, key):
        try:
            return self[key]
        except KeyError:
            raise AttributeError(key)

    def __setattr__(self, key, value):
        self[key] = value


def new_id() -> str:
    """Generate a UUID string used as the document ID (matches API UUID ids)."""
    return str(uuid.uuid4())


def now_iso() -> str:
    """Current UTC time as an ISO-8601 string (lexicographically sortable).

    One format everywhere: the ``Z`` suffix. Rows written before this
    landed carry ``+00:00`` instead, and a bare string compare of the
    two formats misorders rows inside the same second (``Z`` sorts
    after ``.``), so every compare goes through :func:`normalize_iso`.
    """
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def normalize_iso(value: str | None) -> str:
    """Rewrite an ISO timestamp to the one canonical form (``Z`` suffix).

    Accepts ``+00:00`` rows, ``Z`` rows, and naive values (read as
    UTC); unparseable or empty values come back as ``""`` so they sort
    before any real timestamp instead of raising mid-query.
    """
    if not value:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    try:
        parsed = datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return ""
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def stamp(payload: dict) -> dict:
    """Ensure a payload has id/created_at/updated_at timestamps."""
    payload.setdefault("id", new_id())
    if not payload.get("created_at"):
        payload["created_at"] = now_iso()
    payload["updated_at"] = now_iso()
    return AttrDict(payload)


def sort_rows(
    rows: list[dict],
    key: str,
    desc: bool = True,
    nulls_last: bool = True,
) -> list[dict]:
    """Sort document dicts by a field (ISO timestamps sort lexicographically)."""

    def _key(row: dict):
        v = row.get(key)
        return v if v is not None else ("" if nulls_last else "\uffff")

    return sorted(rows, key=_key, reverse=desc)


class FirestoreDB:
    """Thin, lazy wrapper around a google-cloud-firestore client.

    The client is constructed on first use so importing this module never
    requires Firebase credentials (tests inject a fake client instead).
    """

    def __init__(self, client: Any = None):
        self._client = client

    @property
    def client(self):
        if self._client is None:
            self._client = get_firestore_db()
        return self._client

    # ─── Document operations ───────────────────────────────────────────

    def get(self, coll: str, doc_id: str) -> dict | None:
        """Fetch a single document; returns None when missing."""
        snap = self.client.collection(coll).document(doc_id).get()
        if not snap.exists:
            return None
        data = dict(snap.to_dict() or {})
        data["id"] = doc_id
        return AttrDict(data)

    def set(self, coll: str, doc_id: str, data: dict) -> None:
        """Create or overwrite a document (every key persisted, incl. None)."""
        payload = dict(data)
        if not payload.get("created_at"):
            payload["created_at"] = now_iso()
        payload["updated_at"] = now_iso()
        self.client.collection(coll).document(doc_id).set(payload)

    def set_if_absent(self, coll: str, doc_id: str, data: dict) -> bool:
        """Create a document only when no document with that id exists.

        Atomic on Firestore (``create`` fails when the doc exists), so
        two schedulers racing to claim the same firing get exactly one
        winner. Returns True when this call created the doc.
        """
        payload = dict(data)
        if not payload.get("created_at"):
            payload["created_at"] = now_iso()
        payload["updated_at"] = now_iso()
        try:
            self.client.collection(coll).document(doc_id).create(payload)
        except Exception as exc:  # noqa: BLE001 - only AlreadyExists means "lost the race"
            if exc.__class__.__name__ in ("AlreadyExists", "Conflict") or "already exists" in str(exc).lower():
                return False
            raise
        return True

    def add(self, coll: str, data: dict) -> str:
        """Insert a document, auto-generating an id; returns the id.

        ``data`` is stamped in place so callers that return the same dict get
        the id/created_at/updated_at fields for their response schemas.
        """
        stamp(data)
        doc_id = data["id"]
        self.set(coll, doc_id, data)
        return doc_id

    def delete(self, coll: str, doc_id: str) -> None:
        """Hard-delete a document."""
        self.client.collection(coll).document(doc_id).delete()

    def exists(self, coll: str, doc_id: str) -> bool:
        return self.get(coll, doc_id) is not None

    # ─── Query operations (single equality filter pushed to Firestore) ──

    def query(self, coll: str, field: str | None = None, value: Any = None) -> list[dict]:
        """Return all documents matching one equality filter (or all)."""
        from google.cloud.firestore_v1.base_query import FieldFilter

        ref = self.client.collection(coll)
        if field is not None:
            ref = ref.where(filter=FieldFilter(field, "==", value))
        rows: list[dict] = []
        for snap in ref.stream():
            data = dict(snap.to_dict() or {})
            data["id"] = snap.id
            rows.append(AttrDict(data))
        return rows

    def query_since(
        self,
        coll: str,
        field: str | None,
        value: Any,
        since_iso: str,
        limit: int | None = None,
    ) -> list[dict]:
        """Documents with one equality filter AND ``created_at >= since_iso``.

        Pushes BOTH filters down to Firestore first (composite ``(field,
        created_at)`` index declared in firestore.indexes.json). Only if the
        pushdown fails (missing index, client without support) does it fall
        back to a single-filter query + in-memory range filter. The fallback
        must NEVER run first - that would turn every call back into the full
        collection scan this helper exists to eliminate.
        """
        from google.cloud.firestore_v1.base_query import FieldFilter

        try:
            ref = self.client.collection(coll)
            if field is not None:
                ref = ref.where(filter=FieldFilter(field, "==", value))
            ref = ref.where(filter=FieldFilter("created_at", ">=", since_iso))
            if limit is not None:
                ref = ref.limit(limit)
            pushed: list[dict] = []
            for snap in ref.stream():
                data = dict(snap.to_dict() or {})
                data["id"] = snap.id
                pushed.append(AttrDict(data))
            return pushed
        except Exception:
            pass  # Composite index missing or client unsupported - filter below.
        rows = self.query(coll, field, value)
        rows = [r for r in rows if (r.get("created_at") or "") >= since_iso]
        if limit is not None:
            rows = rows[:limit]
        return rows

    def query_top(
        self,
        coll: str,
        field: str | None,
        value: Any,
        limit: int,
    ) -> list[dict]:
        """Newest N documents matching one equality filter (created_at DESC).

        Pushes ``order_by(created_at DESC).limit(N)`` to Firestore first
        (composite index in firestore.indexes.json); falls back to a
        single-filter query + Python sort/slice only if the pushdown fails.
        """
        from google.cloud.firestore_v1.base_query import FieldFilter

        try:
            ref = self.client.collection(coll)
            if field is not None:
                ref = ref.where(filter=FieldFilter(field, "==", value))
            from google.cloud.firestore_v1.query import Direction
            ref = ref.order_by("created_at", direction=Direction.DESCENDING)
            ref = ref.limit(limit)
            pushed: list[dict] = []
            for snap in ref.stream():
                data = dict(snap.to_dict() or {})
                data["id"] = snap.id
                pushed.append(AttrDict(data))
            return pushed
        except Exception:
            pass
        rows = self.query(coll, field, value)
        rows.sort(key=lambda r: r.get("created_at") or "", reverse=True)
        return rows[:limit]

    # ─── Aggregate query builders (internal) ────────────────────────────

    def _aggregate(self, coll: str, field: str | None, value: Any):
        """Server-side count() over an equality filter (or the whole set)."""
        from google.cloud.firestore_v1.base_query import FieldFilter

        ref = self.client.collection(coll)
        if field is not None:
            ref = ref.where(filter=FieldFilter(field, "==", value))
        return ref.count().get()

    def _aggregate_since(self, coll: str, field: str | None, value: Any, since_iso: str):
        """Server-side count() over equality + created_at >= range."""
        from google.cloud.firestore_v1.base_query import FieldFilter

        ref = self.client.collection(coll)
        if field is not None:
            ref = ref.where(filter=FieldFilter(field, "==", value))
        ref = ref.where(filter=FieldFilter("created_at", ">=", since_iso))
        return ref.count().get()

    def get_first(self, coll: str, field: str | None = None, value: Any = None) -> dict | None:
        """Return the first matching document (or None)."""
        rows = self.query(coll, field, value)
        return rows[0] if rows else None

    def count(self, coll: str, field: str | None = None, value: Any = None) -> int:
        """Count documents (native Firestore aggregation when available).

        Uses the server-side ``count()`` aggregate query when the client
        supports it (google-cloud-firestore >= 2.16); falls back to a Python
        scan otherwise (tests / fake client). This avoids downloading every
        matching document just to compute a number.
        """
        try:
            agg = self._aggregate(coll, field, value)
            return int(agg[0][0].value)
        except Exception:
            return len(self.query(coll, field, value))

    def sum_field(self, coll: str, field: str | None, value: Any, sum_key: str) -> float:
        """Sum a numeric field over matching documents."""
        total = 0
        for row in self.query(coll, field, value):
            total += row.get(sum_key) or 0
        return total

    def sum_since(self, coll: str, field: str | None, value: Any, sum_key: str, since_iso: str) -> float:
        """Sum a numeric field over documents with created_at >= since."""
        total = 0
        for row in self.query_since(coll, field, value, since_iso):
            total += row.get(sum_key) or 0
        return total

    def count_since(self, coll: str, field: str | None, value: Any, since_iso: str) -> int:
        """Count documents with created_at >= since (aggregate when possible).

        Falls back to filtering the equality-filtered rows in Python (never
        rethrows a composite-index error - the range is applied in memory).
        """
        try:
            agg = self._aggregate_since(coll, field, value, since_iso)
            return int(agg[0][0].value)
        except Exception:
            rows = self.query(coll, field, value)
            return sum(1 for r in rows if (r.get("created_at") or "") >= since_iso)

    def avg_field(self, coll: str, field: str | None, value: Any, avg_key: str) -> float:
        """Average a numeric field over matching documents."""
        rows = self.query(coll, field, value)
        if not rows:
            return 0.0
        return sum(row.get(avg_key) or 0 for row in rows) / len(rows)

    def group_sum(
        self,
        coll: str,
        field: str | None,
        value: Any,
        group_key: str,
        sum_key: str,
    ) -> dict[str, float]:
        """Sum a numeric field grouped by another field (top-N friendly)."""
        result: dict[str, float] = {}
        for row in self.query(coll, field, value):
            group = row.get(group_key)
            if group is None:
                continue
            result[group] = result.get(group, 0) + (row.get(sum_key) or 0)
        return result


# ─── Local SQLite backend ──────────────────────────────────────────────

_TABLE_NAME_RE = re.compile(r"[A-Za-z0-9_]+")


def _matches(doc: dict, field: str | None, value: Any) -> bool:
    """One equality filter, mirroring Firestore ``==`` (bool != int)."""
    if field is None:
        return True
    actual = doc.get(field)
    if isinstance(value, bool) or isinstance(actual, bool):
        return isinstance(actual, bool) and isinstance(value, bool) and actual == value
    return actual == value


class SQLiteDB:
    """Local SQLite backend behind the same interface as :class:`FirestoreDB`.

    Stdlib ``sqlite3`` only, no new dependencies. One table per collection
    (``seq`` autoincrement PK for stable insertion order, ``id`` unique,
    ``doc`` holding the JSON document), same get/set/query/delete semantics as FirestoreDB, so services run unchanged
    in local mode. Firestore code is untouched - this is an additional
    backend selected by :func:`make_db`, never a replacement.
    """

    def __init__(self, path: str | Path | None = None):
        from app.core.config import settings

        self.path = Path(path) if path is not None else settings.sqlite_path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.RLock()
        self._conn = sqlite3.connect(str(self.path), check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA busy_timeout=5000")
        self._tables: set[str] = set()

    # ─── internals ───────────────────────────────────────────────

    def _table(self, coll: str) -> str:
        if not _TABLE_NAME_RE.fullmatch(coll):
            raise ValueError(f"Invalid collection name: {coll!r}")
        return f'"{coll}"'

    def _ensure_table(self, coll: str) -> None:
        if coll in self._tables:
            return
        self._conn.execute(
            f"CREATE TABLE IF NOT EXISTS {self._table(coll)} "
            "(seq INTEGER PRIMARY KEY AUTOINCREMENT, "
            "id TEXT UNIQUE NOT NULL, "
            "doc TEXT NOT NULL)"
        )
        self._conn.commit()
        self._tables.add(coll)

    def _fetch_all(self, coll: str) -> list[dict]:
        """All documents in insertion order."""
        with self._lock:
            self._ensure_table(coll)
            rows = self._conn.execute(
                f"SELECT id, doc FROM {self._table(coll)} ORDER BY seq"
            ).fetchall()
        docs: list[dict] = []
        for doc_id, raw in rows:
            data = json.loads(raw)
            data["id"] = doc_id
            docs.append(AttrDict(data))
        return docs

    def close(self) -> None:
        """Close the underlying connection (tests / shutdown)."""
        with self._lock:
            self._conn.close()

    # ─── Document operations (same semantics as FirestoreDB) ──────

    def get(self, coll: str, doc_id: str) -> dict | None:
        """Fetch a single document; returns None when missing."""
        with self._lock:
            self._ensure_table(coll)
            row = self._conn.execute(
                f"SELECT id, doc FROM {self._table(coll)} WHERE id = ?",
                (str(doc_id),),
            ).fetchone()
        if row is None:
            return None
        data = json.loads(row[1])
        data["id"] = row[0]
        return AttrDict(data)

    def set(self, coll: str, doc_id: str, data: dict) -> None:
        """Create or overwrite a document (every key persisted, incl. None)."""
        payload = dict(data)
        if not payload.get("created_at"):
            payload["created_at"] = now_iso()
        payload["updated_at"] = now_iso()
        raw = json.dumps(payload, default=str)
        with self._lock:
            self._ensure_table(coll)
            self._conn.execute(
                f"INSERT INTO {self._table(coll)} (id, doc) VALUES (?, ?) "
                "ON CONFLICT(id) DO UPDATE SET doc = excluded.doc",
                (str(doc_id), raw),
            )
            self._conn.commit()

    def set_if_absent(self, coll: str, doc_id: str, data: dict) -> bool:
        """Create a document only when no document with that id exists.

        One INSERT ... ON CONFLICT DO NOTHING under the connection lock,
        so two schedulers racing to claim the same firing get exactly
        one winner. Returns True when this call created the doc.
        """
        payload = dict(data)
        if not payload.get("created_at"):
            payload["created_at"] = now_iso()
        payload["updated_at"] = now_iso()
        raw = json.dumps(payload, default=str)
        with self._lock:
            self._ensure_table(coll)
            cur = self._conn.execute(
                f"INSERT INTO {self._table(coll)} (id, doc) VALUES (?, ?) "
                "ON CONFLICT(id) DO NOTHING",
                (str(doc_id), raw),
            )
            self._conn.commit()
            return cur.rowcount == 1

    def add(self, coll: str, data: dict) -> str:
        """Insert a document, auto-generating an id; returns the id."""
        stamp(data)
        doc_id = data["id"]
        self.set(coll, doc_id, data)
        return doc_id

    def delete(self, coll: str, doc_id: str) -> None:
        """Hard-delete a document."""
        with self._lock:
            self._ensure_table(coll)
            self._conn.execute(
                f"DELETE FROM {self._table(coll)} WHERE id = ?",
                (str(doc_id),),
            )
            self._conn.commit()

    def exists(self, coll: str, doc_id: str) -> bool:
        return self.get(coll, doc_id) is not None

    # ─── Query operations (single equality filter, in Python) ─────

    def query(self, coll: str, field: str | None = None, value: Any = None) -> list[dict]:
        """Return all documents matching one equality filter (or all)."""
        return [r for r in self._fetch_all(coll) if _matches(r, field, value)]

    def query_since(
        self,
        coll: str,
        field: str | None,
        value: Any,
        since_iso: str,
        limit: int | None = None,
    ) -> list[dict]:
        """Documents with one equality filter AND ``created_at >= since_iso``."""
        rows = [
            r
            for r in self.query(coll, field, value)
            if (r.get("created_at") or "") >= since_iso
        ]
        if limit is not None:
            rows = rows[:limit]
        return rows

    def query_top(
        self,
        coll: str,
        field: str | None,
        value: Any,
        limit: int,
    ) -> list[dict]:
        """Newest N documents matching one equality filter (created_at DESC)."""
        rows = self.query(coll, field, value)
        rows.sort(key=lambda r: r.get("created_at") or "", reverse=True)
        return rows[:limit]

    def get_first(self, coll: str, field: str | None = None, value: Any = None) -> dict | None:
        """Return the first matching document (or None)."""
        rows = self.query(coll, field, value)
        return rows[0] if rows else None

    def count(self, coll: str, field: str | None = None, value: Any = None) -> int:
        """Count documents matching one equality filter (or all)."""
        return len(self.query(coll, field, value))

    def sum_field(self, coll: str, field: str | None, value: Any, sum_key: str) -> float:
        """Sum a numeric field over matching documents."""
        total = 0
        for row in self.query(coll, field, value):
            total += row.get(sum_key) or 0
        return total

    def sum_since(self, coll: str, field: str | None, value: Any, sum_key: str, since_iso: str) -> float:
        """Sum a numeric field over documents with created_at >= since."""
        total = 0
        for row in self.query_since(coll, field, value, since_iso):
            total += row.get(sum_key) or 0
        return total

    def count_since(self, coll: str, field: str | None, value: Any, since_iso: str) -> int:
        """Count documents with created_at >= since."""
        rows = self.query(coll, field, value)
        return sum(1 for r in rows if (r.get("created_at") or "") >= since_iso)

    def avg_field(self, coll: str, field: str | None, value: Any, avg_key: str) -> float:
        """Average a numeric field over matching documents."""
        rows = self.query(coll, field, value)
        if not rows:
            return 0.0
        return sum(row.get(avg_key) or 0 for row in rows) / len(rows)

    def group_sum(
        self,
        coll: str,
        field: str | None,
        value: Any,
        group_key: str,
        sum_key: str,
    ) -> dict[str, float]:
        """Sum a numeric field grouped by another field (top-N friendly)."""
        result: dict[str, float] = {}
        for row in self.query(coll, field, value):
            group = row.get(group_key)
            if group is None:
                continue
            result[group] = result.get(group, 0) + (row.get(sum_key) or 0)
        return result


# ─── SQL backend (Postgres / MySQL / SQLite via SQLAlchemy) ───────────

#: Process-wide SQLAlchemy engine pool, keyed by database URL. One
#: engine per URL, shared by every per-request ``SQLAlchemyDB`` handle
#: (T22, B16). ``:memory:`` SQLite URLs are never cached: each handle
#: owns a private database.
# Bare schemes SQLAlchemy would hand to a driver this image doesn't install
# (psycopg2 for postgres, MySQLdb for mysql), pinned to the ones
# requirements.txt does. ``postgres`` is also refused outright by
# SQLAlchemy 2 ("Can't load plugin: sqlalchemy.dialects:postgres"), and
# many hosts hand out exactly that.
_SQL_SCHEME_DRIVERS = {
    "postgres": "postgresql+psycopg",
    "postgresql": "postgresql+psycopg",
    "mysql": "mysql+pymysql",
}


def normalize_database_url(url: str | None) -> str:
    """Make a SQL connection string usable with the drivers we install.

    The scheme is matched case-insensitively (``POSTGRES://`` works) and
    written back in lower case. A URL that already names a driver
    (``postgresql+...://``, ``mysql+...://``) keeps it. The rest of the
    URL is never touched.
    """
    url = (url or "").strip()
    scheme, sep, rest = url.partition("://")
    if not sep:
        return url
    scheme = scheme.lower()
    return _SQL_SCHEME_DRIVERS.get(scheme, scheme) + sep + rest


_ENGINE_CACHE: dict[str, Any] = {}
_ENGINE_CACHE_LOCK = threading.RLock()


class SQLAlchemyDB:
    """SQL backend behind the same interface as :class:`FirestoreDB`.

    One table per collection (``seq`` autoincrement PK for stable insertion
    order, ``id`` unique, ``doc`` holding the JSON document) - the same
    shape as :class:`SQLiteDB`, so the two agree row for row. Driven by a
    ``DATABASE_URL``: ``postgresql://user:pass@host:5432/db``,
    ``mysql+pymysql://user:pass@host:3306/db`` or a ``sqlite:///`` file
    URL. SQLAlchemy is already a dependency; the dialect driver is the
    only extra install (``psycopg[binary]`` for Postgres, ``PyMySQL``
    for MySQL). Filtering is done in Python after fetching a collection,
    exactly like the SQLite backend - the collections are small, and it
    keeps behaviour identical across every backend.
    """

    def __init__(self, url: str | None = None):
        from sqlalchemy import (
            JSON,
            Column,
            Integer,
            MetaData,
            String,
            Table,
            create_engine,
        )

        from app.core.config import settings

        self._url = normalize_database_url(url or settings.effective_database_url)
        if not self._url:
            raise RuntimeError(
                "DATABASE_URL is not set. Set it to your SQL connection string "
                "(e.g. postgresql://user:pass@host:5432/agentos) to use the "
                "sql/postgres/mysql storage backend."
            )
        connect_args: dict = {}
        if self._url.startswith("sqlite"):
            connect_args = {"check_same_thread": False}
        # Engines are process-wide pools, shared by every per-request
        # instance for the same URL (T22, B16: ``get_db`` constructs a
        # fresh handle per request, it must not rebuild the pool each
        # time). In-memory SQLite URLs are never shared: each instance
        # owns its own database, and sharing one would leak rows between
        # tests. ``close()`` only disposes an engine this instance owns.
        if ":memory:" in self._url:
            self._engine = create_engine(
                self._url,
                pool_pre_ping=True,
                connect_args=connect_args,
                json_serializer=lambda obj: json.dumps(obj, default=str),
            )
            self._owns_engine = True
        else:
            with _ENGINE_CACHE_LOCK:
                engine = _ENGINE_CACHE.get(self._url)
                if engine is None:
                    engine = create_engine(
                        self._url,
                        pool_pre_ping=True,
                        connect_args=connect_args,
                        json_serializer=lambda obj: json.dumps(obj, default=str),
                    )
                    _ENGINE_CACHE[self._url] = engine
            self._engine = engine
            self._owns_engine = False
        self._metadata = MetaData()
        self._tables: dict[str, Table] = {}
        self._lock = threading.RLock()
        self._types = (JSON, Column, Integer, String, Table)

    # ─── internals ───────────────────────────────────────────────

    def _table(self, coll: str):
        """Lazily create the table for a collection (once per process).

        Table creation runs under a Postgres advisory lock when the
        dialect is Postgres (the Langflow migration pattern): two replicas
        starting at once must not race CREATE TABLE into a
        UniqueViolation. The lock is transaction-scoped, so it releases
        when the CREATE commits. Other dialects rely on
        CREATE TABLE IF NOT EXISTS, which is atomic there.
        """
        with self._lock:
            if coll in self._tables:
                return self._tables[coll]
            if not _TABLE_NAME_RE.fullmatch(coll):
                raise ValueError(f"Invalid collection name: {coll!r}")
            JSON, Column, Integer, String, Table = self._types
            table = Table(
                coll,
                self._metadata,
                Column("seq", Integer, primary_key=True, autoincrement=True),
                # Length is required: MySQL refuses a bare VARCHAR, and
                # Postgres/SQLite accept the length fine. Ids are UUIDs
                # (36 chars), so 255 leaves plenty of room.
                Column("id", String(255), unique=True, nullable=False),
                Column("doc", JSON, nullable=False),
                extend_existing=True,
            )
            if self._engine.dialect.name == "postgresql":
                from sqlalchemy import text

                with self._engine.begin() as conn:
                    conn.execute(text("SELECT pg_advisory_xact_lock(727271)"))
                    table.create(conn, checkfirst=True)
            else:
                table.create(self._engine, checkfirst=True)
            self._tables[coll] = table
            return table

    def _session(self):
        from sqlalchemy.orm import Session

        return Session(self._engine, expire_on_commit=False)

    def _fetch_all(self, coll: str) -> list[dict]:
        from sqlalchemy import select

        table = self._table(coll)
        with self._lock, self._session() as session:
            rows = session.execute(
                select(table.c.id, table.c.doc).order_by(table.c.seq)
            ).all()
        docs: list[dict] = []
        for doc_id, raw in rows:
            data = dict(raw) if isinstance(raw, dict) else json.loads(raw)
            data["id"] = doc_id
            docs.append(AttrDict(data))
        return docs

    def close(self) -> None:
        """Dispose the engine (tests / shutdown).

        Only when this instance owns the engine: per-request instances
        share a cached engine, and disposing it out from under a live
        request would tear down the shared pool.
        """
        if getattr(self, "_owns_engine", True):
            self._engine.dispose()

    # ─── Document operations (same semantics as FirestoreDB) ──────

    def get(self, coll: str, doc_id: str) -> dict | None:
        """Fetch a single document; returns None when missing."""
        from sqlalchemy import select

        table = self._table(coll)
        with self._lock, self._session() as session:
            row = session.execute(
                select(table.c.id, table.c.doc).where(table.c.id == str(doc_id))
            ).first()
        if row is None:
            return None
        data = dict(row[1]) if isinstance(row[1], dict) else json.loads(row[1])
        data["id"] = row[0]
        return AttrDict(data)

    def set(self, coll: str, doc_id: str, data: dict) -> None:
        """Create or overwrite a document (every key persisted, incl. None)."""
        from sqlalchemy import select

        payload = dict(data)
        if not payload.get("created_at"):
            payload["created_at"] = now_iso()
        payload["updated_at"] = now_iso()
        table = self._table(coll)
        with self._lock, self._session() as session:
            existing = session.execute(
                select(table.c.id).where(table.c.id == str(doc_id))
            ).first()
            if existing is None:
                session.execute(
                    table.insert().values(id=str(doc_id), doc=payload)
                )
            else:
                session.execute(
                    table.update()
                    .where(table.c.id == str(doc_id))
                    .values(doc=payload)
                )
            session.commit()

    def set_if_absent(self, coll: str, doc_id: str, data: dict) -> bool:
        """Create a document only when no document with that id exists.

        A blind INSERT under the lock; a unique-key clash means another
        scheduler already claimed this firing. Returns True when this
        call created the doc.
        """
        from sqlalchemy.exc import IntegrityError

        payload = dict(data)
        if not payload.get("created_at"):
            payload["created_at"] = now_iso()
        payload["updated_at"] = now_iso()
        table = self._table(coll)
        with self._lock, self._session() as session:
            try:
                session.execute(table.insert().values(id=str(doc_id), doc=payload))
                session.commit()
            except IntegrityError:
                session.rollback()
                return False
            return True

    def add(self, coll: str, data: dict) -> str:
        """Insert a document, auto-generating an id; returns the id."""
        stamp(data)
        doc_id = data["id"]
        self.set(coll, doc_id, data)
        return doc_id

    def delete(self, coll: str, doc_id: str) -> None:
        """Hard-delete a document."""
        table = self._table(coll)
        with self._lock, self._session() as session:
            session.execute(table.delete().where(table.c.id == str(doc_id)))
            session.commit()

    def exists(self, coll: str, doc_id: str) -> bool:
        return self.get(coll, doc_id) is not None

    # ─── Query operations (single equality filter, in Python) ─────

    def query(self, coll: str, field: str | None = None, value: Any = None) -> list[dict]:
        """Return all documents matching one equality filter (or all)."""
        return [r for r in self._fetch_all(coll) if _matches(r, field, value)]

    def query_since(
        self,
        coll: str,
        field: str | None,
        value: Any,
        since_iso: str,
        limit: int | None = None,
    ) -> list[dict]:
        """Documents with one equality filter AND ``created_at >= since_iso``."""
        rows = [
            r
            for r in self.query(coll, field, value)
            if (r.get("created_at") or "") >= since_iso
        ]
        if limit is not None:
            rows = rows[:limit]
        return rows

    def query_top(
        self,
        coll: str,
        field: str | None,
        value: Any,
        limit: int,
    ) -> list[dict]:
        """Newest N documents matching one equality filter (created_at DESC)."""
        rows = self.query(coll, field, value)
        rows.sort(key=lambda r: r.get("created_at") or "", reverse=True)
        return rows[:limit]

    def get_first(self, coll: str, field: str | None = None, value: Any = None) -> dict | None:
        """Return the first matching document (or None)."""
        rows = self.query(coll, field, value)
        return rows[0] if rows else None

    def count(self, coll: str, field: str | None = None, value: Any = None) -> int:
        """Count documents matching one equality filter (or all)."""
        return len(self.query(coll, field, value))

    def sum_field(self, coll: str, field: str | None, value: Any, sum_key: str) -> float:
        """Sum a numeric field over matching documents."""
        total = 0
        for row in self.query(coll, field, value):
            total += row.get(sum_key) or 0
        return total

    def sum_since(self, coll: str, field: str | None, value: Any, sum_key: str, since_iso: str) -> float:
        """Sum a numeric field over documents with created_at >= since."""
        total = 0
        for row in self.query_since(coll, field, value, since_iso):
            total += row.get(sum_key) or 0
        return total

    def count_since(self, coll: str, field: str | None, value: Any, since_iso: str) -> int:
        """Count documents with created_at >= since."""
        rows = self.query(coll, field, value)
        return sum(1 for r in rows if (r.get("created_at") or "") >= since_iso)

    def avg_field(self, coll: str, field: str | None, value: Any, avg_key: str) -> float:
        """Average a numeric field over matching documents."""
        rows = self.query(coll, field, value)
        if not rows:
            return 0.0
        return sum(row.get(avg_key) or 0 for row in rows) / len(rows)

    def group_sum(
        self,
        coll: str,
        field: str | None,
        value: Any,
        group_key: str,
        sum_key: str,
    ) -> dict[str, float]:
        """Sum a numeric field grouped by another field (top-N friendly)."""
        result: dict[str, float] = {}
        for row in self.query(coll, field, value):
            group = row.get(group_key)
            if group is None:
                continue
            result[group] = result.get(group, 0) + (row.get(sum_key) or 0)
        return result


# ─── MongoDB backend ─────────────────────────────────────────────────


_MONGO_CLIENT_CACHE: dict[tuple[str, str], Any] = {}
_MONGO_CLIENT_CACHE_LOCK = threading.RLock()


class MongoDB:
    """MongoDB backend behind the same interface as :class:`FirestoreDB`.

    One Mongo collection per AgentOS collection, documents stored as-is
    with ``id`` as the Mongo ``_id`` (so the id is unique by construction).
    Driven by ``MONGODB_URI`` (or a ``mongodb://`` ``DATABASE_URL``) and
    ``MONGODB_DATABASE`` (default ``agentos``). pymongo is imported lazily
    so installs that never use Mongo do not need it. Document keys must
    be plain field names (no dots, no leading ``$``) - the app's own
    documents already are.
    """

    def __init__(self, uri: str | None = None, database: str | None = None, client: Any = None):
        from app.core.config import settings

        self._uri = uri or settings.effective_mongodb_uri
        self._database_name = database or (settings.MONGODB_DATABASE or "agentos").strip()
        if client is not None:
            self._client = client
            self._owns_client = True
        else:
            if not self._uri:
                raise RuntimeError(
                    "MONGODB_URI is not set. Set it to your MongoDB connection "
                    "string (e.g. mongodb://user:pass@host:27017/agentos) to use "
                    "the mongo storage backend."
                )
            # Clients are process-wide pools, shared by every per-request
            # instance for the same URI + database, like the SQLAlchemy
            # engine cache above: get_db builds a fresh handle per request,
            # and a fresh MongoClient per request pays the full Atlas
            # connection setup (SRV lookup, TLS, auth) on its first query
            # every time, seconds per request under concurrency. close()
            # only closes a client this instance owns (injected in tests).
            from pymongo import MongoClient

            key = (self._uri, self._database_name)
            with _MONGO_CLIENT_CACHE_LOCK:
                shared = _MONGO_CLIENT_CACHE.get(key)
                if shared is None:
                    shared = MongoClient(self._uri, serverSelectionTimeoutMS=5000)
                    _MONGO_CLIENT_CACHE[key] = shared
            self._client = shared
            self._owns_client = False
        self._db = self._client[self._database_name]

    # ─── internals ───────────────────────────────────────────────

    def _coll(self, coll: str):
        if not _TABLE_NAME_RE.fullmatch(coll):
            raise ValueError(f"Invalid collection name: {coll!r}")
        return self._db[coll]

    @staticmethod
    def _to_doc(raw: dict | None) -> dict | None:
        if raw is None:
            return None
        data = dict(raw)
        data.pop("_id", None)
        return AttrDict(data)

    def _filter(self, field: str | None, value: Any) -> dict:
        if field is None:
            return {}
        return {field: value}

    def close(self) -> None:
        """Close the client (tests / shutdown).

        Only when this instance owns the client: per-request instances
        share a cached client, and closing it out from under a live
        request would tear down the shared pool.
        """
        if not getattr(self, "_owns_client", True):
            return
        try:
            self._client.close()
        except Exception:
            pass

    # ─── Document operations (same semantics as FirestoreDB) ──────

    def get(self, coll: str, doc_id: str) -> dict | None:
        """Fetch a single document; returns None when missing."""
        raw = self._coll(coll).find_one({"_id": str(doc_id)})
        return self._to_doc(raw)

    def set(self, coll: str, doc_id: str, data: dict) -> None:
        """Create or overwrite a document (every key persisted, incl. None)."""
        payload = dict(data)
        if not payload.get("created_at"):
            payload["created_at"] = now_iso()
        payload["updated_at"] = now_iso()
        payload["id"] = str(doc_id)
        payload["_id"] = str(doc_id)
        self._coll(coll).replace_one({"_id": str(doc_id)}, payload, upsert=True)

    def set_if_absent(self, coll: str, doc_id: str, data: dict) -> bool:
        """Create a document only when no document with that id exists.

        ``insert_one`` on the ``_id`` unique index: a duplicate-key
        error means another scheduler already claimed this firing.
        Returns True when this call created the doc.
        """
        from pymongo.errors import DuplicateKeyError

        payload = dict(data)
        if not payload.get("created_at"):
            payload["created_at"] = now_iso()
        payload["updated_at"] = now_iso()
        payload["id"] = str(doc_id)
        payload["_id"] = str(doc_id)
        try:
            self._coll(coll).insert_one(payload)
        except DuplicateKeyError:
            return False
        return True

    def add(self, coll: str, data: dict) -> str:
        """Insert a document, auto-generating an id; returns the id."""
        stamp(data)
        doc_id = data["id"]
        self.set(coll, doc_id, data)
        return doc_id

    def delete(self, coll: str, doc_id: str) -> None:
        """Hard-delete a document."""
        self._coll(coll).delete_one({"_id": str(doc_id)})

    def exists(self, coll: str, doc_id: str) -> bool:
        return self.get(coll, doc_id) is not None

    # ─── Query operations ────────────────────────────────────────

    def query(self, coll: str, field: str | None = None, value: Any = None) -> list[dict]:
        """Return all documents matching one equality filter (or all)."""
        rows = self._coll(coll).find(self._filter(field, value))
        return [self._to_doc(r) for r in rows]

    def query_since(
        self,
        coll: str,
        field: str | None,
        value: Any,
        since_iso: str,
        limit: int | None = None,
    ) -> list[dict]:
        """Documents with one equality filter AND ``created_at >= since_iso``."""
        filt = self._filter(field, value)
        filt["created_at"] = {"$gte": since_iso}
        cursor = self._coll(coll).find(filt)
        if limit is not None:
            cursor = cursor.limit(limit)
        return [self._to_doc(r) for r in cursor]

    def query_top(
        self,
        coll: str,
        field: str | None,
        value: Any,
        limit: int,
    ) -> list[dict]:
        """Newest N documents matching one equality filter (created_at DESC)."""
        cursor = (
            self._coll(coll)
            .find(self._filter(field, value))
            .sort("created_at", -1)
            .limit(limit)
        )
        return [self._to_doc(r) for r in cursor]

    def get_first(self, coll: str, field: str | None = None, value: Any = None) -> dict | None:
        """Return the first matching document (or None)."""
        rows = self.query(coll, field, value)
        return rows[0] if rows else None

    def count(self, coll: str, field: str | None = None, value: Any = None) -> int:
        """Count documents matching one equality filter (or all)."""
        return self._coll(coll).count_documents(self._filter(field, value))

    def sum_field(self, coll: str, field: str | None, value: Any, sum_key: str) -> float:
        """Sum a numeric field over matching documents."""
        total = 0
        for row in self.query(coll, field, value):
            total += row.get(sum_key) or 0
        return total

    def sum_since(self, coll: str, field: str | None, value: Any, sum_key: str, since_iso: str) -> float:
        """Sum a numeric field over documents with created_at >= since."""
        total = 0
        for row in self.query_since(coll, field, value, since_iso):
            total += row.get(sum_key) or 0
        return total

    def count_since(self, coll: str, field: str | None, value: Any, since_iso: str) -> int:
        """Count documents with created_at >= since."""
        filt = self._filter(field, value)
        filt["created_at"] = {"$gte": since_iso}
        return self._coll(coll).count_documents(filt)

    def avg_field(self, coll: str, field: str | None, value: Any, avg_key: str) -> float:
        """Average a numeric field over matching documents."""
        rows = self.query(coll, field, value)
        if not rows:
            return 0.0
        return sum(row.get(avg_key) or 0 for row in rows) / len(rows)

    def group_sum(
        self,
        coll: str,
        field: str | None,
        value: Any,
        group_key: str,
        sum_key: str,
    ) -> dict[str, float]:
        """Sum a numeric field grouped by another field (top-N friendly)."""
        result: dict[str, float] = {}
        for row in self.query(coll, field, value):
            group = row.get(group_key)
            if group is None:
                continue
            result[group] = result.get(group, 0) + (row.get(sum_key) or 0)
        return result


#: Any storage backend. Services and routers take this type; no caller
#: names a single backend in an annotation anymore (T22, B17).
AnyDB = FirestoreDB | SQLiteDB | SQLAlchemyDB | MongoDB


def make_db(path: str | Path | None = None) -> AnyDB:
    """Storage factory: picks the backend from the resolved config.

    ``STORAGE_BACKEND`` env wins, else the ``storage_backend`` key in
    ``agentos.yaml``, else sqlite in local mode and firestore otherwise
    (see ``settings.effective_storage_backend``). No Firebase project is
    required for the sqlite / sql / mongo backends.
    """
    from app.core.config import settings

    backend = settings.effective_storage_backend
    if backend == "sqlite":
        return SQLiteDB(path=path)
    if backend in ("sql", "postgres", "mysql"):
        return SQLAlchemyDB()
    if backend == "mongo":
        return MongoDB()
    return FirestoreDB()
