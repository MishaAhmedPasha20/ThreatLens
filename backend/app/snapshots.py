"""Only the repository's approved synthetic projection can be registered."""

import json
import stat
from hashlib import sha256
from pathlib import Path
from sqlite3 import Connection
from uuid import uuid4

from backend.app.baseline import CASES, ROOT

ALLOWED = "fixtures/development"


class Missing(Exception):
    pass


class Conflict(Exception):
    pass


def uid() -> str:
    return uuid4().hex


def audit(db: Connection, snapshot: str, subject: str, event: str) -> None:
    db.execute(
        "INSERT INTO audit(id,snapshot,subject,event) VALUES(?,?,?,?)",
        (uid(), snapshot, subject, event),
    )


def lookup(db: Connection, sql: str, params: tuple):
    row = db.execute(sql, params).fetchone()
    if row is None:
        raise Missing
    return row


def identity(path: Path) -> tuple:
    result = path.lstat()
    if getattr(
        result, "st_file_attributes", 0
    ) & stat.FILE_ATTRIBUTE_REPARSE_POINT or stat.S_ISLNK(result.st_mode):
        raise Conflict
    return result.st_dev, result.st_ino, result.st_size, result.st_mtime_ns


def projection(root: Path = ROOT) -> dict[str, str]:
    directory = root / ALLOWED
    path = directory / "cases.json"
    chain = (root / "fixtures", directory, path)
    try:
        before = [identity(p) for p in chain]
        if not path.is_file() or before[-1][2] > 65536 or path.stat().st_nlink != 1:
            raise Conflict
        with path.open("rb") as file:
            data = file.read(65537).replace(b"\r\n", b"\n")
        if before != [identity(p) for p in chain] or sha256(data).hexdigest() != CASES:
            raise Conflict
    except OSError as exc:
        raise Conflict from exc
    files = {}
    for case in json.loads(data)["cases"]:
        if "excerpt" in case:
            files[case["id"] + ".py"] = case["excerpt"] + "\n"
        else:
            files[case["id"] + "/requirements.txt"] = (
                f"{case['package']}=={case['version']}\n"
            )
    return files


def register(db: Connection, root: str) -> str:
    if root != ALLOWED:
        raise Conflict
    projection()
    key = uid()
    db.execute("INSERT INTO repositories(id,root) VALUES(?,?)", (key, root))
    return key


def snapshot(db: Connection, repo: str) -> str:
    lookup(db, "SELECT id FROM repositories WHERE id=? AND root=?", (repo, ALLOWED))
    key = uid()
    db.execute(
        "INSERT INTO snapshots(id,repository,digest) VALUES(?,?,?)", (key, repo, CASES)
    )
    for path, body in projection().items():
        db.execute(
            "INSERT INTO files VALUES(?,?,?,?,?)",
            (uid(), key, path, body, sha256(body.encode()).hexdigest()),
        )
    audit(db, key, key, "created")
    return key


def validate(db: Connection, key: str) -> None:
    row = lookup(db, "SELECT digest FROM snapshots WHERE id=?", (key,))
    stored = {}
    for file in db.execute(
        "SELECT path,body,digest FROM files WHERE snapshot=?", (key,)
    ):
        if sha256(file["body"].encode()).hexdigest() != file["digest"]:
            raise Conflict
        stored[file["path"]] = file["digest"]
    if row["digest"] != CASES or stored != {
        p: sha256(b.encode()).hexdigest() for p, b in projection().items()
    }:
        raise Conflict


def approve(db: Connection, key: str, digest: str) -> None:
    validate(db, key)
    if digest != CASES:
        raise Conflict
    db.execute("INSERT INTO approvals(snapshot) VALUES(?)", (key,))
    audit(db, key, key, "approved")


def approved(db: Connection, key: str) -> None:
    lookup(db, "SELECT id FROM snapshots WHERE id=?", (key,))
    if not db.execute("SELECT 1 FROM approvals WHERE snapshot=?", (key,)).fetchone():
        raise Conflict


def enqueue(db: Connection, key: str) -> str:
    approved(db, key)
    validate(db, key)
    job = uid()
    db.execute("INSERT INTO jobs(id,snapshot,state) VALUES(?,?,'queued')", (job, key))
    audit(db, key, job, "queued")
    return job
