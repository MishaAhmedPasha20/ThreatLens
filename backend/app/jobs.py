"""Single trusted local consumer. A new invocation reconciles interrupted jobs."""

import json
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path

from backend.app import baseline
from backend.app.database import DB, transaction
from backend.app.normalize import normalize
from backend.app.snapshots import Conflict, audit, uid, validate
from backend.app.worker import LIMIT


@contextmanager
def exclusive(path: Path) -> Iterator[None]:
    with path.with_suffix(".worker.lock").open("a+b") as lock:
        lock.seek(0)
        if os.name == "nt":
            import msvcrt

            msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        yield


def transition(
    db: sqlite3.Connection, job: sqlite3.Row, state: str, reason: str | None = None
) -> None:
    db.execute(
        "UPDATE jobs SET state=?, reason=?,updated=CURRENT_TIMESTAMP WHERE id=?",
        (state, reason, job["id"]),
    )
    audit(db, job["snapshot"], job["id"], reason or state)


def claim(db: sqlite3.Connection) -> sqlite3.Row | None:
    for interrupted in db.execute(
        "SELECT * FROM jobs WHERE state='running'"
    ).fetchall():
        transition(db, interrupted, "incomplete", "interrupted")
    job = db.execute(
        "SELECT * FROM jobs WHERE state='queued' ORDER BY created,rowid LIMIT 1"
    ).fetchone()
    if job:
        transition(db, job, "running")
    return job


def save(db: sqlite3.Connection, job: sqlite3.Row, root: Path, record: dict) -> bool:
    tool = record["tool"]
    streams = {}
    for name, meta in record["raw"].items():
        if name not in ("stdout", "stderr"):
            raise Conflict
        with (root / tool / name).open("rb") as file:
            data = file.read(LIMIT + 1)
        if len(data) > LIMIT or meta != {
            "sha256": sha256(data).hexdigest(),
            "bytes": len(data),
        }:
            raise Conflict
        streams[name] = data
    run = uid()
    db.execute(
        "INSERT INTO runs VALUES(?,?,?,?,?)",
        (run, job["id"], tool, record["status"], json.dumps(record)),
    )
    for name, data in streams.items():
        db.execute(
            "INSERT INTO raw VALUES(?,?,?,?,?)",
            (uid(), run, name, sha256(data).hexdigest(), data),
        )
    audit(db, job["snapshot"], run, record["status"])
    if record["status"] != "complete":
        return False
    files = {
        r["path"]: r
        for r in db.execute("SELECT * FROM files WHERE snapshot=?", (job["snapshot"],))
    }
    expected = {
        p: r["digest"]
        for p, r in files.items()
        if p.endswith(".py" if tool == "semgrep" else ".txt")
    }
    if record["snapshot"] != baseline.CASES or record["inputs"] != expected:
        raise Conflict
    rows = normalize(record, streams["stdout"], streams["stderr"])
    ids = []
    for row in rows:
        key = uid()
        index = row["duplicate_of"]
        db.execute(
            "INSERT INTO findings VALUES(?,?,?,?,?,?)",
            (
                key,
                run,
                files[row["path"]]["id"],
                row["fingerprint"],
                json.dumps(row),
                ids[index] if index is not None else None,
            ),
        )
        ids.append(key)
    return True


def consume(path: Path = DB) -> str:
    with exclusive(path):
        with transaction(path, True) as db:
            job = claim(db)
        if job is None:
            return "idle"
        root = path.parent / "attempts" / job["id"]
        count = 0
        reason = None
        try:
            root.mkdir(mode=0o700, parents=True)
            for tool in baseline.IMAGES:
                with transaction(path) as db:
                    validate(db, job["snapshot"])
                record = baseline.attempt(tool, root)
                with transaction(path, True) as db:
                    count += save(db, job, root, record)
        except (Conflict, ValueError, KeyError, OSError, sqlite3.Error):
            reason = "integrity_or_storage_error"
        state = ("failed", "incomplete", "completed")[count]
        with transaction(path, True) as db:
            transition(db, job, state, reason)
        return state


if __name__ == "__main__":
    print(consume())
