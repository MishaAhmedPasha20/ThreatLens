"""Strict adapters for the pinned synthetic baseline only."""

import json
import math
import re
from hashlib import sha256
from typing import Any

from backend.app.worker import LIMIT
from scripts.check_images import EXPECTED


def require(condition: bool) -> None:
    if not condition:
        raise ValueError("Invalid or incomplete scanner evidence")


def unique(pairs: list[tuple[str, Any]]) -> dict:
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def finite(text: str) -> float:
    number = float(text)
    require(math.isfinite(number))
    return number


def scoped(value: str, inputs: dict) -> str:
    require(
        isinstance(value, str) and value.startswith("/input/") and value[7:] in inputs
    )
    return value[7:]


def semgrep(doc: dict, inputs: dict) -> list[dict]:
    require(doc["version"] == EXPECTED["semgrep"] and doc["errors"] == [])
    scanned = doc["paths"]["scanned"]
    require(
        isinstance(scanned, list)
        and sorted(scanned) == sorted("/input/" + p for p in inputs)
    )
    rows = []
    for item in doc["results"]:
        path = scoped(item["path"], inputs)
        require(
            item["check_id"] == "synthetic-marker"
            and item["extra"]["severity"] == "INFO"
        )
        span = [item[key][k] for key in ("start", "end") for k in ("line", "col")]
        require(all(type(n) is int and 0 < n <= 65536 for n in span))
        require(span[0] == span[2] == 1 and span[1] < span[3])
        rows.append(
            {"path": path, "rule": item["check_id"], "span": span, "severity": "INFO"}
        )
    return rows


def osv(doc: dict, inputs: dict, stderr: bytes) -> list[dict]:
    require(
        b"Loaded PyPI local db from /cache/osv-scalibr/PyPI/all.zip"
        in stderr.splitlines()
    )
    rows = []
    seen = set()
    for result in doc["results"]:
        path = scoped(result["source"]["path"], inputs)
        require(result["source"]["type"] == "lockfile" and path not in seen)
        seen.add(path)
        packages = result["packages"]
        require(isinstance(packages, list) and len(packages) == 1)
        entry = packages[0]
        package = entry["package"]
        version = package["version"]
        require(
            package["name"] == "fictional-lens-example"
            and package["ecosystem"] == "PyPI"
        )
        require(
            version in ("1.9.0", "2.0.0")
            and path == f"dependency-{version}/requirements.txt"
        )
        advisories = entry.get("vulnerabilities", [])
        require(isinstance(advisories, list) and len(advisories) <= 256)
        for advisory in advisories:
            key = advisory["id"]
            require(bool(re.fullmatch("[A-Za-z0-9._-]{1,128}", key)))
            rows.append(
                {
                    "path": path,
                    "advisory": key,
                    "ecosystem": "PyPI",
                    "package": package["name"],
                    "version": version,
                }
            )
    require(seen == set(inputs))
    return rows


def link(rows: list[dict], tool: str, snapshot: str) -> list[dict]:
    first = {}
    result = []
    for index, row in enumerate(rows):
        identity = {k: v for k, v in row.items() if k != "severity"}
        canonical = json.dumps(
            [1, snapshot, tool, identity], sort_keys=True, separators=(",", ":")
        )
        digest = sha256(canonical.encode()).hexdigest()
        result.append(
            dict(
                **row,
                tool=tool,
                index=index,
                fingerprint=digest,
                duplicate_of=first.get(canonical),
            )
        )
        first.setdefault(canonical, index)
    return result


def normalize(record: dict, raw: bytes, stderr: bytes) -> list[dict]:
    require(0 < len(raw) <= LIMIT and len(stderr) <= LIMIT and bool(record["inputs"]))
    doc = json.loads(
        raw.decode("utf8"),
        object_pairs_hook=unique,
        parse_float=finite,
        parse_constant=finite,
    )
    require(
        isinstance(doc, dict)
        and isinstance(doc["results"], list)
        and len(doc["results"]) <= 256
    )
    require(doc.get("errors", []) == [])
    tool = record["tool"]
    if tool == "semgrep":
        require(record["exit"] == 0)
        rows = semgrep(doc, record["inputs"])
    else:
        require(tool == "osv")
        rows = osv(doc, record["inputs"], stderr)
        require(record["exit"] == int(bool(rows)))
    return link(rows, tool, record["snapshot"])
