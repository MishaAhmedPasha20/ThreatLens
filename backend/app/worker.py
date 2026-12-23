"""Trusted, fixed offline jobs. No user-supplied commands or source paths."""

import subprocess as sp
import threading
import time
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from scripts.check_images import DOCKER, IMAGES

LIMIT = 1048576
ARGS = {
    "semgrep": [
        "semgrep",
        "scan",
        "--config=/config.yml",
        "--no-rewrite-rule-ids",
        "--metrics=off",
        "--disable-version-check",
        "--no-git-ignore",
        "--jobs=1",
        "--json",
        "/input",
    ],
    "osv": [
        "scan",
        "source",
        "--offline",
        "--all-packages",
        "--format=json",
        "-r",
        "/input",
    ],
    "probe": ["sleep", "60"],
}
BUSY = "busybox@sha256:5b0da975d434fb4475a57a353c505122dffbe8b066b7414a3a4391e20bc41028"


def command(tool: str, name: str, source: Path, config: Path) -> list[str]:
    image = BUSY if tool == "probe" else IMAGES[tool]
    args = [
        *DOCKER,
        "run",
        "--rm",
        "--name",
        name,
        "--pull=never",
        "--network=none",
        "--read-only",
        "--user=65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--cpus=1",
        "--memory=1g",
        "--memory-swap=1g",
        "--pids-limit=64",
        "--log-driver=none",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=64m",
        "--workdir=/tmp",
        "--env=HOME=/tmp",
        "--env=SEMGREP_SEND_METRICS=off",
        "--env=SEMGREP_ENABLE_VERSION_CHECK=0",
        "--env=OSV_SCANNER_LOCAL_DB_CACHE_DIRECTORY=/cache",
    ]
    if tool != "probe":
        target = (
            "/config.yml" if tool == "semgrep" else "/cache/osv-scalibr/PyPI/all.zip"
        )
        for path, dest in [(source, "/input"), (config, target)]:
            if "," in str(path):
                raise ValueError("Unsupported bind path")
            args.extend(["--mount", f"type=bind,source={path},target={dest},readonly"])
    return [*args, image, *ARGS[tool]]


def drain(pipe: BinaryIO, data: bytearray, overflow: threading.Event) -> None:
    with pipe:
        while chunk := pipe.read(16384):
            room = LIMIT - len(data)
            data.extend(chunk[:room])
            if len(chunk) > room:
                overflow.set()
                return


def run(tool: str, source: Path, config: Path, folder: Path) -> tuple[str, int]:
    name = "threatlens-" + uuid4().hex
    (folder / "container.txt").write_text(name)
    buffers = [bytearray(), bytearray()]
    overflow = threading.Event()
    deadline = time.monotonic() + (6 if tool == "probe" else 120)
    status = "exited"
    with sp.Popen(
        command(tool, name, source, config),
        stdin=sp.DEVNULL,
        stdout=sp.PIPE,
        stderr=sp.PIPE,
    ) as proc:
        threads = [
            threading.Thread(target=drain, args=(pipe, data, overflow))
            for pipe, data in zip((proc.stdout, proc.stderr), buffers)
        ]
        for thread in threads:
            thread.start()
        try:
            while proc.poll() is None:
                if overflow.wait(0.05) or time.monotonic() >= deadline:
                    status = "oversize" if overflow.is_set() else "timeout"
                    break
        finally:
            if proc.poll() is None:
                proc.kill()
                proc.wait()
                try:
                    sp.run(
                        [*DOCKER, "rm", "-f", name],
                        timeout=15,
                        check=True,
                        stdout=sp.DEVNULL,
                    )
                except (OSError, sp.SubprocessError):
                    status = "cleanup_failed"
            for thread in threads:
                thread.join()
            for key, data in zip(("stdout", "stderr"), buffers):
                with (folder / key).open("xb") as file:
                    file.write(data)
    if overflow.is_set() and status == "exited":
        status = "oversize"
    return status, proc.returncode
