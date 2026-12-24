"""Data-minimized synthetic reports. Never include notes, actor, excerpts or raw output."""

import html
import json
import re
from sqlite3 import Connection
from typing import Literal

from fastapi import Response

from backend.app.snapshots import lookup

Format = Literal["json", "md", "html", "sarif"]


def summary(db: Connection, sid: str, job: str) -> dict:
    state = lookup(db, "SELECT state FROM jobs WHERE id=? AND snapshot=?", (job, sid))[
        "state"
    ]
    rows = db.execute(
        """SELECT x.id,f.path,r.tool,x.detail,i.provider,s.disposition suggestion,
    v.disposition decision,v.priority,v.action FROM findings x JOIN runs r ON r.id=x.run JOIN files f ON f.id=x.file
    LEFT JOIN investigations i ON i.rowid=(SELECT max(rowid) FROM investigations WHERE finding=x.id)
    LEFT JOIN suggestions s ON s.investigation=i.id
    LEFT JOIN reviews v ON v.finding=x.id AND v.seq=(SELECT max(seq) FROM reviews WHERE finding=x.id) AND v.investigation=i.id
    WHERE r.job=? ORDER BY x.rowid""",
        (job,),
    )
    findings = []
    for row in rows:
        detail = json.loads(row["detail"])
        path = row["path"]
        if not re.fullmatch(
            r"(?:[a-z-]+[a-d]\.py|dependency-[0-9.]+/requirements\.txt)", path
        ):
            path = "redacted"
        severity = detail.get("severity", "UNKNOWN")
        if severity not in ("INFO", "WARNING", "ERROR", "HIGH", "CRITICAL"):
            severity = "UNKNOWN"
        findings.append(
            {
                "id": row["id"],
                "path": path,
                "tool": row["tool"],
                "severity": severity,
                "provider": row["provider"],
                "suggestion": row["suggestion"],
                "mock": row["suggestion"] if row["provider"] == "mock" else None,
                "decision": row["decision"],
                "priority": row["priority"],
                "action": row["action"],
                "unresolved": row["decision"] in (None, "needs_review"),
            }
        )
    return {
        "scope": "Synthetic development fixtures",
        "job": job,
        "state": state,
        "runs": [
            dict(r)
            for r in db.execute(
                "SELECT tool,status FROM runs WHERE job=? ORDER BY tool", (job,)
            )
        ],
        "findings": findings,
    }


def export(data: dict, fmt: Format) -> Response:
    if fmt == "sarif":
        results = []
        for row in data["findings"]:
            result = {
                "ruleId": row["tool"],
                "level": {
                    "ERROR": "error",
                    "CRITICAL": "error",
                    "HIGH": "error",
                    "INFO": "note",
                }.get(row["severity"], "warning"),
                "message": {"text": "Synthetic scanner observation"},
                "properties": row,
            }
            if row["path"] != "redacted":
                result["locations"] = [
                    {"physicalLocation": {"artifactLocation": {"uri": row["path"]}}}
                ]
            results.append(result)
        body = json.dumps(
            {
                "version": "2.1.0",
                "runs": [
                    {
                        "tool": {"driver": {"name": "ThreatLens"}},
                        "invocations": [
                            {"executionSuccessful": data["state"] == "completed"}
                        ],
                        "properties": {
                            k: v for k, v in data.items() if k != "findings"
                        },
                        "results": results,
                    }
                ],
            },
            indent=2,
        )
    elif fmt == "json":
        body = json.dumps(data, indent=2)
    else:
        lines = [
            "ThreatLens | Synthetic development fixtures",
            f"Job {data['job']} | {data['state']}",
        ]
        lines.extend(f"{r['tool']} | {r['status']}" for r in data["runs"])
        lines.append(f"Observations recorded: {len(data['findings'])}")
        for row in data["findings"]:
            lines.append(
                " | ".join(
                    f"{k}={v if v is not None else 'pending'}" for k, v in row.items()
                )
            )
        text = "\n".join(lines)
        body = (
            "\n".join("    " + line for line in text.splitlines())
            if fmt == "md"
            else (
                '<!doctype html><meta charset="utf-8"><title>ThreatLens synthetic report</title><pre>'
                + html.escape(text)
                + "</pre>"
            )
        )
    return Response(
        body,
        media_type={"html": "text/html", "md": "text/markdown"}.get(
            fmt, "application/json"
        ),
        headers={
            "Content-Disposition": f'attachment; filename="threatlens.{fmt}"',
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "default-src 'none'",
            "Cache-Control": "no-store",
        },
    )
