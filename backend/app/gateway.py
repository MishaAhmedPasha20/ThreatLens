"""Server-side tool scope. No dispatch by attribute or provider-supplied code."""

import json
from hashlib import sha256
from sqlite3 import Connection, Row

from backend.app.retrieval import search
from backend.app.snapshots import uid
from backend.app.triage import (
    TOOLS,
    FindingArgs,
    GuidanceArgs,
    PackageArgs,
    SourceArgs,
    Submission,
    Suggestion,
)


class Denied(Exception):
    pass


def require(condition: bool) -> None:
    if not condition:
        raise Denied


class Gateway:
    def __init__(self, db: Connection, row: Row):
        self.db = db
        self.row = row
        self.evidence: dict[str, dict] = {}
        self.used = 0

    def call(self, seq: int, tool: str, args: dict) -> list[dict] | Suggestion:
        require(tool in TOOLS and type(args) is dict)
        require(len(json.dumps(args, allow_nan=False).encode()) <= 4096)
        request = TOOLS[tool].model_validate(args)
        r = self.row
        detail = json.loads(r["detail"])
        values = []
        if isinstance(request, FindingArgs):
            require(request.finding_id == r["id"])
            values = [
                (
                    "finding",
                    r["id"],
                    {
                        "tool": r["tool"],
                        "file": r["file"],
                        "rule": detail.get("rule"),
                        "duplicate_of": r["duplicate_of"],
                    },
                )
            ]
        elif isinstance(request, SourceArgs):
            require(request.file_id == r["file"])
            require(
                sha256(r["body"].encode()).hexdigest() == r["digest"]
                and len(r["body"].splitlines()) == 1
            )
            values = [("source", r["file"], {"body": r["body"], "line": 1})]
        elif isinstance(request, GuidanceArgs):
            values = [
                ("guidance", item["id"], item)
                for item in search(self.db, request.query, request.limit)
            ]
        elif isinstance(request, PackageArgs):
            require(r["tool"] == "osv" and request.package_id == r["id"])
            values = [
                (
                    "dependency",
                    r["id"],
                    {
                        k: detail[k]
                        for k in ("package", "version", "ecosystem", "advisory")
                    },
                )
            ]
        elif isinstance(request, Submission):
            result = request.result
            ids = set(result.evidence_ids)
            require(
                result.finding_id == r["id"]
                and len(ids) == len(result.evidence_ids)
                and ids <= self.evidence.keys()
            )
            kinds = {self.evidence[key]["kind"] for key in ids}
            require(
                {"finding", "dependency" if r["tool"] == "osv" else "source"} <= kinds
            )
            if result.disposition == "duplicate":
                require(r["duplicate_of"] is not None)
            elif result.disposition != "needs_review":
                require(
                    result.disposition == "likely_false_positive"
                    and r["tool"] == "semgrep"
                    and detail.get("rule") == "synthetic-marker"
                    and r["body"].strip() == "password = 'DUMMY_ONLY_NEVER_VALID'"
                )
            return result
        else:
            raise Denied
        batch = []
        for kind, origin, data in values:
            encoded = json.dumps(data, sort_keys=True, allow_nan=False).encode()
            self.used += len(encoded)
            require(len(encoded) <= 2048 and self.used <= 8192)
            key = uid()
            self.evidence[key] = {
                "seq": seq,
                "kind": kind,
                "origin": origin,
                "digest": sha256(encoded).hexdigest(),
            }
            batch.append({"id": key, "data": data})
        return batch
