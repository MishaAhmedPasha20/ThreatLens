import json
import sqlite3
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from backend.app import jobs
from backend.app import snapshots as s
from backend.app.api import create_app
from backend.app.database import migrate, transaction

BASE = "http://127.0.0.1:8000"
API = "/api/v1"
ROOT = API + "/repositories"


@pytest.fixture
def path(tmp_path):
    path = tmp_path / "with spaces" / "test.sqlite3"
    migrate(path)
    return path


@pytest.fixture
def client(path):
    with TestClient(
        create_app(path), base_url=BASE, client=("127.0.0.1", 10000)
    ) as client:
        yield client


def register(client):
    return client.post(ROOT, json={"root": s.ALLOWED}).json()["id"]


def snapshot(client, repo):
    result = client.post(f"{ROOT}/{repo}/snapshots", json={})
    assert result.status_code == 201
    return API + "/snapshots/" + result.json()["id"]


def approve(client, url):
    assert client.post(url + "/approvals", json={"digest": s.CASES}).status_code == 200


def test_migrate(path):
    migrate(path)
    with transaction(path) as db:
        assert db.execute("PRAGMA foreign_keys").fetchone()[0] == 1
        assert not db.execute("PRAGMA foreign_key_check").fetchall()
    with pytest.raises(sqlite3.IntegrityError), transaction(path, True) as db:
        s.register(db, s.ALLOWED)
        db.execute("INSERT INTO approvals(snapshot) VALUES('fake')")
    with transaction(path) as db:
        assert db.execute("SELECT count(*) FROM repositories").fetchone()[0] == 0


@pytest.mark.parametrize(
    "value",
    [
        "../fixtures",
        "C:/private",
        "fixtures/../fixtures/development",
        "fixtures/development/secret",
        "https://invalid",
        "\\\\server\\share",
    ],
)
def test_no_paths(client, value):
    result = client.post(ROOT, json={"root": value})
    assert result.status_code == 422 and value not in result.text


def test_guard(client, path):
    assert client.get(API + "/health").json() == {"status": "ok"}
    for headers in (
        {"host": "outside"},
        {"origin": "null"},
        {"origin": "https://example.org"},
    ):
        assert client.get(ROOT, headers=headers).status_code == 403
    with TestClient(
        create_app(path), base_url=BASE, client=("192.0.2.10", 10)
    ) as remote:
        assert remote.get(ROOT).status_code == 403
    assert client.post(ROOT, content=b"test").status_code == 415
    assert client.post(ROOT, json={"x": "a" * 4096}).status_code == 413
    assert client.post(ROOT, json={"root": s.ALLOWED, "extra": True}).status_code == 422
    assert (
        client.post(
            ROOT, content=b"{", headers={"Content-Type": "application/json"}
        ).status_code
        == 422
    )
    assert client.get(API + "/guidance", params={"q": "* OR"}).status_code == 422
    assert client.get("/openapi.json").status_code == 200


def test_approval_scope(client, path):
    repo = register(client)
    assert client.post(ROOT, json={"root": s.ALLOWED}).status_code == 409
    a, b = snapshot(client, repo), snapshot(client, repo)
    assert client.post(a + "/scans", json={}).status_code == 409
    assert client.get(a + "/excerpts?q=password").status_code == 409
    assert client.post(a + "/approvals", json={"digest": "0" * 64}).status_code == 409
    approve(client, a)
    approve(client, b)
    assert client.post(a + "/approvals", json={"digest": s.CASES}).status_code == 409
    assert client.get(a + "/excerpts?q=password&limit=51").status_code == 422
    hits = [
        client.get(url + "/excerpts?q=DUMMY_ONLY_NEVER_VALID").json() for url in (a, b)
    ]
    assert hits[0][0]["path"] == "credential-a.py"
    assert hits[0][0]["id"] != hits[1][0]["id"]
    assert client.get(API + "/guidance?q=marker").json()[0]["version"] == "1"
    assert client.get(a + "/audit?limit=1&offset=1").json()[0]["event"] == "created"
    assert len(client.get(f"{ROOT}/{repo}/snapshots?limit=1").json()) == 1
    for table in ("files", "approvals", "snapshots", "guidance"):
        with pytest.raises(sqlite3.IntegrityError), transaction(path, True) as db:
            db.execute(f"DELETE FROM {table}")


def test_recovery(client, path):
    url = snapshot(client, register(client))
    approve(client, url)
    assert client.post(url + "/scans", json={}).status_code == 202
    assert client.post(url + "/scans", json={}).status_code == 409
    with transaction(path, True) as db:
        jobs.claim(db)
    assert jobs.consume(path) == "idle"
    old = client.get(url + "/scans").json()[0]
    assert old["state"] == "incomplete" and old["reason"] == "interrupted"
    assert client.post(url + "/scans", json={}).json()["id"] != old["id"]
    with jobs.exclusive(path), pytest.raises(OSError):
        jobs.consume(path)
    with patch.object(s, "projection", side_effect=s.Conflict):
        assert jobs.consume(path) == "failed"
    assert (
        client.get(url + "/scans").json()[0]["reason"] == "integrity_or_storage_error"
    )


def test_integrity(tmp_path):
    folder = tmp_path / "fixtures/development"
    folder.mkdir(parents=True)
    file = folder / "cases.json"
    file.write_bytes(b"changed")
    with pytest.raises(s.Conflict):
        s.projection(tmp_path)
    file.write_bytes((s.ROOT / s.ALLOWED / "cases.json").read_bytes())
    assert len(s.projection(tmp_path)) == 19
    real = Path.lstat

    def reparse(path):
        if path == folder:
            from types import SimpleNamespace

            return SimpleNamespace(st_file_attributes=1024)
        return real(path)

    with patch.object(Path, "lstat", reparse), pytest.raises(s.Conflict):
        s.projection(tmp_path)
    with (
        patch.object(
            s, "identity", side_effect=[(0, 0, 0, 0)] * 3 + [(1, 1, 1, 1)] * 3
        ),
        pytest.raises(s.Conflict),
    ):
        s.projection(tmp_path)


def synthetic(tool, root):
    folder = root / tool
    folder.mkdir()
    if tool == "osv":
        return {
            "status": "preflight_failed",
            "raw": {},
            "tool": "osv",
            "version": "mock",
        }
    files = {
        k: s.sha256(v.encode()).hexdigest()
        for k, v in s.projection().items()
        if k.endswith(".py")
    }
    result = {
        "check_id": "synthetic-marker",
        "path": "/input/credential-a.py",
        "start": {"line": 1, "col": 1},
        "end": {"line": 1, "col": 36},
        "extra": {"severity": "INFO"},
    }
    data = json.dumps(
        {
            "results": [result, result],
            "version": "1.189.0",
            "errors": [],
            "paths": {"scanned": ["/input/" + p for p in files]},
        }
    ).encode()
    record = {
        "tool": "semgrep",
        "version": "mock",
        "exit": 0,
        "inputs": files,
        "snapshot": s.CASES,
        "status": "complete",
        "raw": {},
        "count": 2,
    }
    for name, body in [("stdout", data), ("stderr", b"")]:
        (folder / name).write_bytes(body)
        record["raw"][name] = {"sha256": s.sha256(body).hexdigest(), "bytes": len(body)}
    return record


def test_evidence(client, path):
    repo = register(client)
    a, b = snapshot(client, repo), snapshot(client, repo)
    approve(client, a)
    approve(client, b)
    job = client.post(a + "/scans", json={}).json()["id"]
    with patch.object(jobs.baseline, "attempt", synthetic):
        assert jobs.consume(path) == "incomplete"
    base = a + "/scans/" + job
    assert client.get(b + "/scans/" + job + "/runs").status_code == 404
    assert len(client.get(base + "/runs").json()) == 2
    assert client.get(base + "/findings?tool=osv").json() == []
    rows = client.get(base + "/findings?severity=INFO").json()
    assert rows[1]["duplicate_of"] == rows[0]["id"]
    endpoint = "/findings/" + rows[0]["id"] + "/evidence"
    assert client.get(b + endpoint).status_code == 404
    result = client.get(a + endpoint).json()
    assert result["source"]["path"] == "credential-a.py"
    with transaction(path) as db:
        body = db.execute("SELECT data FROM raw WHERE stream='stdout'").fetchone()[0]
        assert s.sha256(body).hexdigest() == result["digest"]
    with pytest.raises(sqlite3.IntegrityError), transaction(path, True) as db:
        db.execute("UPDATE raw SET data=X'00'")
    with pytest.raises(sqlite3.IntegrityError), transaction(path, True) as db:
        foreign = db.execute(
            "SELECT id FROM files WHERE snapshot=?", (b.split("/")[-1],)
        ).fetchone()[0]
        db.execute(
            "INSERT INTO findings VALUES(?,?,?,?,?,NULL)",
            (s.uid(), result["run"], foreign, "x", "{}"),
        )


def test_sealed(client, path):
    url = snapshot(client, register(client))
    approve(client, url)
    with pytest.raises(sqlite3.IntegrityError), transaction(path, True) as db:
        db.execute(
            "INSERT INTO files VALUES(?,?,?,?,?)",
            (s.uid(), url.split("/")[-1], "extra", "ignored", "x"),
        )
    assert client.get(url + "/excerpts?q=ignored").json() == []


def test_windows_junction(tmp_path):
    import sys

    if sys.platform != "win32":
        pytest.skip("Windows junction test")
    import _winapi

    target = tmp_path / "fixture copy"
    target.mkdir()
    (target / "cases.json").write_bytes(
        (s.ROOT / s.ALLOWED / "cases.json").read_bytes()
    )
    link = tmp_path / s.ALLOWED
    link.parent.mkdir()
    _winapi.CreateJunction(str(target), str(link))
    assert link.is_junction()
    with pytest.raises(s.Conflict):
        s.projection(tmp_path)


def test_raw_change(client, path):
    url = snapshot(client, register(client))
    approve(client, url)
    client.post(url + "/scans", json={}).raise_for_status()

    def changed(tool, root):
        record = synthetic(tool, root)
        (root / tool / "stdout").write_bytes(b"changed")
        return record

    with patch.object(jobs.baseline, "attempt", changed):
        assert jobs.consume(path) == "failed"
    with transaction(path) as db:
        assert db.execute("SELECT count(*) FROM raw").fetchone()[0] == 0


def test_fault_redaction(path):
    with TestClient(
        create_app(path.parent / "unavailable"),
        base_url=BASE,
        client=("127.0.0.1", 10),
        raise_server_exceptions=False,
    ) as client:
        response = client.get(API + "/health")
        assert response.status_code == 503
        assert "sqlite" not in response.text and "unavailable" not in response.text
