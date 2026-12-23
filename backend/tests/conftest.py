"""All seeded observations are mock test data, never scanner measurements."""

import json

import pytest

from backend.app import snapshots as s
from backend.app.database import migrate, transaction
from backend.app.jobs import claim, transition


@pytest.fixture
def seeded(tmp_path):
    path = tmp_path / "mock.sqlite3"
    migrate(path)
    with transaction(path, True) as db:
        repo = s.register(db, s.ALLOWED)
        sid = s.snapshot(db, repo)
        other = s.snapshot(db, repo)
        s.approve(db, sid, s.CASES)
        job = s.enqueue(db, sid)
        active = claim(db)
        ids = []
        for tool, paths in [
            ("semgrep", ["credential-a.py", "credential-a.py", "comment-a.py"]),
            ("osv", ["dependency-1.9.0/requirements.txt"]),
        ]:
            run = s.uid()
            db.execute(
                "INSERT INTO runs VALUES(?,?,?,?,?)",
                (run, job, tool, "complete", '{"version":"mock"}'),
            )
            db.execute(
                "INSERT INTO raw VALUES(?,?,?,?,?)",
                (s.uid(), run, "stdout", s.sha256(b"mock").hexdigest(), b"mock"),
            )
            for name in paths:
                file = db.execute(
                    "SELECT id FROM files WHERE snapshot=? AND path=?", (sid, name)
                ).fetchone()[0]
                key = s.uid()
                detail = (
                    {"rule": "synthetic-marker"}
                    if tool == "semgrep"
                    else {
                        "package": "fictional-lens-example",
                        "version": "1.9.0",
                        "ecosystem": "PyPI",
                        "advisory": "MOCK-A",
                    }
                )
                db.execute(
                    "INSERT INTO findings VALUES(?,?,?,?,?,?)",
                    (
                        key,
                        run,
                        file,
                        name,
                        json.dumps(detail),
                        ids[0] if len(ids) == 1 else None,
                    ),
                )
                ids.append(key)
        transition(db, active, "completed")
    return path, sid, other, ids
