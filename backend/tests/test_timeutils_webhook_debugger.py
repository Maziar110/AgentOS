"""Tests for time helpers and the webhook debugger service.

These modules had the thinnest coverage in the backend (timeutils 0%,
webhook_debugger around half) and the debugger carries SSRF protection,
which is exactly the kind of code that must not regress silently.
"""

from datetime import datetime, timedelta, timezone

import httpx
import pytest

from app.core.db import FirestoreDB
from app.core.timeutils import safe_duration_ms
from app.services import webhook_debugger
from app.services.webhook_debugger import _is_safe_url


class TestSafeDurationMs:
    def test_none_start_returns_none(self):
        assert safe_duration_ms(None) is None

    def test_aware_datetimes(self):
        start = datetime(2026, 12, 13, 10, 0, 0, tzinfo=timezone.utc)
        now = start + timedelta(seconds=2, milliseconds=500)
        assert safe_duration_ms(start, now) == 2500

    def test_naive_start_is_treated_as_utc(self):
        # SQLite reads DateTime(timezone=True) columns back naive. The
        # helper must not raise the naive/aware subtraction TypeError.
        start = datetime(2026, 12, 13, 10, 0, 0)
        now = datetime(2026, 12, 13, 10, 0, 3, tzinfo=timezone.utc)
        assert safe_duration_ms(start, now) == 3000

    def test_defaults_now_to_current_time(self):
        start = datetime.now(timezone.utc) - timedelta(seconds=5)
        result = safe_duration_ms(start)
        assert result is not None
        assert 4000 <= result <= 10000


class TestIsSafeUrl:
    @pytest.mark.parametrize(
        "url",
        [
            "https://example.com/hook",
            "http://hooks.example.org:8080/x?y=1",
            "https://8.8.8.8/hook",
        ],
    )
    def test_public_urls_allowed(self, url):
        assert _is_safe_url(url) is True

    @pytest.mark.parametrize(
        "url",
        [
            "http://localhost/hook",
            "http://127.0.0.1/hook",
            "http://0.0.0.0/hook",
            "http://169.254.169.254/latest/meta-data",
            "http://metadata.google.internal/computeMetadata/v1",
            "http://10.0.0.5/hook",
            "http://172.16.0.5/hook",
            "http://172.31.255.1/hook",
            "http://192.168.1.10/hook",
            "ftp://example.com/hook",
            "file:///etc/passwd",
            "not a url",
            "",
        ],
    )
    def test_private_and_bad_urls_blocked(self, url):
        assert _is_safe_url(url) is False


@pytest.fixture
def db(firestore_client):
    return FirestoreDB(client=firestore_client)


class TestWebhookLogs:
    def test_log_redacts_auth_headers_and_truncates_response(self, db):
        entry = webhook_debugger.log_webhook(
            db,
            workspace_id="ws1",
            webhook_id="wh1",
            direction="outbound",
            method="POST",
            url="https://example.com/hook",
            headers={
                "Authorization": "Bearer secret",
                "Cookie": "session=secret",
                "X-Custom": "kept",
            },
            body='{"a": 1}',
            status_code=200,
            response_body="x" * 5000,
            duration_ms=42,
        )
        assert entry["headers"] == {"X-Custom": "kept"}
        assert len(entry["response_body"]) == 4000
        stored = webhook_debugger.get_webhook_log(db, entry["id"])
        assert stored is not None
        assert stored["status_code"] == 200

    def test_list_filters_orders_and_limits(self, db):
        for i in range(3):
            webhook_debugger.log_webhook(
                db, "ws1", "wh1", "outbound", "POST", f"https://example.com/{i}"
            )
        webhook_debugger.log_webhook(
            db, "ws1", "wh2", "inbound", "POST", "https://example.com/other"
        )
        webhook_debugger.log_webhook(
            db, "ws2", "wh3", "outbound", "POST", "https://example.com/elsewhere"
        )

        by_workspace = webhook_debugger.list_webhook_logs(db, "ws1")
        assert len(by_workspace) == 4
        assert all(row["workspace_id"] == "ws1" for row in by_workspace)

        by_webhook = webhook_debugger.list_webhook_logs(db, "ws1", webhook_id="wh1")
        assert len(by_webhook) == 3

        limited = webhook_debugger.list_webhook_logs(db, "ws1", limit=2)
        assert len(limited) == 2

    def test_get_missing_log_returns_none(self, db):
        assert webhook_debugger.get_webhook_log(db, "nope") is None


class _FakeResponse:
    status_code = 201
    text = "created"


class _FakeClient:
    """Stand-in for httpx.Client recording the request it was given."""

    calls: list = []

    def __init__(self, *args, **kwargs):
        pass

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def _record(self, method, url, headers=None, json=None):
        _FakeClient.calls.append(
            {"method": method, "url": url, "headers": headers, "json": json}
        )
        return _FakeResponse()

    def get(self, url, headers=None):
        return self._record("GET", url, headers)

    def post(self, url, headers=None, json=None):
        return self._record("POST", url, headers, json)

    def put(self, url, headers=None, json=None):
        return self._record("PUT", url, headers, json)

    def patch(self, url, headers=None, json=None):
        return self._record("PATCH", url, headers, json)

    def delete(self, url, headers=None):
        return self._record("DELETE", url, headers)


class TestTestWebhook:
    def test_private_url_blocked_without_sending(self, db, monkeypatch):
        def boom(*args, **kwargs):
            raise AssertionError("must not send to a private URL")

        monkeypatch.setattr(webhook_debugger.httpx, "Client", boom)
        entry = webhook_debugger.test_webhook(db, "ws1", "http://127.0.0.1/admin")
        assert entry["status_code"] is None
        assert "SSRF" in entry["error"]

    @pytest.mark.parametrize("method", ["GET", "POST", "PUT", "PATCH", "DELETE"])
    def test_methods_send_and_log(self, db, monkeypatch, method):
        _FakeClient.calls = []
        monkeypatch.setattr(webhook_debugger.httpx, "Client", _FakeClient)
        entry = webhook_debugger.test_webhook(
            db,
            "ws1",
            "https://example.com/hook",
            method=method,
            headers={"X-Test": "1"},
            body='{"hello": "world"}',
        )
        assert entry["status_code"] == 201
        assert entry["response_body"] == "created"
        assert entry["error"] is None
        assert _FakeClient.calls[0]["method"] == method
        if method in ("POST", "PUT", "PATCH"):
            assert _FakeClient.calls[0]["json"] == {"hello": "world"}
        # The attempt is persisted for the debugger UI.
        assert webhook_debugger.get_webhook_log(db, entry["id"]) is not None

    def test_non_json_body_does_not_crash(self, db, monkeypatch):
        _FakeClient.calls = []
        monkeypatch.setattr(webhook_debugger.httpx, "Client", _FakeClient)
        entry = webhook_debugger.test_webhook(
            db, "ws1", "https://example.com/hook", body="plain text"
        )
        assert entry["status_code"] == 201
        assert _FakeClient.calls[0]["json"] is None

    def test_network_error_is_logged_not_raised(self, db, monkeypatch):
        class ExplodingClient(_FakeClient):
            def post(self, url, headers=None, json=None):
                raise httpx.ConnectError("connection refused")

        monkeypatch.setattr(webhook_debugger.httpx, "Client", ExplodingClient)
        entry = webhook_debugger.test_webhook(db, "ws1", "https://example.com/hook")
        assert entry["status_code"] is None
        assert "connection refused" in entry["error"]


class TestRetryWebhook:
    def test_retry_resends_original(self, db, monkeypatch):
        _FakeClient.calls = []
        monkeypatch.setattr(webhook_debugger.httpx, "Client", _FakeClient)
        original = webhook_debugger.log_webhook(
            db,
            "ws1",
            "wh1",
            "outbound",
            "POST",
            "https://example.com/hook",
            headers={"X-Test": "1"},
            body='{"retry": true}',
            status_code=500,
        )
        entry = webhook_debugger.retry_webhook(db, original["id"])
        assert entry["status_code"] == 201
        assert _FakeClient.calls[0]["json"] == {"retry": True}

    def test_retry_missing_log_raises(self, db):
        from app.services.workspace_service import WorkspaceNotFoundError

        with pytest.raises(WorkspaceNotFoundError):
            webhook_debugger.retry_webhook(db, "missing")
