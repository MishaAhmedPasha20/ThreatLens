"""Local integration test for the launcher's deadline and container removal."""

import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from backend.app.worker import DOCKER, run


def main() -> None:
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(run, "probe", root, root, root)
            time.sleep(2)
            name = (root / "container.txt").read_text()
            info = subprocess.run(
                [*DOCKER, "inspect", "--format", "{{json .HostConfig}}", name],
                check=True,
                capture_output=True,
                timeout=10,
            )
            config = json.loads(info.stdout)
            expected = {
                "NetworkMode": "none",
                "ReadonlyRootfs": True,
                "Privileged": False,
                "NanoCpus": 1000000000,
                "Memory": 1073741824,
                "MemorySwap": 1073741824,
                "PidsLimit": 64,
            }
            if any(config.get(k) != v for k, v in expected.items()):
                raise RuntimeError("Worker limits mismatch")
            if (
                "ALL" not in config["CapDrop"]
                or "no-new-privileges" not in config["SecurityOpt"]
            ):
                raise RuntimeError("Worker privileges mismatch")
            status, _ = future.result()
        remaining = subprocess.run(
            [*DOCKER, "ps", "-aq", "--filter", f"name={name}"],
            check=True,
            capture_output=True,
            timeout=15,
        )
        if status != "timeout" or remaining.stdout.strip():
            raise RuntimeError(status)
        print("Timeout passed, container removed")


if __name__ == "__main__":
    main()
