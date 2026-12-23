import io
import json
from hashlib import sha256
from threading import Event
from unittest.mock import patch

import pytest

from backend.app import baseline as app
from backend.app import worker
from backend.app.normalize import link, normalize

PATH = "/input/credential-a.py"
META = {
    "inputs": {"credential-a.py": "hash"},
    "tool": "semgrep",
    "snapshot": "a",
    "exit": 0,
}
DB = b"Loaded PyPI local db from /cache/osv-scalibr/PyPI/all.zip"


def example():
    row = {
        "path": PATH,
        "check_id": "synthetic-marker",
        "start": {"line": 1, "col": 1},
        "end": {"line": 1, "col": 36},
        "extra": {"severity": "INFO"},
    }
    return {
        "version": "1.189.0",
        "results": [row, row],
        "errors": [],
        "paths": {"scanned": [PATH]},
    }


def test_stable():
    raw = json.dumps(example()).encode()
    a, b = normalize(META, raw, b"")
    assert a["duplicate_of"] is None and b["duplicate_of"] == 0
    assert (
        a["fingerprint"]
        == b["fingerprint"]
        == normalize(META, raw, b"")[0]["fingerprint"]
    )
    assert (
        a["fingerprint"]
        != normalize(dict(META, snapshot="b"), raw, b"")[0]["fingerprint"]
    )
    rows = link([{"path": "a"}, {"path": "b"}], "semgrep", "a")
    assert rows[1]["duplicate_of"] is None


@pytest.mark.parametrize(
    "raw",
    [b"{", b"[]", b"\xff", b'{"x":1,"x":2}', b'{"x":NaN}', b" " * (worker.LIMIT + 1)],
)
def test_malformed(raw):
    with pytest.raises(ValueError):
        normalize(META, raw, b"")


@pytest.mark.parametrize(
    "path",
    [
        "/input/../credential-a.py",
        "/tmp/credential-a.py",
        "C:/credential-a.py",
        "/input/unknown",
    ],
)
def test_path(path):
    doc = example()
    doc["results"][0]["path"] = path
    with pytest.raises(ValueError):
        normalize(META, json.dumps(doc).encode(), b"")


@pytest.mark.parametrize(
    "change", [{"errors": [{}]}, {"paths": {"scanned": []}}, {"results": {}}]
)
def test_partial(change):
    with pytest.raises(ValueError):
        normalize(META, json.dumps(example() | change).encode(), b"")


def test_osv_mock():
    path = "dependency-1.9.0/requirements.txt"
    meta = dict(META, tool="osv", inputs={path: "hash"}, exit=1)
    package = {
        "name": "fictional-lens-example",
        "ecosystem": "PyPI",
        "version": "1.9.0",
    }
    entry = {
        "package": package,
        "vulnerabilities": [{"id": "MOCK-A"}, {"id": "MOCK-B"}, {"id": "MOCK-A"}],
    }
    raw = json.dumps(
        {
            "results": [
                {
                    "source": {"path": "/input/" + path, "type": "lockfile"},
                    "packages": [entry],
                }
            ]
        }
    ).encode()
    assert [r["duplicate_of"] for r in normalize(meta, raw, DB)] == [None, None, 0]
    for record, log in [
        (meta, b""),
        (dict(meta, exit=0), DB),
        (dict(meta, inputs={path: "x", "extra": "y"}), DB),
    ]:
        with pytest.raises(ValueError):
            normalize(record, raw, log)


def test_limit():
    for extra in (0, 1):
        data = bytearray()
        event = Event()
        worker.drain(io.BytesIO(b"a" * (worker.LIMIT + extra)), data, event)
        assert len(data) == worker.LIMIT and event.is_set() == bool(extra)


def test_stage(tmp_path):
    source, config = app.stage("semgrep", tmp_path)
    assert len(list(source.iterdir())) == 17
    assert all(
        p.suffix == ".py" and b'"expected"' not in p.read_bytes()
        for p in source.iterdir()
    )
    config.write_bytes(b"changed")
    with pytest.raises(ValueError):
        app.pinned(config, app.RULE)


@pytest.mark.parametrize("tool", ["semgrep", "osv"])
def test_controls(tool, tmp_path):
    args = worker.command(tool, "test", tmp_path, tmp_path / "config")
    assert {
        "--network=none",
        "--pull=never",
        "--read-only",
        "--user=65534:65534",
        "--security-opt=no-new-privileges",
        "--cap-drop=ALL",
        "--memory=1g",
        "--pids-limit=64",
        "--cpus=1",
        worker.IMAGES[tool],
    } <= set(args)
    assert sum(x.endswith(",readonly") for x in args) == 2
    assert not any("docker.sock" in x for x in args)
    with pytest.raises(KeyError):
        worker.command("other", "test", tmp_path, tmp_path)


@pytest.mark.parametrize(
    "status,code,expected",
    [
        ("timeout", -1, "timeout"),
        ("exited", 2, "scanner_failed"),
        ("exited", 0, "invalid_or_incomplete"),
        ("oversize", -1, "oversize"),
    ],
)
def test_preserve(tmp_path, status, code, expected):
    def fake(tool, source, config, folder):
        (folder / "stdout").write_bytes(b"{")
        (folder / "stderr").write_bytes(b"test")
        return status, code

    with patch.object(app, "run", fake):
        record = app.attempt("semgrep", tmp_path)
    assert record["status"] == expected and "count" not in record
    assert record["raw"]["stdout"]["sha256"] == sha256(b"{").hexdigest()
    assert (tmp_path / "semgrep/stdout").read_bytes() == b"{"


def test_independent(tmp_path, monkeypatch):
    monkeypatch.setattr(app, "STORE", tmp_path)
    with (
        patch.object(
            app, "attempt", side_effect=[{"status": "timeout"}, {"status": "complete"}]
        ) as attempt,
        pytest.raises(SystemExit),
    ):
        app.main()
    assert attempt.call_count == 2


def test_missing_db(tmp_path):
    with (
        patch.object(app, "verify", side_effect=FileNotFoundError),
        patch.object(app, "run") as run,
    ):
        assert app.attempt("osv", tmp_path)["status"] == "preflight_failed"
        run.assert_not_called()
