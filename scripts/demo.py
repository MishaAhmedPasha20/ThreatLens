"""Run the approved fixture once, then exercise the production UI locally."""

import subprocess
import threading
import time
from pathlib import Path
from tempfile import TemporaryDirectory

import uvicorn

from backend.app.api import create_app
from backend.app.database import DB, migrate, transaction
from backend.app.jobs import consume
from backend.app.snapshots import ALLOWED, CASES, approve, enqueue, register, snapshot


def main() -> None:
    with TemporaryDirectory(dir=DB.parent.parent) as tmp:
        path = Path(tmp) / "demo.sqlite3"
        migrate(path)
        with transaction(path, True) as db:
            sid = snapshot(db, register(db, ALLOWED))
            approve(db, sid, CASES)
            enqueue(db, sid)
        if consume(path) != "completed":
            raise RuntimeError("Check offline scanner prerequisites")
        server = uvicorn.Server(
            uvicorn.Config(
                create_app(path),
                host="127.0.0.1",
                port=8000,
                proxy_headers=False,
                access_log=False,
            )
        )
        thread = threading.Thread(target=server.run, daemon=True)
        thread.start()
        try:
            for _ in range(100):
                if server.started:
                    break
                time.sleep(0.1)
            if not server.started:
                raise RuntimeError("Stop the existing server on port 8000")
            subprocess.run(
                ["node", "browser.mjs"],
                cwd=Path(__file__).resolve().parents[1] / "frontend",
                check=True,
                timeout=180,
            )
        finally:
            server.should_exit = True
            thread.join(10)


if __name__ == "__main__":
    main()
