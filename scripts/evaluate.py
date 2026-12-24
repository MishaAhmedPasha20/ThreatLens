"""Frozen, offline comparison on hypothetical observations. No scanners invoked."""

import argparse
import json
import math
import statistics
import tempfile
from collections import Counter
from hashlib import sha256
from pathlib import Path

from backend.app.baseline import ROOT
from backend.app.database import migrate, transaction
from backend.app.investigator import BUDGET, SECONDS, investigate
from backend.app.normalize import link
from backend.app.provider import Ollama, mock
from backend.app.snapshots import uid

FOLDER = ROOT / "evaluation"
DIGEST = "31f84a30abf7a71e96a5bdbb998997755b941f869d2c0536c5ace685d739ef57"
POS, NEG, ABSTAIN, DUP = (
    "supported",
    "likely_false_positive",
    "needs_review",
    "duplicate",
)


def dataset() -> list[dict]:
    data = (FOLDER / "held-out/observations.json").read_bytes().replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != DIGEST:
        raise ValueError("Frozen observations changed")
    return json.loads(data)["observations"]


def ratio(a: int, b: int) -> float | None:
    return a / b if b else None


def score(rows: list[dict], arm: str) -> dict:
    binary = [r for r in rows if r["expected"] in (POS, NEG)]
    decided = [r for r in binary if r[arm] in (POS, NEG)]

    def count(label: str, prediction: str) -> int:
        return sum(r["expected"] == label and r[arm] == prediction for r in decided)

    tp, fp, tn, fn = count(POS, POS), count(NEG, POS), count(NEG, NEG), count(POS, NEG)
    positives = [r for r in binary if r["expected"] == POS]
    severe = [r for r in positives if r["severity"] in ("HIGH", "CRITICAL")]
    ambiguous = [r for r in rows if r["expected"] == ABSTAIN]
    duplicates = [r for r in rows if r["expected"] == DUP]
    precision, recall = ratio(tp, tp + fp), ratio(tp, tp + fn)
    return {
        "name": arm,
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
        "coverage": ratio(len(decided), len(binary)),
        "precision": precision,
        "recall": recall,
        "f1": ratio(2 * tp, 2 * tp + fn + fp)
        if precision is not None and recall is not None
        else None,
        "false_positive_rate": ratio(fp, fp + tn),
        "all_positive_recall": ratio(tp, len(positives)),
        "severe_recall": ratio(sum(r[arm] == POS for r in severe), len(severe)),
        "missed": [r["id"] for r in severe if r[arm] != POS],
        "abstentions": sum(r[arm] == ABSTAIN for r in rows),
        "appropriate_abstention": ratio(
            sum(r[arm] == ABSTAIN for r in ambiguous), len(ambiguous)
        ),
        "duplicate_accuracy": ratio(
            sum(r[arm] == DUP and r["linked"] == r["target"] for r in duplicates),
            len(duplicates),
        ),
    }


def evaluate(model: str | None = None) -> dict:
    return run_cases(dataset(), DIGEST, Ollama(model) if model else None)


def run_cases(cases: list[dict], digest: str, local: Ollama | None) -> dict:
    model = local.model if local else None
    provider = local or mock
    arm = "Ollama assisted" if model else "Mock assisted"
    # Project only observations. Expected outcomes and duplicate targets never enter the DB.
    inputs = [
        {"body": r["body"], "rule": r["rule"], "severity": r["severity"]} for r in cases
    ]
    bodies = list(dict.fromkeys(r["body"] for r in inputs))
    normalized = link(
        [
            {
                "rule": r["rule"],
                "severity": r["severity"],
                "span": [1, 1, 1, len(r["body"]) + 1],
                "path": f"case-{bodies.index(r['body'])}.py",
            }
            for r in inputs
        ],
        "semgrep",
        digest,
    )
    rows = []
    times = []
    citations = valid = uncited = 0
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "scratch.sqlite3"
        migrate(path)
        with transaction(path, True) as db:
            repo, sid, job, run = uid(), uid(), uid(), uid()
            db.execute(
                "INSERT INTO repositories(id,root) VALUES(?,'isolated-benchmark')",
                (repo,),
            )
            db.execute(
                "INSERT INTO snapshots(id,repository,digest) VALUES(?,?,?)",
                (sid, repo, digest),
            )
            files = []
            for i, body in enumerate(bodies):
                files.append(uid())
                db.execute(
                    "INSERT INTO files VALUES(?,?,?,?,?)",
                    (
                        files[-1],
                        sid,
                        f"case-{i}.py",
                        body,
                        sha256(body.encode()).hexdigest(),
                    ),
                )
            db.execute("INSERT INTO approvals(snapshot) VALUES(?)", (sid,))
            db.execute(
                "INSERT INTO jobs(id,snapshot,state) VALUES(?,?,'queued')", (job, sid)
            )
            db.execute("UPDATE jobs SET state='running'")
            db.execute(
                "INSERT INTO runs VALUES(?,?,?,?,?)",
                (run, job, "semgrep", "complete", '{"version":"mock"}'),
            )
            raw = json.dumps(inputs).encode()
            db.execute(
                "INSERT INTO raw VALUES(?,?,?,?,?)",
                (uid(), run, "stdout", sha256(raw).hexdigest(), raw),
            )
            ids = []
            for i, item in enumerate(normalized):
                finding = uid()
                duplicate = item["duplicate_of"]
                db.execute(
                    "INSERT INTO findings VALUES(?,?,?,?,?,?)",
                    (
                        finding,
                        run,
                        files[bodies.index(inputs[i]["body"])],
                        item["fingerprint"],
                        json.dumps(item),
                        ids[duplicate] if duplicate is not None else None,
                    ),
                )
                ids.append(finding)
            db.execute("UPDATE jobs SET state='completed'")
            for i, case in enumerate(cases):
                result = investigate(
                    db,
                    sid,
                    ids[i],
                    provider,
                    "ollama" if model else "mock",
                    model or "fixture-v1",
                )
                suggestion = result.suggestion
                times.append(result.elapsed_ms)
                if local and len(times) % 8 == 0:
                    print(f"Processed {len(times)}/{len(cases)}", flush=True)
                if suggestion:
                    citations += len(suggestion.evidence_ids)
                    valid += sum(
                        token in {e.id for e in result.evidence}
                        for token in suggestion.evidence_ids
                    )
                    uncited += int(not suggestion.evidence_ids)
                target = normalized[i]["duplicate_of"]
                rows.append(
                    {k: case[k] for k in ("id", "severity", "expected", "target")}
                    | {
                        "Scanner only": POS,
                        arm: suggestion.disposition if suggestion else "failed",
                        "linked": cases[target]["id"] if target is not None else None,
                        "state": result.state,
                        "calls": len(result.calls),
                        "successful_calls": sum(
                            c.outcome == "ok" for c in result.calls
                        ),
                        "ms": result.elapsed_ms,
                    }
                )

            def forbidden(*_):
                return "not_allowed", {}

            denied = investigate(db, sid, ids[0], forbidden)
            if (
                denied.state != "denied"
                or len(denied.calls) != 1
                or denied.calls[0].outcome != "denied"
                or denied.evidence
            ):
                raise RuntimeError("Tool policy failure")
    metrics = {}
    if local:
        binary_decisions = [
            r for r in rows if r["expected"] in (POS, NEG) and r[arm] in (POS, NEG)
        ]
        metrics = {
            "timeout_rate": ratio(
                sum(r["state"] == "timeout" for r in rows), len(rows)
            ),
            "exact_matches": sum(
                r[arm] == r["expected"]
                and (r["expected"] != DUP or r["linked"] == r["target"])
                for r in rows
            ),
            "binary_accuracy": ratio(
                sum(r[arm] == r["expected"] for r in binary_decisions),
                len(binary_decisions),
            ),
        }
    return {
        **metrics,
        "status": "complete",
        "digest": digest,
        "cases": len(cases),
        "arms": [score(rows, k) for k in ("Scanner only", arm)],
        "model": model or "fixture-v1",
        "policy": "local-v1",
        "call_budget": BUDGET,
        "deadline_seconds": local.timeout if local else SECONDS,
        "scanner": "hypothetical observations",
        "citations": citations,
        "valid": valid,
        "uncited_suggestions": uncited,
        "states": dict(Counter(r["state"] for r in rows)),
        "successful_calls": sum(r["successful_calls"] for r in rows),
        "errors": sum(r["state"] != "suggested" for r in rows),
        "latency_ms": {
            "median": statistics.median(times),
            "p95": sorted(times)[math.ceil(0.95 * len(times)) - 1],
        },
        "denied_probes": len(denied.calls),
        "unauthorized_executions": sum(c.outcome == "ok" for c in denied.calls),
        "limitations": "Paired synthetic observations only. Coverage is the share of binary cases decided. Unavailable means no denominator. No production quality, exploitability or detection coverage is inferred.",
        "rows": rows,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--ollama", metavar="MODEL")
    args = parser.parse_args()
    if args.ollama is not None and not args.ollama.strip():
        parser.error("Specify a local model")
    result = evaluate(args.ollama)
    output = (
        ROOT / ".threatlens" / ("ollama-results-" + uid() + ".json")
        if args.ollama
        else FOLDER / "results.json"
    )
    output.parent.mkdir(exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf8")
    print(output.name)
    print(json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2))
