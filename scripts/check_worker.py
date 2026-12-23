"""Windows Docker Desktop smoke test. Only fixed BusyBox commands and inert data."""

import subprocess
import tempfile
from pathlib import Path
from uuid import uuid4

DOCKER = ["docker", "--context", "desktop-linux"]
IMAGE = (
    "busybox@sha256:5b0da975d434fb4475a57a353c505122dffbe8b066b7414a3a4391e20bc41028"
)


def main() -> None:
    with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]) as folder:
        marker = Path(folder) / "marker"
        marker.write_bytes(b"synthetic")

        def probe(*args: str, denied: bool = False) -> str:
            name = "threatlens-test-" + uuid4().hex
            command = [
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
                "--cpus=0.5",
                "--memory=64m",
                "--memory-swap=64m",
                "--pids-limit=32",
                "--tmpfs=/tmp:rw,noexec,nosuid,nodev,size=8m",
                "--mount",
                f"type=bind,source={folder},target=/input,readonly",
                IMAGE,
                *args,
            ]
            try:
                result = subprocess.run(
                    command, check=False, capture_output=True, timeout=30, text=True
                )
            except subprocess.TimeoutExpired:
                subprocess.run([*DOCKER, "rm", "-f", name], timeout=10, check=True)
                raise
            if denied:
                if (
                    result.returncode != 1
                    or "Read-only file system" not in result.stderr
                ):
                    raise RuntimeError((args, result.returncode, result.stderr))
            else:
                result.check_returncode()
            return result.stdout.strip()

        if probe("cat", "/input/marker") != "synthetic" or probe("id", "-u") != "65534":
            raise RuntimeError("Unexpected mount or user")
        probe("touch", "/tmp/test")
        probe("touch", "/input/test", denied=True)
        probe("touch", "/test", denied=True)
        if probe("ls", "/sys/class/net") != "lo":
            raise RuntimeError("Unexpected network interfaces")
        status = dict(
            line.split(":", 1)
            for line in probe("cat", "/proc/self/status").splitlines()
            if ":" in line
        )
        if (
            any(int(status[field], 16) for field in ("CapEff", "CapPrm", "CapBnd"))
            or int(status["NoNewPrivs"]) != 1
        ):
            raise RuntimeError("Unexpected privileges")
        if "/var/run/docker.sock" in probe("cat", "/proc/self/mountinfo"):
            raise RuntimeError("Unexpected daemon mount")
        limits = probe(
            "cat",
            "/sys/fs/cgroup/memory.max",
            "/sys/fs/cgroup/pids.max",
            "/sys/fs/cgroup/cpu.max",
        )
        if limits.split() != ["67108864", "32", "50000", "100000"]:
            raise RuntimeError(limits)
        print("Passed mount, user, scratch, write denials, loopback and cgroup limits")


if __name__ == "__main__":
    main()
