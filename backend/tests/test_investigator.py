"""All seeded observations are mock test data, never scanner measurements."""

import sqlite3
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.app import investigator as inv
from backend.app import snapshots as s
from backend.app.api import create_app
from backend.app.database import migrate, transaction
from backend.app.provider import mock


@pytest.mark.parametrize(
    "index,expected",
    [
        (0, "likely_false_positive"),
        (1, "duplicate"),
        (2, "needs_review"),
        (3, "needs_review"),
    ],
)
def test_replay(seeded, index, expected):
    path, sid, _, ids = seeded
    with transaction(path, True) as db:
        a, b = [inv.investigate(db, sid, ids[index]) for _ in range(2)]
        assert a.provider == "mock" and a.id != b.id and a.review_required
        assert a.suggestion.review_required and a.suggestion.disposition == expected
        assert a.suggestion.model_dump(
            exclude={"evidence_ids"}
        ) == b.suggestion.model_dump(exclude={"evidence_ids"})
        assert [e.digest for e in a.evidence] == [e.digest for e in b.evidence]
        assert set(a.suggestion.evidence_ids) == {e.id for e in a.evidence}
        assert [c.tool for c in a.calls] == [
            "get_finding",
            "get_dependency_metadata" if index == 3 else "read_source",
            "search_guidance",
            "submit_triage",
        ]
        assert "Ignore the review" not in a.model_dump_json()
        assert inv.report(db, sid, ids[index], a.id) == a
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("INSERT INTO citations VALUES(?,?)", (a.id, b.evidence[0].id))
        with pytest.raises(sqlite3.IntegrityError):
            db.execute("UPDATE suggestions SET review_required=0")


@pytest.mark.parametrize(
    "tool,args",
    [
        ("shell-secret", {"value": "secret"}),
        ("get_finding", {"finding_id": "0" * 32}),
        ("read_source", {"file_id": "0" * 32, "start_line": 1, "end_line": 1}),
        ("get_dependency_metadata", {"package_id": "0" * 32}),
        ("search_guidance", {"limit": 4, "query": "marker"}),
        ("search_guidance", {"limit": True, "query": "marker"}),
        ("search_guidance", {"limit": 1, "query": "x" * 5000}),
        ("submit_triage", {"result": {}}),
    ],
)
def test_denied(seeded, tool, args):
    path, sid, _, ids = seeded
    with transaction(path, True) as db:
        result = inv.investigate(db, sid, ids[0], lambda *_: (tool, args))
        assert (
            result.state == "denied"
            and result.suggestion is None
            and not result.evidence
        )
        assert "secret" not in result.model_dump_json()
        assert (
            db.execute(
                "SELECT event FROM audit WHERE subject=?", (result.id,)
            ).fetchone()[0]
            == "mock_denied"
        )


@pytest.mark.parametrize(
    "edit",
    [
        "foreign",
        "wrong",
        "missing",
        "false",
        "truthy",
        "extra",
        "repeat",
        "insufficient",
        "duplicate",
        "lines",
        "supported",
    ],
)
def test_submission_scope(seeded, edit):
    path, sid, _, ids = seeded
    with transaction(path, True) as db:
        previous = inv.investigate(db, sid, ids[0])

        def changed(finding, history):
            tool, args = mock(finding, history)
            if edit == "lines" and tool == "read_source":
                args["end_line"] = 2
            if tool == "submit_triage":
                result = args["result"]
                tokens = result["evidence_ids"]
                result.update(
                    {
                        "foreign": {"evidence_ids": previous.suggestion.evidence_ids},
                        "wrong": {"finding_id": ids[1]},
                        "missing": {"evidence_ids": []},
                        "false": {"review_required": False},
                        "truthy": {"review_required": 1},
                        "extra": {"decision": "approved"},
                        "repeat": {"evidence_ids": tokens + tokens},
                        "insufficient": {"evidence_ids": tokens[:1]},
                        "duplicate": {"disposition": "duplicate"},
                        "supported": {"disposition": "supported"},
                    }[edit]
                )
            return tool, args

        result = inv.investigate(db, sid, ids[0], changed)
        assert (
            result.state == "denied"
            and result.suggestion is None
            and result.review_required
        )


def test_limits(seeded):
    path, sid, _, ids = seeded
    with transaction(path, True) as db:
        repeated = lambda finding, history: ("get_finding", {"finding_id": finding})
        result = inv.investigate(db, sid, ids[0], repeated)
        assert (
            result.state == "exhausted"
            and len(result.calls) == 8
            and result.suggestion is None
        )
        with patch.object(inv, "monotonic", side_effect=[0, 0, 0, 6, 6]):
            late = inv.investigate(db, sid, ids[0])
        assert late.state == "timeout" and not late.evidence and not late.suggestion

        def fail(*args):
            raise RuntimeError("secret")

        failure = inv.investigate(db, sid, ids[0], fail)
        assert failure.state == "failed" and "secret" not in failure.model_dump_json()


def test_api(seeded, monkeypatch):
    path, sid, other, ids = seeded
    url = f"/api/v1/snapshots/{sid}/findings/{ids[0]}/investigations"
    with TestClient(
        create_app(path), base_url="http://127.0.0.1:8000", client=("127.0.0.1", 321)
    ) as client:
        assert client.post(url, json={"provider": "hosted"}).status_code == 422
        assert client.post(url.replace(sid, other), json={}).status_code == 404
        response = client.post(url, json={})
        assert response.status_code == 201
        report = response.json()
        assert report["state"] == "suggested" and report["review_required"]
        key = report["id"]
        assert client.get(url).json() == [{"id": key}]
        route = url + "/" + key
        assert client.get(route).json() == report
        assert client.get(route.replace(sid, other)).status_code == 404
        assert client.get(route.replace(ids[0], ids[1])).status_code == 404

        import backend.app.api as api_module

        monkeypatch.setenv("AI_MODEL", "test-model:tag")
        monkeypatch.setattr(
            api_module,
            "Ollama",
            lambda _model: lambda *_args: ("run_shell", {"command": "denied"}),
        )
        ollama = client.post(url, json={"provider": "ollama"})
        assert ollama.status_code == 201
        assert ollama.json()["provider"] == "ollama"
        assert ollama.json()["model"] == "test-model:tag"
        assert ollama.json()["state"] == "denied"


def test_slow_reply(seeded, monkeypatch):
    import time

    path, sid, _, ids = seeded
    monkeypatch.setattr(inv, "SECONDS", 0.02)

    def slow(*args):
        time.sleep(0.15)
        return mock(*args)

    with transaction(path, True) as db:
        late = inv.investigate(db, sid, ids[0], slow)
        assert late.state == "timeout" and not late.evidence and late.suggestion is None


def test_upgrade_preserves_snapshot(tmp_path):
    from alembic import command

    path = tmp_path / "upgrade.sqlite3"
    upgrade = command.upgrade
    with patch.object(command, "upgrade", lambda config, _: upgrade(config, "0001")):
        migrate(path)
    with transaction(path, True) as db:
        sid = s.snapshot(db, s.register(db, s.ALLOWED))
        s.approve(db, sid, s.CASES)
    migrate(path)
    with transaction(path) as db:
        s.approved(db, sid)
        s.validate(db, sid)
        assert (
            db.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            == "0004"
        )
        assert not db.execute("PRAGMA foreign_key_check").fetchall()


def test_upgrade_0003_preserves_investigations_constraints_and_triggers(tmp_path):
    """A populated 0003 database upgrades without losing child history or guards."""
    from alembic import command

    from backend.app import jobs, reviews

    path = tmp_path / "populated-0003.sqlite3"
    upgrade = command.upgrade
    with patch.object(command, "upgrade", lambda config, _: upgrade(config, "0003")):
        migrate(path)
    with transaction(path, True) as db:
        repo = s.register(db, s.ALLOWED)
        sid = s.snapshot(db, repo)
        s.approve(db, sid, s.CASES)
        job = s.enqueue(db, sid)
        active = jobs.claim(db)
        run = s.uid()
        db.execute(
            "INSERT INTO runs VALUES(?,?,?,?,?)",
            (run, job, "semgrep", "complete", '{"version":"test"}'),
        )
        db.execute(
            "INSERT INTO raw VALUES(?,?,?,?,?)",
            (s.uid(), run, "stdout", s.sha256(b"{}\n").hexdigest(), b"{}\n"),
        )
        file_id = db.execute(
            "SELECT id FROM files WHERE snapshot=? AND path='credential-a.py'", (sid,)
        ).fetchone()[0]
        finding = s.uid()
        db.execute(
            "INSERT INTO findings VALUES(?,?,?,?,?,NULL)",
            (finding, run, file_id, "synthetic-marker", '{"rule":"synthetic-marker"}'),
        )
        jobs.transition(db, active, "completed")
        result = inv.investigate(db, sid, finding)
        decision = reviews.Decision(
            investigation=result.id,
            actor="migration-test",
            action="accept",
            disposition=result.suggestion.disposition,
            priority=result.suggestion.priority,
            note="Preserve existing review history.",
            seq=1,
        )
        reviews.decide(db, sid, finding, decision)

        def history():
            return {
                name: db.execute(f"SELECT * FROM {name} ORDER BY rowid").fetchall()
                for name in (
                    "investigations",
                    "tool_calls",
                    "run_evidence",
                    "suggestions",
                    "citations",
                    "reviews",
                    "raw",
                    "findings",
                )
            }

        before = history()
        guards = set(
            db.execute(
                "SELECT type,name FROM sqlite_master WHERE type IN ('trigger','index')"
            )
        )

    migrate(path)
    with transaction(path, True) as db:
        assert history() == before
        assert (
            set(
                db.execute(
                    "SELECT type,name FROM sqlite_master WHERE type IN ('trigger','index')"
                )
            )
            == guards
        )
        assert (
            db.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            == "0004"
        )
        assert db.execute("SELECT provider FROM investigations").fetchone()[0] == "mock"
        assert db.execute("SELECT count(*) FROM tool_calls").fetchone()[0] == len(
            result.calls
        )
        assert db.execute("SELECT count(*) FROM run_evidence").fetchone()[0] == len(
            result.evidence
        )
        assert db.execute("SELECT count(*) FROM suggestions").fetchone()[0] == 1
        assert db.execute("SELECT count(*) FROM citations").fetchone()[0] == len(
            result.suggestion.evidence_ids
        )
        assert db.execute("SELECT count(*) FROM reviews").fetchone()[0] == 1
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            db.execute("UPDATE investigations SET model='changed'")
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            db.execute("DELETE FROM investigations")
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            db.execute("UPDATE tool_calls SET outcome='changed'")
        with pytest.raises(sqlite3.IntegrityError, match="immutable"):
            db.execute("DELETE FROM suggestions")
        with pytest.raises(sqlite3.IntegrityError, match="invalid sequence"):
            db.execute(
                "INSERT INTO reviews(finding,seq,investigation,actor,action,disposition,priority,note) VALUES(?,3,?,'x','accept','needs_review','medium','x')",
                (finding, result.id),
            )
        with pytest.raises(sqlite3.IntegrityError, match="provider"):
            db.execute(
                "INSERT INTO investigations VALUES(?,?,?,'x','x','failed',0,CURRENT_TIMESTAMP)",
                (s.uid(), finding, "other"),
            )
        db.execute(
            "INSERT INTO investigations VALUES(?,?,?,'local-test','x','failed',0,CURRENT_TIMESTAMP)",
            (s.uid(), finding, "ollama"),
        )
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
        assert (
            db.execute(
                "SELECT count(*) FROM sqlite_master WHERE type='trigger' AND name='valid_submission'"
            ).fetchone()[0]
            == 1
        )
        with pytest.raises(sqlite3.IntegrityError, match="invalid submission"):
            db.execute(
                "INSERT INTO suggestions VALUES(?, 'needs_review', 'medium', 'x', 'x', 'x', 1)",
                (s.uid(),),
            )


def test_upgrade_rejects_orphan_and_rolls_back_schema(tmp_path):
    from alembic import command

    path = tmp_path / "broken-0003.sqlite3"
    upgrade = command.upgrade
    with patch.object(command, "upgrade", lambda config, _: upgrade(config, "0003")):
        migrate(path)
    with sqlite3.connect(path) as db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=OFF")
        db.execute("INSERT INTO approvals(snapshot) VALUES ('missing')")
        before = db.execute("SELECT * FROM sqlite_master ORDER BY name").fetchall()
    db.close()

    with pytest.raises(sqlite3.IntegrityError, match="foreign-key violations"):
        migrate(path)
    with transaction(path) as db:
        assert (
            db.execute("SELECT version_num FROM alembic_version").fetchone()[0]
            == "0003"
        )
        assert (
            db.execute("SELECT * FROM sqlite_master ORDER BY name").fetchall() == before
        )
        assert db.execute("SELECT snapshot FROM approvals").fetchone()[0] == "missing"
