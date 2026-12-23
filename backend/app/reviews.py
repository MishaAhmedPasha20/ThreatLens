"""Append-only decisions for the current investigation, with stale-write rejection."""

from sqlite3 import Connection
from typing import Literal

from pydantic import Field

from backend.app.snapshots import Conflict, audit, lookup
from backend.app.triage import Key, Strict, Text


class Decision(Strict):
    investigation: Key
    actor: str = Field(min_length=1, max_length=48, pattern=r"^[\w .-]+$")
    action: Literal["accept", "override"]
    disposition: Literal[
        "supported", "likely_false_positive", "duplicate", "needs_review"
    ]
    priority: Literal["critical", "high", "medium", "low", "informational"]
    note: Text
    seq: int = Field(ge=1)


class Review(Decision):
    created: str


def history(
    db: Connection, sid: str, finding: str, limit: int, offset: int
) -> list[Review]:
    lookup(
        db,
        "SELECT x.id FROM findings x JOIN files f ON x.file=f.id WHERE f.snapshot=? AND x.id=?",
        (sid, finding),
    )
    return [
        Review(**dict(row))
        for row in db.execute(
            """SELECT seq,investigation,actor,action,disposition,priority,note,created
    FROM reviews WHERE finding=? ORDER BY seq DESC LIMIT ? OFFSET ?""",
            (finding, limit, offset),
        )
    ]


def decide(db: Connection, sid: str, finding: str, body: Decision) -> Review:
    row = lookup(
        db,
        """SELECT s.disposition,s.priority,x.duplicate_of FROM suggestions s
    JOIN investigations i ON i.id=s.investigation JOIN findings x ON x.id=i.finding
    JOIN files f ON f.id=x.file WHERE f.snapshot=? AND x.id=? AND i.id=?""",
        (sid, finding, body.investigation),
    )
    current = lookup(
        db,
        "SELECT id FROM investigations WHERE finding=? ORDER BY rowid DESC LIMIT 1",
        (finding,),
    )
    same = (row["disposition"], row["priority"]) == (body.disposition, body.priority)
    if (
        current["id"] != body.investigation
        or same != (body.action == "accept")
        or (body.disposition == "duplicate" and not row["duplicate_of"])
    ):
        raise Conflict
    db.execute(
        """INSERT INTO reviews(finding,seq,investigation,actor,action,disposition,priority,note)
    VALUES(:finding,:seq,:investigation,:actor,:action,:disposition,:priority,:note)""",
        body.model_dump() | {"finding": finding},
    )
    audit(db, sid, finding, "review_" + body.action)
    return history(db, sid, finding, 1, 0)[0]
