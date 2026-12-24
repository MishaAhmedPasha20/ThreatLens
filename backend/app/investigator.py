"""Bounded deterministic orchestration, redacted audit and scoped replay."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from sqlite3 import Connection
from time import monotonic
from typing import Literal

from pydantic import BaseModel

from backend.app.gateway import Denied, Gateway
from backend.app.provider import Ollama, Provider, mock
from backend.app.snapshots import audit, lookup, uid
from backend.app.triage import TOOLS, Suggestion

BUDGET = 8
SECONDS = 5


class Call(BaseModel):
    seq: int
    tool: str
    outcome: str


class Evidence(BaseModel):
    id: str
    seq: int
    kind: str
    origin: str
    digest: str


class Report(BaseModel):
    id: str
    finding: str
    provider: Literal["mock", "ollama"]
    model: str
    policy: str
    state: Literal["suggested", "timeout", "denied", "failed", "exhausted"]
    elapsed_ms: int
    created: str
    calls: list[Call]
    evidence: list[Evidence]
    suggestion: Suggestion | None
    review_required: Literal[True] = True


def investigate(
    db: Connection,
    sid: str,
    finding: str,
    provider: Provider = mock,
    provider_name: str = "mock",
    model: str = "fixture-v1",
) -> Report:
    if provider_name not in ("mock", "ollama") or (
        provider_name == "ollama" and (not model or len(model) > 128)
    ):
        raise ValueError("Invalid provider configuration")
    row = lookup(
        db,
        """SELECT x.*,f.body,f.digest,r.tool FROM findings x JOIN files f ON f.id=x.file
    JOIN runs r ON r.id=x.run JOIN jobs j ON j.id=r.job JOIN approvals a ON a.snapshot=f.snapshot
    WHERE x.id=? AND f.snapshot=? AND j.snapshot=f.snapshot AND r.status='complete'""",
        (finding, sid),
    )
    key = uid()
    gateway = Gateway(db, row)
    deadline = provider.timeout if isinstance(provider, Ollama) else SECONDS
    start = monotonic()
    history = []
    calls = []
    suggestion = None
    state = "exhausted"
    for seq in range(1, BUDGET + 1):
        label = "invalid"
        before = set(gateway.evidence)
        try:
            remaining = deadline - (monotonic() - start)
            if remaining <= 0:
                state = "timeout"
                break
            # Only copied data crosses this boundary. Late replies cannot dispatch tools.
            executor = ThreadPoolExecutor(max_workers=1)
            try:
                reply = executor.submit(provider, finding, deepcopy(history))
                tool, args = reply.result(timeout=remaining)
            finally:
                executor.shutdown(wait=False, cancel_futures=True)
            if type(tool) is not str or tool not in TOOLS:
                raise Denied
            label = tool
            if monotonic() - start >= deadline:
                raise TimeoutError
            result = gateway.call(seq, tool, args)
            if monotonic() - start >= deadline:
                raise TimeoutError
        except (Denied, ValueError, TypeError, RecursionError, OverflowError):
            state = "denied"
        except TimeoutError:
            state = "timeout"
        except (RuntimeError, KeyError, IndexError, OSError):
            state = "failed"
        else:
            calls.append((key, seq, label, "ok"))
            if isinstance(result, Suggestion):
                state = "suggested"
                suggestion = result
                break
            history.append(result)
            continue
        for item in set(gateway.evidence) - before:
            del gateway.evidence[item]
        calls.append((key, seq, label, state))
        break
    elapsed = int((monotonic() - start) * 1000)
    db.execute(
        """INSERT INTO investigations(id,finding,provider,model,policy,state,elapsed_ms)
    VALUES(?,?,?,?,'local-v1',?,?)""",
        (key, finding, provider_name, model, state, elapsed),
    )
    db.executemany("INSERT INTO tool_calls VALUES(?,?,?,?)", calls)
    for token, item in gateway.evidence.items():
        db.execute(
            "INSERT INTO run_evidence VALUES(?,?,?,?,?,?)",
            (key, token, item["seq"], item["kind"], item["origin"], item["digest"]),
        )
    if suggestion:
        db.execute(
            "INSERT INTO suggestions VALUES(?,?,?,?,?,?,1)",
            (
                key,
                suggestion.disposition,
                suggestion.priority,
                suggestion.reason,
                suggestion.recommendation,
                suggestion.uncertainty,
            ),
        )
        db.executemany(
            "INSERT INTO citations VALUES(?,?)",
            [(key, token) for token in suggestion.evidence_ids],
        )
    audit(db, sid, key, provider_name + "_" + state)
    return report(db, sid, finding, key)


def report(db: Connection, sid: str, finding: str, key: str) -> Report:
    row = lookup(
        db,
        """SELECT i.* FROM investigations i JOIN findings x ON x.id=i.finding
    JOIN files f ON f.id=x.file WHERE i.id=? AND i.finding=? AND f.snapshot=?""",
        (key, finding, sid),
    )
    calls = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM tool_calls WHERE investigation=? ORDER BY seq", (key,)
        )
    ]
    evidence = [
        dict(r)
        for r in db.execute(
            "SELECT * FROM run_evidence WHERE investigation=? ORDER BY seq,rowid",
            (key,),
        )
    ]
    suggestion = None
    stored = db.execute(
        "SELECT * FROM suggestions WHERE investigation=?", (key,)
    ).fetchone()
    if stored:
        citations = [
            r[0]
            for r in db.execute(
                "SELECT evidence FROM citations WHERE investigation=? ORDER BY rowid",
                (key,),
            )
        ]
        data = dict(stored)
        del data["investigation"]
        data.update(
            finding_id=finding,
            review_required=bool(stored["review_required"]),
            evidence_ids=citations,
        )
        suggestion = Suggestion.model_validate(data)
    return Report(**dict(row), calls=calls, evidence=evidence, suggestion=suggestion)
