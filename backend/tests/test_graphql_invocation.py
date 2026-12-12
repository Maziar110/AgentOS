"""GraphQL external invocation tests.

GraphQL is the surface outside clients use to invoke AgentOS
with an API key: runAgent, runOrchestrator, runTeam,
invokeMcpTool, plus the runs list and run polling query.
Internal frontend-backend REST is untouched. The fake gateway
pattern follows test_orchestrator_runs_api.py.
"""

import asyncio
import json
from datetime import datetime, timezone

import pytest
from httpx import AsyncClient

from app.core.db import FirestoreDB
from app.core.enums import AgentStatus, LLMProvider
from app.schemas.agent import AgentCreate
from app.schemas.mcp import ChatCompletionResponse
from app.services import agent_runtime, agent_service
from tests.conftest import is_local_mode
from tests.gateway_fake import record_ledger_row


def _raw_response(content="", tool_calls=None, prompt=10, completion=5, cost=0.0001):
    return {
        "provider": "groq",
        "model": "llama-3.3-70b-versatile",
        "message": {"role": "assistant", "content": content, "tool_calls": tool_calls or []},
        "usage": {"prompt_tokens": prompt, "completion_tokens": completion, "total_tokens": prompt + completion},
        "cost_usd": cost,
    }


def _plain_response(content, prompt=10, completion=5, cost=0.0001):
    return ChatCompletionResponse(
        id="chatcmpl-fake",
        model="llama-3.3-70b-versatile",
        provider=LLMProvider.GROQ,
        choices=[{"index": 0, "message": {"role": "assistant", "content": content}, "finish_reason": "stop"}],
        usage={"prompt_tokens": prompt, "completion_tokens": completion, "total_tokens": prompt + completion},
        cost_usd=cost,
        created=datetime.now(timezone.utc),
    )


def _delegate(tool_name, task):
    return {
        "id": f"call-{tool_name}", "type": "function",
        "function": {"name": tool_name, "arguments": json.dumps({"task": task})},
    }


@pytest.fixture
async def setup(client: AsyncClient, auth_headers: dict, db_session: FirestoreDB, test_user: dict):
    from app.schemas.workspace import WorkspaceCreate
    from app.services import workspace_service

    ws = await workspace_service.create_workspace(
        db_session,
        WorkspaceCreate(name="Invocation WS", description="graphql invocation tests"),
        owner=test_user,
    )

    async def make_agent(name, prompt):
        agent = await agent_service.create_agent(
            db_session,
            ws["id"],
            AgentCreate(
                name=name,
                description=f"test agent {name}",
                system_prompt=prompt,
                model_provider="groq",
                model_name="llama-3.3-70b-versatile",
                temperature=0.2,
                max_tokens=256,
            ),
        )
        agent["status"] = AgentStatus.ACTIVE.value
        db_session.set(agent_service.AGENTS, agent["id"], agent)
        return agent

    supervisor = await make_agent("Coordinator", "You coordinate the team.")
    researcher = await make_agent("Researcher", "You research topics.")
    writer = await make_agent("Writer", "You write short briefs.")
    return {"ws": ws, "supervisor": supervisor, "researcher": researcher, "writer": writer}


def _install_gateway(monkeypatch, raw_script, plain_script):
    raw_calls = {"n": 0}
    plain_calls = {"n": 0}

    async def fake_raw(db, request, **kwargs):
        raw_calls["n"] += 1
        assert raw_calls["n"] <= len(raw_script), f"unexpected raw call {raw_calls['n']}"
        resp = raw_script[raw_calls["n"] - 1]
        record_ledger_row(db, request, resp, kwargs)
        return resp

    async def fake_plain(db, request, **kwargs):
        plain_calls["n"] += 1
        assert plain_calls["n"] <= len(plain_script), f"unexpected plain call {plain_calls['n']}"
        resp = plain_script[plain_calls["n"] - 1]
        record_ledger_row(db, request, resp, kwargs)
        return resp

    monkeypatch.setattr(agent_runtime.mcp_service, "route_chat_completion_raw", fake_raw)
    monkeypatch.setattr(agent_runtime.mcp_service, "route_chat_completion", fake_plain)


async def _gql(client, query, headers=None, variables=None):
    body = {"query": query}
    if variables is not None:
        body["variables"] = variables
    resp = await client.post("/graphql", json=body, headers=headers or {})
    assert resp.status_code == 200, resp.text
    return resp.json()


async def _api_key_headers(client, auth_headers, scopes):
    resp = await client.post(
        "/api/v1/api-keys/",
        json={"name": "Invocation Key", "scopes": scopes},
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    return {"X-API-Key": resp.json()["full_key"]}


async def _create_orchestrator(client, auth_headers, setup):
    resp = await client.post(
        f"/api/v1/workspaces/{setup['ws']['id']}/orchestrators",
        json={
            "name": "Fusion Flow",
            "strategy": "sequential",
            "members": [
                {"agent_id": setup["researcher"]["id"], "role": "researcher"},
                {"agent_id": setup["writer"]["id"], "role": "writer"},
            ],
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


async def _create_team(client, auth_headers, setup):
    resp = await client.post(
        f"/api/v1/workspaces/{setup['ws']['id']}/teams",
        json={
            "name": "Brief Team",
            "supervisor_agent_id": setup["supervisor"]["id"],
            "members": [
                {"agent_id": setup["researcher"]["id"], "role": "researcher"},
                {"agent_id": setup["writer"]["id"], "role": "writer"},
            ],
        },
        headers=auth_headers,
    )
    assert resp.status_code == 201, resp.text
    return resp.json()


class TestRunAgent:
    async def test_sync_with_api_key(self, client, auth_headers, setup, monkeypatch):
        _install_gateway(monkeypatch, raw_script=[_raw_response(content="Hello from the agent.")], plain_script=[_plain_response("Hello from the agent.")])
        headers = await _api_key_headers(client, auth_headers, ["read", "write"])
        body = await _gql(
            client,
            """mutation($ws: ID!, $agent: ID!) {
              runAgent(workspaceId: $ws, agentId: $agent, input: "Say hello") {
                runId status output usage provider model
              }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "agent": setup["researcher"]["id"]},
        )
        assert "errors" not in body, body
        run = body["data"]["runAgent"]
        assert run["status"] == "completed", run
        assert run["output"] == "Hello from the agent."
        assert run["usage"]["total_tokens"] == 15

        # Polling query and global runs list see the same run.
        body = await _gql(
            client,
            """query($ws: ID!, $id: ID!) {
              run(workspaceId: $ws, id: $id) {
                id status totalTokens costUsd triggerSource
              }
              runs(workspaceId: $ws, first: 10) {
                totalCount edges { node { id status } }
              }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "id": run["runId"]},
        )
        assert "errors" not in body, body
        assert body["data"]["run"]["status"] == "COMPLETED"
        assert body["data"]["run"]["totalTokens"] == 15
        assert body["data"]["run"]["triggerSource"] == "api"
        assert body["data"]["runs"]["totalCount"] >= 1

    async def test_background_then_poll(self, client, auth_headers, setup, monkeypatch):
        _install_gateway(monkeypatch, raw_script=[_raw_response(content="Background done.")], plain_script=[_plain_response("Background done.")])
        headers = await _api_key_headers(client, auth_headers, ["read", "write"])
        body = await _gql(
            client,
            """mutation($ws: ID!, $agent: ID!) {
              runAgent(workspaceId: $ws, agentId: $agent, input: "Later", mode: "background") {
                runId status
              }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "agent": setup["researcher"]["id"]},
        )
        assert "errors" not in body, body
        run_id = body["data"]["runAgent"]["runId"]
        assert body["data"]["runAgent"]["status"] == "pending"
        deadline = asyncio.get_event_loop().time() + 10
        status = None
        while asyncio.get_event_loop().time() < deadline:
            body = await _gql(
                client,
                """query($ws: ID!, $id: ID!) {
                  run(workspaceId: $ws, id: $id) { status output }
                }""",
                headers,
                {"ws": setup["ws"]["id"], "id": run_id},
            )
            status = body["data"]["run"]["status"]
            if status in ("COMPLETED", "FAILED", "CANCELLED"):
                break
            await asyncio.sleep(0.05)
        assert status == "COMPLETED", body
        assert body["data"]["run"]["output"] == "Background done."

    async def test_read_only_key_is_forbidden(self, client, auth_headers, setup, monkeypatch):
        _install_gateway(monkeypatch, raw_script=[], plain_script=[])
        headers = await _api_key_headers(client, auth_headers, ["read"])
        body = await _gql(
            client,
            """mutation($ws: ID!, $agent: ID!) {
              runAgent(workspaceId: $ws, agentId: $agent, input: "Say hello") { runId }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "agent": setup["researcher"]["id"]},
        )
        assert body["errors"][0]["extensions"]["code"] == "FORBIDDEN", body

    async def test_stream_mode_is_bad_input(self, client, auth_headers, setup):
        body = await _gql(
            client,
            """mutation($ws: ID!, $agent: ID!) {
              runAgent(workspaceId: $ws, agentId: $agent, input: "Hi", mode: "stream") { runId }
            }""",
            auth_headers,
            {"ws": setup["ws"]["id"], "agent": setup["researcher"]["id"]},
        )
        assert body["errors"][0]["extensions"]["code"] == "BAD_USER_INPUT", body
        assert "poll" in body["errors"][0]["message"]

    @pytest.mark.skipif(is_local_mode(), reason="local mode has no guests")
    async def test_guest_is_unauthenticated(self, client, setup):
        body = await _gql(
            client,
            """mutation($ws: ID!, $agent: ID!) {
              runAgent(workspaceId: $ws, agentId: $agent, input: "Hi") { runId }
            }""",
            {},
            {"ws": setup["ws"]["id"], "agent": setup["researcher"]["id"]},
        )
        assert body["errors"][0]["extensions"]["code"] == "UNAUTHENTICATED", body


class TestRunOrchestratorAndTeam:
    async def test_run_orchestrator_sync_with_api_key(self, client, auth_headers, setup, monkeypatch):
        orch = await _create_orchestrator(client, auth_headers, setup)
        _install_gateway(
            monkeypatch,
            raw_script=[],
            plain_script=[_plain_response("Fusion facts."), _plain_response("Draft done.")],
        )
        headers = await _api_key_headers(client, auth_headers, ["read", "write"])
        body = await _gql(
            client,
            """mutation($ws: ID!, $orch: ID!) {
              runOrchestrator(workspaceId: $ws, orchestratorId: $orch, input: "Research then write.") {
                runId status output childRuns usage totalUsage
              }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "orch": orch["id"]},
        )
        assert "errors" not in body, body
        run = body["data"]["runOrchestrator"]
        assert run["status"] == "completed", run
        assert run["output"] == "Draft done."
        assert len(run["childRuns"]) == 2

    async def test_run_team_sync_with_api_key(self, client, auth_headers, setup, monkeypatch):
        team = await _create_team(client, auth_headers, setup)
        _install_gateway(
            monkeypatch,
            raw_script=[
                _raw_response(tool_calls=[_delegate("delegate_to_researcher", "Research fusion")]),
                _raw_response(tool_calls=[_delegate("delegate_to_writer", "Write a brief")]),
                _raw_response(content="Fusion brief done."),
            ],
            plain_script=[_plain_response("Fusion facts."), _plain_response("Draft done.")],
        )
        headers = await _api_key_headers(client, auth_headers, ["read", "write"])
        body = await _gql(
            client,
            """mutation($ws: ID!, $team: ID!) {
              runTeam(workspaceId: $ws, teamId: $team, input: "Research then write.") {
                runId status output childRuns
              }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "team": team["id"]},
        )
        assert "errors" not in body, body
        run = body["data"]["runTeam"]
        assert run["status"] == "completed", run
        assert run["output"] == "Fusion brief done."
        assert len(run["childRuns"]) == 2

    async def test_run_orchestrator_background_then_poll(self, client, auth_headers, setup, monkeypatch):
        orch = await _create_orchestrator(client, auth_headers, setup)
        _install_gateway(
            monkeypatch,
            raw_script=[],
            plain_script=[_plain_response("Fusion facts."), _plain_response("Draft done.")],
        )
        headers = await _api_key_headers(client, auth_headers, ["read", "write"])
        body = await _gql(
            client,
            """mutation($ws: ID!, $orch: ID!) {
              runOrchestrator(workspaceId: $ws, orchestratorId: $orch, input: "Go", mode: "background") {
                runId status
              }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "orch": orch["id"]},
        )
        assert "errors" not in body, body
        run_id = body["data"]["runOrchestrator"]["runId"]
        assert body["data"]["runOrchestrator"]["status"] == "pending"
        deadline = asyncio.get_event_loop().time() + 10
        status = None
        while asyncio.get_event_loop().time() < deadline:
            body = await _gql(
                client,
                """query($ws: ID!, $id: ID!) {
                  run(workspaceId: $ws, id: $id) { status output totalTokens }
                }""",
                headers,
                {"ws": setup["ws"]["id"], "id": run_id},
            )
            status = body["data"]["run"]["status"]
            if status in ("COMPLETED", "FAILED", "CANCELLED"):
                break
            await asyncio.sleep(0.05)
        assert status == "COMPLETED", body
        assert body["data"]["run"]["output"] == "Draft done."


class TestInvokeMcpTool:
    async def _make_server(self, db_session, workspace_id, name="Echo MCP"):
        from app.services import custom_mcp_service

        row = {
            "id": f"server-{name.replace(' ', '-').lower()}",
            "workspace_id": workspace_id,
            "name": name,
            "transport": "streamable-http",
            "url": "http://127.0.0.1:9/mcp",
            "enabled": True,
            "tools": [{"name": "echo", "description": "Echo back"}],
        }
        db_session.set(custom_mcp_service.CUSTOM_MCP_SERVERS, row["id"], row)
        return row

    async def test_invoke_with_api_key(self, client, auth_headers, setup, db_session, monkeypatch):
        from app.services import custom_mcp_service

        server = await self._make_server(db_session, setup["ws"]["id"])
        seen = {}

        async def fake_call(db, workspace_id, server_id, tool_name, args):
            seen.update(workspace_id=workspace_id, server_id=server_id, tool_name=tool_name, args=args)
            return {"ok": True, "data": {"content": [{"type": "text", "text": args.get("text", "")}]}}

        monkeypatch.setattr(custom_mcp_service, "call_custom_mcp_tool", fake_call)
        headers = await _api_key_headers(client, auth_headers, ["read", "write"])
        body = await _gql(
            client,
            """mutation($ws: ID!, $server: ID!) {
              invokeMcpTool(workspaceId: $ws, serverId: $server, toolName: "echo", args: {text: "hi"}) {
                ok data error
              }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "server": server["id"]},
        )
        assert "errors" not in body, body
        payload = body["data"]["invokeMcpTool"]
        assert payload["ok"] is True
        assert payload["data"]["content"][0]["text"] == "hi"
        assert seen["workspace_id"] == setup["ws"]["id"]
        assert seen["tool_name"] == "echo"

    async def test_server_in_other_workspace_is_not_found(self, client, auth_headers, setup, db_session, monkeypatch):
        from app.services import custom_mcp_service

        server = await self._make_server(db_session, "some-other-workspace")
        called = {"n": 0}

        async def fake_call(*args, **kwargs):
            called["n"] += 1
            return {"ok": True, "data": {}}

        monkeypatch.setattr(custom_mcp_service, "call_custom_mcp_tool", fake_call)
        body = await _gql(
            client,
            """mutation($ws: ID!, $server: ID!) {
              invokeMcpTool(workspaceId: $ws, serverId: $server, toolName: "echo") { ok }
            }""",
            auth_headers,
            {"ws": setup["ws"]["id"], "server": server["id"]},
        )
        assert body["errors"][0]["extensions"]["code"] == "NOT_FOUND", body
        assert called["n"] == 0

    async def test_read_only_key_is_forbidden(self, client, auth_headers, setup, db_session):
        server = await self._make_server(db_session, setup["ws"]["id"])
        headers = await _api_key_headers(client, auth_headers, ["read"])
        body = await _gql(
            client,
            """mutation($ws: ID!, $server: ID!) {
              invokeMcpTool(workspaceId: $ws, serverId: $server, toolName: "echo") { ok }
            }""",
            headers,
            {"ws": setup["ws"]["id"], "server": server["id"]},
        )
        assert body["errors"][0]["extensions"]["code"] == "FORBIDDEN", body


class TestIntrospection:
    @pytest.mark.skipif(is_local_mode(), reason="local mode has no guests")
    async def test_guest_introspection_blocked(self, client):
        body = await _gql(client, "{ __schema { types { name } } }", {})
        assert body.get("data") is None
        assert body.get("errors"), body

    async def test_api_key_introspection_allowed(self, client, auth_headers):
        headers = await _api_key_headers(client, auth_headers, ["read"])
        body = await _gql(
            client,
            '{ __type(name: "Mutation") { fields { name } } }',
            headers,
        )
        assert "errors" not in body, body
        names = {f["name"] for f in body["data"]["__type"]["fields"]}
        assert {"runAgent", "runOrchestrator", "runTeam", "invokeMcpTool"} <= names
