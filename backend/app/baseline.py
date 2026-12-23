"""Run only the approved development snapshot."""

import json
import shutil
import tempfile
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path
from uuid import uuid4
from zipfile import BadZipFile

from backend.app.normalize import normalize
from backend.app.worker import ARGS, run
from scripts.check_advisories import ARCHIVE, SHA256, verify
from scripts.check_images import EXPECTED, IMAGES

ROOT = Path(__file__).resolve().parents[2]
CASES = "240f4ea4bfec77cfc8fdb517ab46d316eae8217d4e0001f8ffe4479a45f59028"
RULE = "eee1cf3bcae77eaac2ffd291dd3d4dcae41777bfdf4e4a88fbd95f2547fbf928"
STORE = ROOT / ".threatlens" / "runs"


def pinned(path: Path, digest: str) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(65537).replace(b"\r\n", b"\n")
    if sha256(data).hexdigest() != digest:
        raise ValueError("Input changed")
    return data


def stage(tool: str, tmp: Path) -> tuple[Path, Path]:
    cases = json.loads(pinned(ROOT / "fixtures/development/cases.json", CASES))["cases"]
    source = tmp / "input"
    source.mkdir()
    config = tmp / "config"
    if tool == "semgrep":
        config.write_bytes(pinned(ROOT / "scanner-configs/marker.yml", RULE))
        for case in cases:
            if "excerpt" in case:
                (source / (case["id"] + ".py")).write_bytes(
                    (case["excerpt"] + "\n").encode()
                )
    elif tool == "osv":
        verify()
        shutil.copyfile(ARCHIVE, config)
        verify(config)
        for case in cases:
            if case["topic"] == "dependency":
                folder = source / case["id"]
                folder.mkdir()
                (folder / "requirements.txt").write_bytes(
                    f"{case['package']}=={case['version']}\n".encode()
                )
    else:
        raise ValueError("Unknown worker")
    return source, config


def timestamp() -> str:
    return datetime.now(UTC).isoformat()


def attempt(tool: str, root: Path) -> dict:
    folder = root / tool
    folder.mkdir()
    record = {
        "tool": tool,
        "image": IMAGES[tool],
        "version": EXPECTED[tool],
        "args": ARGS[tool],
        "snapshot": CASES,
        "config": RULE if tool == "semgrep" else SHA256,
        "start": timestamp(),
        "status": "preflight_failed",
    }
    try:
        with tempfile.TemporaryDirectory(dir=root) as tmp:
            source, config = stage(tool, Path(tmp))
            record["inputs"] = {
                p.relative_to(source).as_posix(): sha256(p.read_bytes()).hexdigest()
                for p in source.rglob("*")
                if p.is_file()
            }
            record["status"] = "launch_failed"
            record["status"], record["exit"] = run(tool, source, config, folder)
    except (OSError, ValueError, BadZipFile) as exc:
        record["error"] = type(exc).__name__
        if record["status"] == "exited":
            record["status"] = "staging_cleanup_failed"
    record["end"] = timestamp()
    record["raw"] = {}
    for key in ("stdout", "stderr"):
        if (folder / key).exists():
            data = (folder / key).read_bytes()
            record["raw"][key] = {
                "bytes": len(data),
                "sha256": sha256(data).hexdigest(),
            }
    if record["status"] == "exited":
        record["status"] = "scanner_failed"
        if record["exit"] in ((0, 1) if tool == "osv" else (0,)):
            try:
                rows = normalize(
                    record,
                    (folder / "stdout").read_bytes(),
                    (folder / "stderr").read_bytes(),
                )
            except (
                KeyError,
                IndexError,
                TypeError,
                ValueError,
                RecursionError,
                AttributeError,
            ):
                record["status"] = "invalid_or_incomplete"
            else:
                with (folder / "findings.json").open("x") as out:
                    json.dump(rows, out, indent=2)
                record.update(
                    status="complete",
                    count=len(rows),
                    duplicates=sum(r["duplicate_of"] is not None for r in rows),
                )
    with (folder / "run.json").open("x") as out:
        json.dump(record, out, indent=2)
    return record


def main() -> None:
    root = STORE / uuid4().hex
    root.mkdir(mode=0o700, parents=True)
    print(root.name)
    failed = False
    for tool in IMAGES:
        record = attempt(tool, root)
        print(tool, record["status"], record.get("exit"), record.get("count"))
        failed |= record["status"] != "complete"
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
