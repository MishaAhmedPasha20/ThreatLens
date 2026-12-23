"""Opt-in live smoke test with a private disposable database and cached workers."""

from pathlib import Path
from tempfile import TemporaryDirectory

from fastapi.testclient import TestClient

from backend.app.api import create_app
from backend.app.database import DB, migrate
from backend.app.jobs import consume
from backend.app.snapshots import ALLOWED


def main() -> None:
    with TemporaryDirectory(dir=DB.parent.parent) as directory:
        path = Path(directory) / "integration.sqlite3"
        migrate(path)
        with TestClient(
            create_app(path),
            base_url="http://127.0.0.1:8000",
            client=("127.0.0.1", 8765),
        ) as client:

            def post(route: str, body: dict) -> dict:
                return (
                    client.post("/api/v1" + route, json=body).raise_for_status().json()
                )

            repo = post("/repositories", {"root": ALLOWED})
            snapshot = post("/repositories/" + repo["id"] + "/snapshots", {})
            url = "/snapshots/" + snapshot["id"]
            post(url + "/approvals", {"digest": snapshot["digest"]})
            job = post(url + "/scans", {})
            state = consume(path)
            prefix = "/api/v1" + url
            scan = prefix + "/scans/" + job["id"]
            runs = client.get(scan + "/runs").raise_for_status().json()
            print(state, [(r["tool"], r["status"], r["count"]) for r in runs])
            if state != "completed" or {r["tool"]: r["count"] for r in runs} != {
                "semgrep": 1,
                "osv": 0,
            }:
                raise RuntimeError("Unexpected scanner results")
            findings = client.get(scan + "/findings").raise_for_status().json()
            if len(findings) != 1:
                raise RuntimeError("Unexpected findings")
            evidence = (
                client.get(prefix + "/findings/" + findings[0]["id"] + "/evidence")
                .raise_for_status()
                .json()
            )
            hits = (
                client.get(prefix + "/excerpts?q=DUMMY_ONLY_NEVER_VALID")
                .raise_for_status()
                .json()
            )
            if not hits or evidence["source"] != hits[0] or evidence["size"] <= 0:
                raise RuntimeError("Evidence scope mismatch")
            print(
                "Verified approval, queue, both runs, raw reference and first ranked excerpt"
            )
            history = url + "/findings/" + findings[0]["id"] + "/investigations"
            report = post(history, {})
            stored = (
                client.get("/api/v1" + history + "/" + report["id"])
                .raise_for_status()
                .json()
            )
            if (
                report != stored
                or report["provider"] != "mock"
                or report["state"] != "suggested"
                or report["suggestion"]["disposition"] != "likely_false_positive"
                or not report["suggestion"]["review_required"]
                or set(report["suggestion"]["evidence_ids"])
                != {e["id"] for e in report["evidence"]}
            ):
                raise RuntimeError("Unexpected mock report")
            print("Verified mock triage, scoped citations, history and required review")


if __name__ == "__main__":
    main()
