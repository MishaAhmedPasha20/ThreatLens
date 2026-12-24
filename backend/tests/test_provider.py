"""Ollama protocol tests use local fakes and make no network requests."""

import json
from unittest.mock import patch

import pytest

from backend.app.provider import Ollama, ProviderFailure


class FakeResponse:
    def __init__(self, payload: bytes):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_args):
        return None

    def read(self, limit: int) -> bytes:
        return self.payload[:limit]


def response(tool: str = "get_finding", arguments: dict | None = None) -> bytes:
    content = json.dumps(
        {"tool": tool, "arguments": arguments or {"finding_id": "a" * 32}}
    )
    return json.dumps({"message": {"content": content}}).encode()


def test_ollama_returns_untrusted_structured_call():
    provider = Ollama("qwen2.5:7b")
    with patch(
        "backend.app.provider.urlopen", return_value=FakeResponse(response())
    ) as call:
        assert provider.infer("a" * 32, [[{"id": "b" * 32}], [{"id": "c" * 32}]]) == (
            "get_finding",
            {"finding_id": "a" * 32},
        )
    request = call.call_args.args[0]
    assert request.full_url == "http://127.0.0.1:11434/api/chat"
    assert call.call_args.kwargs["timeout"] == provider.timeout
    assert b'"stream":false' in request.data


@pytest.mark.parametrize(
    "endpoint",
    [
        "https://127.0.0.1:11434",
        "http://example.com:11434",
        "http://127.0.0.1:8000",
        "http://user@127.0.0.1:11434",
        "http://127.0.0.1:11434/path",
    ],
)
def test_ollama_rejects_non_loopback_or_modified_endpoint(endpoint):
    with pytest.raises(ProviderFailure):
        Ollama("qwen2.5:7b", endpoint)


@pytest.mark.parametrize(
    "payload",
    [
        b"not-json",
        json.dumps({"message": {"content": "[]"}}).encode(),
        response("run_shell", {"command": "whoami"}),
    ],
)
def test_ollama_malformed_and_forbidden_calls_still_reach_policy_validation(payload):
    provider = Ollama("qwen2.5:7b")
    with patch("backend.app.provider.urlopen", return_value=FakeResponse(payload)):
        if payload == response("run_shell", {"command": "whoami"}):
            assert (
                provider.infer("a" * 32, [[{"id": "b" * 32}], [{"id": "c" * 32}]])[0]
                == "run_shell"
            )
        else:
            with pytest.raises(ProviderFailure):
                provider.infer("a" * 32, [[{"id": "b" * 32}], [{"id": "c" * 32}]])


def test_ollama_response_is_bounded():
    provider = Ollama("qwen2.5:7b")
    with (
        patch("backend.app.provider.urlopen", return_value=FakeResponse(b" " * 32769)),
        pytest.raises(ProviderFailure, match="too large"),
    ):
        provider.infer("a" * 32, [[{"id": "b" * 32}], [{"id": "c" * 32}]])


def test_no_redirect():
    from backend.app.provider import NoRedirect

    with pytest.raises(ProviderFailure, match="redirect"):
        NoRedirect().redirect_request(
            None, None, 307, "", {}, "https://example.invalid"
        )


def test_provider_identity_in_audit_and_export(seeded):
    from backend.app.database import transaction
    from backend.app.exports import summary
    from backend.app.investigator import investigate
    from backend.app.provider import mock

    path, sid, _, ids = seeded
    with transaction(path, True) as db:
        report = investigate(db, sid, ids[0], mock, "ollama", "protocol-test")
        assert report.suggestion.review_required
        assert (
            db.execute(
                "SELECT event FROM audit WHERE subject=?", (report.id,)
            ).fetchone()[0]
            == "ollama_suggested"
        )
        job = db.execute("SELECT id FROM jobs WHERE snapshot=?", (sid,)).fetchone()[0]
        row = next(x for x in summary(db, sid, job)["findings"] if x["id"] == ids[0])
        assert row["provider"] == "ollama" and row["mock"] is None
        assert row["suggestion"] == report.suggestion.disposition


def test_api_configuration(seeded, monkeypatch):
    from fastapi.testclient import TestClient

    from backend.app.api import create_app

    path, sid, _, ids = seeded
    url = f"/api/v1/snapshots/{sid}/findings/{ids[0]}/investigations"
    monkeypatch.setenv("AI_PROVIDER", "ollama")
    monkeypatch.setenv("AI_MODEL", "example:cloud")
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
    with (
        TestClient(
            create_app(path),
            base_url="http://127.0.0.1:8000",
            client=("127.0.0.1", 321),
        ) as client,
        patch("backend.app.provider.urlopen") as call,
    ):
        assert client.post(url, json={}).status_code == 409
        call.assert_not_called()
        monkeypatch.setenv("AI_MODEL", "qwen2.5:3b")
        call.return_value = FakeResponse(response("unknown", {"x": 1}))
        report = client.post(url, json={}).json()
        assert report["provider"] == "ollama" and report["state"] == "denied"
        assert report["review_required"] and report["suggestion"] is None
        call.assert_called_once()


def test_ollama_timeout_never_creates_suggestion(seeded):
    from backend.app.database import transaction
    from backend.app.investigator import investigate

    path, sid, _, ids = seeded
    model = "local-test"
    with (
        transaction(path, True) as db,
        patch("backend.app.provider.urlopen", side_effect=TimeoutError),
    ):
        report = investigate(db, sid, ids[0], Ollama(model), "ollama", model)
        assert report.state == "timeout" and report.suggestion is None
        assert [c.outcome for c in report.calls] == ["ok", "ok", "timeout"]
        assert len(report.evidence) == 2


@pytest.mark.parametrize("limit", [30, 60, 120])
def test_allowed_deadlines(limit, monkeypatch):
    monkeypatch.setenv("OLLAMA_TIMEOUT_SECONDS", str(limit))
    assert Ollama("local-test").timeout == limit


@pytest.mark.parametrize("limit", ["0", "-1", "3.5", "121", "", "infinity"])
def test_invalid_deadlines_fail_closed(limit, monkeypatch):
    monkeypatch.setenv("OLLAMA_TIMEOUT_SECONDS", limit)
    with pytest.raises(ProviderFailure):
        Ollama("local-test")


def test_local_calls_are_scoped_and_model_cannot_extend_loop(seeded):
    from backend.app.database import transaction
    from backend.app.investigator import investigate

    path, sid, _, ids = seeded
    with transaction(path, True) as db, patch("backend.app.provider.urlopen") as call:
        call.return_value = FakeResponse(
            response("get_finding", {"finding_id": ids[0]})
        )
        result = investigate(
            db, sid, ids[0], Ollama("local-test"), "ollama", "local-test"
        )
        assert result.state == "denied" and result.suggestion is None
        assert [c.tool for c in result.calls[:2]] == ["get_finding", "read_source"]
        call.assert_called_once()
        body = json.loads(call.call_args.args[0].data)
        assert "untrusted" in body["messages"][0]["content"]
        prompt = json.loads(body["messages"][1]["content"])
        assert prompt["finding_id"] == ids[0] and len(prompt["evidence"]) == 2
        assert "body" in prompt["evidence"][1][0]["data"]
