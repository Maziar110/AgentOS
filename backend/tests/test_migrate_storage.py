"""Tests for scripts/migrate_storage.py.

The copy set must come from what the source backend actually holds,
not a hardcoded list: collections added after the list was written
(agent_runs, llm_calls, run_schedules and the rest) used to be left
behind on every storage switch. --collections stays as an explicit
override, and the hardcoded list is only a fallback for a source that
cannot enumerate its collections.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.core.db import SQLiteDB
from scripts import migrate_storage

# Live collections the old hardcoded list missed (verified against app
# code, not invented): a row in any of these must survive a migration.
OUTSIDE_OLD_LIST = [
    "agent_runs",
    "llm_calls",
    "custom_mcp_servers",
    "agent_teams",
    "scheduler_claims",
    "run_schedules",
]

INSIDE_OLD_LIST = ["users", "workspaces", "tools"]


def _seed_source(path: Path) -> dict[str, int]:
    """Put rows in old-list and outside-list collections; return counts."""
    db = SQLiteDB(path=path)
    counts: dict[str, int] = {}
    for coll in INSIDE_OLD_LIST:
        db.set(coll, f"{coll}-1", {"name": f"{coll} one"})
        counts[coll] = 1
    for coll in OUTSIDE_OLD_LIST:
        db.set(coll, f"{coll}-1", {"name": f"{coll} one", "marker": coll})
        db.set(coll, f"{coll}-2", {"name": f"{coll} two"})
        counts[coll] = 2
    db.close()
    return counts


def _run_migrator(src: Path, dst: Path, *extra: str) -> int:
    return migrate_storage.main([
        "--source", "sqlite", "--source-path", str(src),
        "--target", "sqlite", "--target-path", str(dst),
        "--yes", *extra,
    ])


def test_default_copy_covers_collections_outside_old_list(tmp_path):
    """Default run copies every collection the source holds, including
    ones the old hardcoded list never knew about."""
    src = tmp_path / "source.db"
    dst = tmp_path / "target.db"
    expected = _seed_source(src)

    rc = _run_migrator(src, dst)
    assert rc == 0

    target = SQLiteDB(path=dst)
    try:
        for coll, want in expected.items():
            assert target.count(coll) == want, coll
        # A row from outside the old list round-trips intact.
        row = target.get("agent_runs", "agent_runs-1")
        assert row is not None
        assert row["marker"] == "agent_runs"
    finally:
        target.close()


def test_collections_override_limits_copy(tmp_path):
    """--collections still limits the copy to exactly what was asked."""
    src = tmp_path / "source.db"
    dst = tmp_path / "target.db"
    _seed_source(src)

    rc = _run_migrator(src, dst, "--collections", "users", "workspaces")
    assert rc == 0

    target = SQLiteDB(path=dst)
    try:
        assert target.count("users") == 1
        assert target.count("workspaces") == 1
        assert target.count("agent_runs") == 0
        assert target.count("llm_calls") == 0
    finally:
        target.close()


class _FakeConn:
    """Minimal sqlite3 connection stub: execute().fetchall() rows."""

    def __init__(self, names):
        self._names = names

    def execute(self, _sql):
        class _Rows:
            def __init__(self, names):
                self._names = names

            def fetchall(self):
                return [(name,) for name in self._names]

        return _Rows(self._names)


class _FakeSQLite:
    """Stand-in for SQLiteDB exposing only what list_collections reads."""

    def __init__(self, names):
        self._conn = _FakeConn(names)


def test_resolve_uses_enumerated_collections_and_skips_sqlite_internals():
    """sqlite_sequence is SQLite bookkeeping, never a collection to copy."""
    fake = _FakeSQLite(["sqlite_sequence", "users", "agent_runs"])
    assert migrate_storage.resolve_collections(fake, None) == ["agent_runs", "users"]


def test_resolve_falls_back_to_known_list_when_source_cannot_enumerate():
    """A source backend with no enumeration path keeps the old behaviour:
    copy the known list instead of copying nothing."""
    assert migrate_storage.resolve_collections(object(), None) == migrate_storage.COLLECTIONS


def test_resolve_override_wins_over_enumeration():
    fake = _FakeSQLite(["users", "agent_runs"])
    assert migrate_storage.resolve_collections(fake, ["tools"]) == ["tools"]


def test_build_backend_accepts_host_style_urls():
    """--target-url postgres://... or mysql://... builds an engine on the
    installed driver instead of failing on the bare scheme."""
    pg = migrate_storage.build_backend("postgres", "postgres://db:5432/agentos", None, None, "agentos")
    assert pg._engine.dialect.driver == "psycopg"
    my = migrate_storage.build_backend("mysql", "mysql://db:3306/agentos", None, None, "agentos")
    assert my._engine.dialect.driver == "pymysql"
