"""Fixed offline scanner image checks. No host inputs or credentials."""

import subprocess
from uuid import uuid4

DOCKER = ["docker", "--context", "desktop-linux"]
IMAGES = {
    "semgrep": "semgrep/semgrep@sha256:2408c330d17e5454690bb878ecbe48161ca20dca131c763128f0dc4b01e27d40",
    "osv": "ghcr.io/google/osv-scanner@sha256:d643fe87a1690564aad3675d994a2b602b03ac8284f54ee832b2222d0c0c2612",
}


EXPECTED = {"semgrep": "1.189.0", "osv": "osv-scanner version: 2.8.1"}


def version(tool: str) -> str:
    image = IMAGES[tool]
    name = "threatlens-version-" + uuid4().hex
    args = ["semgrep", "--version"] if tool == "semgrep" else ["--version"]
    command = [
        *DOCKER,
        "run",
        "--rm",
        "--pull=never",
        "--name",
        name,
        "--network=none",
        "--read-only",
        "--user=65534:65534",
        "--cap-drop=ALL",
        "--security-opt=no-new-privileges",
        "--cpus=0.5",
        "--memory=512m",
        "--memory-swap=512m",
        "--pids-limit=32",
        "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=32m",
        "--workdir=/tmp",
        "--env=HOME=/tmp",
        "--env=SEMGREP_SEND_METRICS=off",
        "--env=SEMGREP_ENABLE_VERSION_CHECK=0",
        image,
        *args,
    ]
    try:
        return subprocess.run(
            command, timeout=45, check=True, stdout=subprocess.PIPE, text=True
        ).stdout.strip()
    except subprocess.TimeoutExpired:
        subprocess.run([*DOCKER, "rm", "-f", name], timeout=10, check=True)
        raise


def main() -> None:
    failed = False
    for tool in IMAGES:
        try:
            output = version(tool)
            print(tool, output)
            failed |= output.splitlines()[:1] != [EXPECTED[tool]]
        except subprocess.SubprocessError as error:
            print(tool, error)
            failed = True
    if failed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
