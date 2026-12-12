"""GraphQL auth, setup and demo mutation tests (GraphQL-only phase 1).

The resolvers call the same handlers as REST, so these tests pin the
transport behaviour: guest entry points, error codes, the 2FA
challenge as payload data, refresh rotation, logout revocation,
the setup gate allowlist, demo chat caps, and the auth rate-limit
bucket. Business rules themselves stay covered by the REST suites.
"""

import pyotp
import pytest
from httpx import AsyncClient

from app.core.config import settings
from app.core.db import FirestoreDB
from app.services import mcp_service
from tests.conftest import is_local_mode

PASSWORD = "Str0ng-pass!"


@pytest.fixture(autouse=True)
def _reset_demo_chat_buckets():
    from app.api import demo as demo_module

    demo_module._chat_hits.clear()
    yield
    demo_module._chat_hits.clear()


async def _gql(client: AsyncClient, query: str, variables=None, headers=None):
    resp = await client.post(
        "/graphql",
        json={"query": query, "variables": variables or {}},
        headers=headers or {},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def _error_code(body: dict) -> str:
    assert body.get("errors"), body
    return body["errors"][0]["extensions"]["code"]


SIGNUP = """
mutation Signup($email: String!, $password: String!) {
  localSignup(email: $email, password: $password) {
    accessToken refreshToken tokenType twoFactorRequired
    user { id email isSuperuser }
  }
}
"""

SIGNIN = """
mutation Signin($email: String!, $password: String!) {
  localSignin(email: $email, password: $password) {
    accessToken refreshToken twoFactorRequired challengeToken setupRequired
    user { id email }
  }
}
"""


async def _signup(client: AsyncClient, email="gql@example.com") -> dict:
    body = await _gql(client, SIGNUP, {"email": email, "password": PASSWORD})
    assert "errors" not in body, body
    return body["data"]["localSignup"]


class TestLocalAuth:
    async def test_guest_signup_and_signin(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        signup = await _signup(client)
        assert signup["accessToken"]
        assert signup["refreshToken"]
        assert signup["tokenType"] == "bearer"
        assert signup["twoFactorRequired"] is False
        assert signup["user"]["email"] == "gql@example.com"

        body = await _gql(
            client, SIGNIN, {"email": "gql@example.com", "password": PASSWORD}
        )
        assert "errors" not in body, body
        assert body["data"]["localSignin"]["accessToken"]
        assert body["data"]["localSignin"]["user"]["id"] == signup["user"]["id"]

    async def test_wrong_password_is_unauthenticated(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        await _signup(client)
        body = await _gql(
            client, SIGNIN, {"email": "gql@example.com", "password": "wrong-pass-1"}
        )
        assert _error_code(body) == "UNAUTHENTICATED"

    async def test_signin_works_with_guest_mode_off(
        self, client: AsyncClient, monkeypatch
    ):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        await _signup(client)
        monkeypatch.setattr(settings, "AGENTOS_GUEST_ENABLED", False)
        # The login page must still reach sign-in, exactly as REST.
        body = await _gql(
            client, SIGNIN, {"email": "gql@example.com", "password": PASSWORD}
        )
        assert "errors" not in body, body
        assert body["data"]["localSignin"]["accessToken"]
        # But a guest read is still refused before resolvers run.
        resp = await client.post("/graphql", json={"query": "{ viewer { id } }"})
        assert resp.status_code == 401, resp.text

    async def test_refresh_rotates_and_logout_revokes(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        signup = await _signup(client)
        refresh = """
        mutation Refresh($token: String!) {
          refreshSession(refreshToken: $token) { accessToken refreshToken user { id } }
        }
        """
        body = await _gql(client, refresh, {"token": signup["refreshToken"]})
        assert "errors" not in body, body
        rotated = body["data"]["refreshSession"]
        assert rotated["refreshToken"] != signup["refreshToken"]
        # Replaying the old refresh token fails: rotation revoked it.
        replay = await _gql(client, refresh, {"token": signup["refreshToken"]})
        assert _error_code(replay) == "UNAUTHENTICATED"

        headers = {"Authorization": f"Bearer {rotated['accessToken']}"}
        body = await _gql(client, "mutation { logout { success } }", headers=headers)
        assert body["data"]["logout"]["success"] is True
        after = await _gql(client, refresh, {"token": rotated["refreshToken"]})
        assert _error_code(after) == "UNAUTHENTICATED"

    async def test_logout_needs_signed_in_user(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode has no guest")
        body = await _gql(client, "mutation { logout { success } }")
        assert _error_code(body) == "UNAUTHENTICATED"

    async def test_auth_rate_limit_bucket_applies(
        self, client: AsyncClient, monkeypatch
    ):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        await _signup(client)
        # Signup already charged the bucket; start the count fresh.
        from app.core.rate_limit import reset_rate_limits

        reset_rate_limits()
        monkeypatch.setattr(settings, "RATE_LIMIT_AUTH_PER_MIN", 2)
        for _ in range(2):
            body = await _gql(
                client, SIGNIN, {"email": "gql@example.com", "password": "nope-nope"}
            )
            assert _error_code(body) == "UNAUTHENTICATED"
        body = await _gql(
            client, SIGNIN, {"email": "gql@example.com", "password": PASSWORD}
        )
        assert _error_code(body) == "RATE_LIMITED"


class TestFirebaseSignin:
    async def test_firebase_exchange_returns_user(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        body = await _gql(
            client,
            """
            mutation Firebase($token: String!) {
              firebaseSignin(idToken: $token) {
                accessToken twoFactorRequired user { email }
              }
            }
            """,
            {"token": "firebase.gql-firebase@example.com"},
        )
        assert "errors" not in body, body
        payload = body["data"]["firebaseSignin"]
        assert payload["user"]["email"] == "gql-firebase@example.com"
        assert payload["accessToken"] is None
        assert payload["twoFactorRequired"] is False

    async def test_bad_firebase_token_is_unauthenticated(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        body = await _gql(
            client,
            'mutation { firebaseSignin(idToken: "junk") { twoFactorRequired } }',
        )
        assert _error_code(body) == "UNAUTHENTICATED"


class TestTwoFactor:
    async def test_enrol_challenge_and_disable(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        signup = await _signup(client, "gql-2fa@example.com")
        headers = {"Authorization": f"Bearer {signup['accessToken']}"}

        body = await _gql(
            client,
            "mutation { twoFactorSetup { secret otpauthUrl qrSvgDataUri } }",
            headers=headers,
        )
        assert "errors" not in body, body
        setup = body["data"]["twoFactorSetup"]
        assert setup["secret"]
        assert setup["otpauthUrl"].startswith("otpauth://")
        code = pyotp.TOTP(setup["secret"]).now()

        body = await _gql(
            client,
            """
            mutation Verify($code: String!) {
              twoFactorVerifySetup(code: $code) { backupCodes accessToken }
            }
            """,
            {"code": code},
            headers=headers,
        )
        assert "errors" not in body, body
        assert len(body["data"]["twoFactorVerifySetup"]["backupCodes"]) == 10

        # Password alone now returns the challenge in the payload.
        body = await _gql(
            client, SIGNIN, {"email": "gql-2fa@example.com", "password": PASSWORD}
        )
        assert "errors" not in body, body
        challenge = body["data"]["localSignin"]
        assert challenge["twoFactorRequired"] is True
        assert challenge["setupRequired"] is False
        assert challenge["accessToken"] is None
        assert challenge["challengeToken"]

        bad = await _gql(
            client,
            """
            mutation Challenge($token: String!, $code: String!) {
              twoFactorChallenge(challengeToken: $token, code: $code) {
                accessToken
              }
            }
            """,
            {"token": challenge["challengeToken"], "code": "000000"},
        )
        assert _error_code(bad) == "UNAUTHENTICATED"

        body = await _gql(
            client,
            """
            mutation Challenge($token: String!, $code: String!) {
              twoFactorChallenge(challengeToken: $token, code: $code) {
                accessToken user { email }
              }
            }
            """,
            {
                "token": challenge["challengeToken"],
                "code": pyotp.TOTP(setup["secret"]).now(),
            },
        )
        assert "errors" not in body, body
        assert body["data"]["twoFactorChallenge"]["accessToken"]

        body = await _gql(
            client,
            "mutation { twoFactorRegenerateBackupCodes { backupCodes } }",
            headers=headers,
        )
        assert len(body["data"]["twoFactorRegenerateBackupCodes"]["backupCodes"]) == 10

        body = await _gql(
            client,
            """
            mutation Disable($code: String!) {
              twoFactorDisable(code: $code) { message }
            }
            """,
            {"code": pyotp.TOTP(setup["secret"]).now()},
            headers=headers,
        )
        assert "errors" not in body, body
        assert "off" in body["data"]["twoFactorDisable"]["message"]

    async def test_setup_without_session_or_challenge_is_refused(
        self, client: AsyncClient
    ):
        if is_local_mode():
            pytest.skip("local mode always has the local user")
        body = await _gql(client, "mutation { twoFactorSetup { secret } }")
        assert _error_code(body) == "UNAUTHENTICATED"


class TestCompleteSetup:
    async def test_setup_gate_allowlist(self, client: AsyncClient, monkeypatch, firestore_client):
        if is_local_mode():
            pytest.skip("local mode has no setup")
        from app import main as main_module

        monkeypatch.setenv("AGENTOS_SETUP_TOKEN", "setup-test-token")
        monkeypatch.setattr(settings, "AGENTOS_MODE", "server")
        monkeypatch.setattr(
            main_module, "make_db", lambda: FirestoreDB(client=firestore_client)
        )
        main_module._setup_gate_cache.update({"ts": 0.0, "required": False})
        try:
            # Everything except the two setup fields stays gated,
            # including auth entry points, matching REST pre-setup.
            for query in (
                "{ viewer { id } }",
                "{ setupStatus { setupRequired } viewer { id } }",
                "query { ...F } fragment F on Query { viewer { id } }",
                'mutation { localSignin(email: "a@b.co", password: "x") { tokenType } }',
            ):
                resp = await client.post("/graphql", json={"query": query})
                assert resp.status_code == 409, (query, resp.text)
                assert resp.json()["setup_required"] is True

            # setupStatus itself is allowed pre-setup.
            body = await _gql(
                client, "{ setupStatus { setupRequired setupAvailable } }"
            )
            assert "errors" not in body, body
            assert body["data"]["setupStatus"]["setupRequired"] is True

            # completeSetup with a wrong token is refused, gate stays.
            body = await _gql(
                client,
                """
                mutation Setup($input: CompleteSetupInput!) {
                  completeSetup(input: $input) { claimed message }
                }
                """,
                {
                    "input": {
                        "adminEmail": "admin@example.com",
                        "setupToken": "nope",
                    }
                },
            )
            assert _error_code(body) == "FORBIDDEN"

            body = await _gql(
                client,
                """
                mutation Setup($input: CompleteSetupInput!) {
                  completeSetup(input: $input) {
                    adminEmail mode claimed message lockedKeysSkipped
                  }
                }
                """,
                {
                    "input": {
                        "adminEmail": "admin@example.com",
                        "adminName": "Admin",
                        "mode": "server",
                        "setupToken": "setup-test-token",
                        "settings": {"registrationOpen": False},
                    }
                },
            )
            assert "errors" not in body, body
            payload = body["data"]["completeSetup"]
            assert payload["adminEmail"] == "admin@example.com"
            assert payload["mode"] == "server"
            assert payload["claimed"] is False

            # Gate lifts right after setup, no cache wait. Guest mode
            # is off in server mode, so viewer now 401s on auth, not
            # 409 on setup.
            resp = await client.post("/graphql", json={"query": "{ viewer { id } }"})
            assert resp.status_code == 401, resp.text

            # Setup is once-per-install.
            body = await _gql(
                client,
                """
                mutation Setup($input: CompleteSetupInput!) {
                  completeSetup(input: $input) { claimed }
                }
                """,
                {
                    "input": {
                        "adminEmail": "admin@example.com",
                        "setupToken": "setup-test-token",
                    }
                },
            )
            assert _error_code(body) == "FORBIDDEN"
        finally:
            main_module._setup_gate_cache.update({"ts": 0.0, "required": False})


class TestDemoMutations:
    async def test_seed_demo_needs_signed_in_user(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode always has the local user")
        body = await _gql(client, "mutation { seedDemo { id message } }")
        assert _error_code(body) == "UNAUTHENTICATED"

    async def test_seed_and_reset_demo(self, client: AsyncClient, auth_headers, second_user):
        body = await _gql(
            client, "mutation { seedDemo { id name slug message } }", headers=auth_headers
        )
        assert "errors" not in body, body
        assert body["data"]["seedDemo"]["id"]

        # Reset is superuser only.
        body = await _gql(
            client,
            "mutation { resetDemo { id } }",
            headers=second_user["auth_headers"],
        )
        assert _error_code(body) == "FORBIDDEN"

    async def test_demo_chat_guest(self, client: AsyncClient, auth_headers, monkeypatch):
        resp = await client.get("/api/v1/demo/workspace")
        assert resp.status_code == 200, resp.text
        agent = resp.json()["published_agents"][0]
        provider = agent["model_provider"]
        resp = await client.put(
            f"/api/v1/mcp/providers/{provider}",
            json={
                "provider": provider,
                "api_key": "test-key",
                "default_model": agent["model_name"],
            },
            headers=auth_headers,
        )
        assert resp.status_code == 200, resp.text

        async def _fake(api_key, messages, model, temperature, max_tokens, base_url=None, **kwargs):
            return {
                "choices": [
                    {
                        "message": {"role": "assistant", "content": "Mock LLM response"},
                        "finish_reason": "stop",
                    }
                ],
                "usage": {"prompt_tokens": 10, "completion_tokens": 5, "total_tokens": 15},
            }

        monkeypatch.setattr(mcp_service, "_call_openai_compatible", _fake)
        body = await _gql(
            client,
            """
            mutation Chat($agentId: ID!, $messages: [DemoChatMessageInput!]!) {
              demoChat(agentId: $agentId, messages: $messages) {
                id model provider choices costUsd
                usage { totalTokens }
                remainingMinute remainingHour
              }
            }
            """,
            {
                "agentId": agent["id"],
                "messages": [{"role": "user", "content": "Hello"}],
            },
        )
        assert "errors" not in body, body
        payload = body["data"]["demoChat"]
        assert payload["choices"][0]["message"]["content"] == "Mock LLM response"
        assert payload["remainingMinute"] == 4
        assert payload["remainingHour"] == 19


class TestApiKeyScopeParity:
    async def test_read_only_key_cannot_use_admin_surface(self, client: AsyncClient):
        if is_local_mode():
            pytest.skip("local mode has no accounts")
        # First local account is superuser; its read-only key must
        # still be capped, exactly as REST require_superuser caps it.
        signup = await _signup(client, "gql-admin@example.com")
        assert signup["user"]["isSuperuser"] is True
        headers = {"Authorization": f"Bearer {signup['accessToken']}"}
        body = await _gql(
            client,
            """
            mutation Key($input: ApiKeyCreateInput!) {
              createApiKey(input: $input) { fullKey }
            }
            """,
            {"input": {"name": "read-only", "scopes": ["read"]}},
            headers=headers,
        )
        assert "errors" not in body, body
        key_headers = {"X-API-Key": body["data"]["createApiKey"]["fullKey"]}

        body = await _gql(client, "{ adminSettings { mode } }", headers=key_headers)
        assert _error_code(body) == "FORBIDDEN"

        body = await _gql(
            client,
            'mutation { twoFactorDisable(code: "000000") { message } }',
            headers=key_headers,
        )
        assert _error_code(body) == "FORBIDDEN"
