"""Loopback API. Queue work only. No Docker access is needed here."""

import json
import os
import sqlite3
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field

from backend.app import exports, reviews
from backend.app import snapshots as service
from backend.app.database import DB, transaction
from backend.app.investigator import Report, investigate, report
from backend.app.local import LocalOnly
from backend.app.provider import Ollama, ProviderFailure, mock
from backend.app.retrieval import search

Limit = Annotated[int, Query(ge=1, le=50)]
Offset = Annotated[int, Query(ge=0, le=10000)]
Term = Annotated[str, Query(min_length=1, max_length=80, pattern=r"^[\w][\w .-]*$")]
Tool = Literal["semgrep", "osv"]
Key = Annotated[str, Field(pattern="^[0-9a-f]{32}$")]


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Registration(Strict):
    root: Literal["fixtures/development"]


class Approval(Strict):
    digest: str = Field(pattern="^[0-9a-f]{64}$")


class InvestigationRequest(Strict):
    provider: Literal["mock", "ollama"] | None = None


class Ident(BaseModel):
    id: str


class Snapshot(Ident):
    digest: str
    approved: bool


class Job(Ident):
    state: str
    reason: str | None = None
    created: str | None = None


class Run(Ident):
    tool: Tool
    status: str
    version: str
    count: int | None


class Finding(Ident):
    tool: Tool
    file: str
    fingerprint: str
    duplicate_of: str | None
    detail: dict


class Source(Ident):
    path: str
    body: str
    digest: str


class Reference(Ident):
    title: str
    body: str
    url: str
    version: str


class Event(Ident):
    subject: str
    event: str
    created: str


class Evidence(BaseModel):
    source: Source
    digest: str
    size: int
    run: str


def create_app(path: Path = DB) -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None)
    app.add_middleware(LocalOnly)
    api = APIRouter(prefix="/api/v1")

    async def safe_error(request: Request, error: Exception) -> JSONResponse:
        status = (
            404
            if isinstance(error, service.Missing)
            else 422
            if isinstance(error, RequestValidationError)
            else 409
            if isinstance(error, (service.Conflict, sqlite3.IntegrityError))
            else 503
        )
        return JSONResponse({"detail": "Request could not be processed"}, status)

    for exc in (
        service.Missing,
        service.Conflict,
        sqlite3.Error,
        RequestValidationError,
        Exception,
    ):
        app.add_exception_handler(exc, safe_error)

    @api.get("/health")
    def health() -> dict[str, str]:
        with transaction(path) as db:
            if (
                db.execute("SELECT version_num FROM alembic_version").fetchone()[0]
                != "0004"
            ):
                raise HTTPException(503)
        return {"status": "ok"}

    @api.post("/repositories", status_code=201)
    def register(body: Registration) -> Ident:
        with transaction(path, True) as db:
            return Ident(id=service.register(db, body.root))

    @api.get("/repositories")
    def repositories() -> list[Ident]:
        with transaction(path) as db:
            return [Ident(id=r[0]) for r in db.execute("SELECT id FROM repositories")]

    @api.post("/repositories/{repo}/snapshots", status_code=201)
    def create_snapshot(repo: Key, body: Strict) -> Snapshot:
        with transaction(path, True) as db:
            return Snapshot(
                id=service.snapshot(db, repo), digest=service.CASES, approved=False
            )

    @api.get("/repositories/{repo}/snapshots")
    def snapshots(repo: Key, limit: Limit = 20, offset: Offset = 0) -> list[Snapshot]:
        with transaction(path) as db:
            service.lookup(db, "SELECT id FROM repositories WHERE id=?", (repo,))
            return [
                dict(r)
                for r in db.execute(
                    """SELECT s.id,s.digest,a.snapshot IS NOT NULL AS approved FROM snapshots s
            LEFT JOIN approvals a ON a.snapshot=s.id WHERE repository=? ORDER BY s.rowid DESC LIMIT ? OFFSET ?""",
                    (repo, limit, offset),
                )
            ]

    @api.post("/snapshots/{sid}/approvals")
    def approve(sid: Key, body: Approval) -> Snapshot:
        with transaction(path, True) as db:
            service.approve(db, sid, body.digest)
            return Snapshot(id=sid, digest=body.digest, approved=True)

    @api.post("/snapshots/{sid}/scans", status_code=202)
    def queue(sid: Key, body: Strict) -> Job:
        with transaction(path, True) as db:
            return Job(id=service.enqueue(db, sid), state="queued")

    @api.get("/snapshots/{sid}/scans")
    def jobs(sid: Key, limit: Limit = 20, offset: Offset = 0) -> list[Job]:
        with transaction(path) as db:
            service.approved(db, sid)
            return [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM jobs WHERE snapshot=? ORDER BY rowid DESC LIMIT ? OFFSET ?",
                    (sid, limit, offset),
                )
            ]

    @api.get("/snapshots/{sid}/scans/{job}/runs")
    def runs(sid: Key, job: Key) -> list[Run]:
        with transaction(path) as db:
            service.lookup(
                db, "SELECT id FROM jobs WHERE snapshot=? AND id=?", (sid, job)
            )
            return [
                dict(r)
                for r in db.execute(
                    """SELECT id,tool,status,json_extract(manifest,'$.version') version,
            json_extract(manifest,'$.count') count FROM runs WHERE job=? ORDER BY tool""",
                    (job,),
                )
            ]

    @api.get("/snapshots/{sid}/scans/{job}/findings")
    def findings(
        sid: Key,
        job: Key,
        limit: Limit = 20,
        offset: Offset = 0,
        tool: Tool | None = None,
        severity: Literal["INFO", "WARNING", "ERROR"] | None = None,
    ) -> list[Finding]:
        with transaction(path) as db:
            service.lookup(
                db, "SELECT id FROM jobs WHERE snapshot=? AND id=?", (sid, job)
            )
            rows = db.execute(
                """SELECT f.*,r.tool FROM findings f JOIN runs r ON r.id=f.run
             WHERE r.job=? AND (? IS NULL OR r.tool=?) AND (? IS NULL OR json_extract(f.detail,'$.severity')=?)
             ORDER BY f.rowid LIMIT ? OFFSET ?""",
                (job, tool, tool, severity, severity, limit, offset),
            )
            return [dict(r) | {"detail": json.loads(r["detail"])} for r in rows]

    @api.get("/snapshots/{sid}/findings/{finding}/evidence")
    def evidence(sid: Key, finding: Key) -> Evidence:
        with transaction(path) as db:
            row = service.lookup(
                db,
                """SELECT f.*,raw.digest raw_digest,length(raw.data) size,raw.run
            FROM findings x JOIN files f ON x.file=f.id JOIN raw ON raw.run=x.run
            WHERE raw.stream='stdout' AND f.snapshot=? AND x.id=?""",
                (sid, finding),
            )
            return Evidence(
                source=Source(**dict(row)),
                digest=row["raw_digest"],
                size=row["size"],
                run=row["run"],
            )

    @api.get("/snapshots/{sid}/excerpts")
    def excerpts(sid: Key, q: Term, limit: Limit = 10) -> list[Source]:
        with transaction(path) as db:
            return search(db, q, limit, sid)

    @api.get("/guidance")
    def guidance(q: Term, limit: Limit = 10) -> list[Reference]:
        with transaction(path) as db:
            return search(db, q, limit)

    @api.get("/snapshots/{sid}/audit")
    def audit(sid: Key, limit: Limit = 20, offset: Offset = 0) -> list[Event]:
        with transaction(path) as db:
            service.lookup(db, "SELECT id FROM snapshots WHERE id=?", (sid,))
            return [
                dict(r)
                for r in db.execute(
                    "SELECT * FROM audit WHERE snapshot=? ORDER BY rowid DESC LIMIT ? OFFSET ?",
                    (sid, limit, offset),
                )
            ]

    history = "/snapshots/{sid}/findings/{finding}/investigations"

    @api.post(history, status_code=201)
    def start_investigation(
        sid: Key, finding: Key, body: InvestigationRequest
    ) -> Report:
        with transaction(path, True) as db:
            provider_name = body.provider or os.environ.get("AI_PROVIDER", "mock")
            if provider_name == "mock":
                return investigate(db, sid, finding, mock, "mock", "fixture-v1")
            if provider_name == "ollama":
                model = os.environ.get("AI_MODEL", "")
                try:
                    provider = Ollama(model)
                except ProviderFailure as exc:
                    raise service.Conflict("Invalid local provider configuration") from exc
                return investigate(db, sid, finding, provider, "ollama", model)
            raise service.Conflict("Unknown provider")

    @api.get(history)
    def investigations(
        sid: Key, finding: Key, limit: Limit = 20, offset: Offset = 0
    ) -> list[Ident]:
        with transaction(path) as db:
            service.lookup(
                db,
                "SELECT x.id FROM findings x JOIN files f ON f.id=x.file WHERE x.id=? AND f.snapshot=?",
                (finding, sid),
            )
            return [
                Ident(id=r[0])
                for r in db.execute(
                    "SELECT id FROM investigations WHERE finding=? ORDER BY rowid DESC LIMIT ? OFFSET ?",
                    (finding, limit, offset),
                )
            ]

    @api.get(history + "/{key}")
    def read_investigation(sid: Key, finding: Key, key: Key) -> Report:
        with transaction(path) as db:
            return report(db, sid, finding, key)

    review_path = "/snapshots/{sid}/findings/{finding}/reviews"

    @api.get(review_path)
    def review_history(
        sid: Key, finding: Key, limit: Limit = 20, offset: Offset = 0
    ) -> list[reviews.Review]:
        with transaction(path) as db:
            return reviews.history(db, sid, finding, limit, offset)

    @api.post(review_path, status_code=201)
    def review(sid: Key, finding: Key, body: reviews.Decision) -> reviews.Review:
        with transaction(path, True) as db:
            return reviews.decide(db, sid, finding, body)

    @api.get("/snapshots/{sid}/scans/{job}/report")
    def report_download(sid: Key, job: Key, fmt: exports.Format = "json") -> Response:
        with transaction(path) as db:
            return exports.export(exports.summary(db, sid, job), fmt)

    @api.get("/snapshots/{sid}/scans/{job}/summary")
    def overview(sid: Key, job: Key) -> dict:
        with transaction(path) as db:
            return exports.summary(db, sid, job)

    @api.get("/evaluation")
    def evaluation() -> dict:
        artifact = Path(__file__).resolve().parents[2] / "evaluation" / "results.json"
        if not artifact.is_file():
            return {"status": "pending"}
        return json.loads(artifact.read_text(encoding="utf8"))

    app.include_router(api)
    ui = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if (ui / "index.html").is_file():
        app.mount("/", StaticFiles(directory=ui, html=True), name="ui")
    return app


app = create_app()
