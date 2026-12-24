"""Offline initialization checks. Run with python -I scripts/check_workspace.py."""

import re
import sqlite3
import subprocess
from contextlib import ExitStack
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
DOCS = (
    "AGENTS.md", "PROJECT_CONTEXT.md", "PROGRESS.md", "CHANGELOG.md",
    "README.md", "SECURITY.md", "docs/ARCHITECTURE.md", "docs/DATABASE.md",
    "docs/WINDOWS_SETUP.md", "docs/MILESTONES.md",
    "docs/M1_LAB.md", "docs/M2_LAB.md", "docs/M3_LAB.md",
    "docs/DASHBOARD.md", "docs/EVALUATION.md", "docs/PORTFOLIO.md", "RELEASE_NOTES.md", "docs/DEPENDENCIES.md",
)


def main() -> None:
    for name in DOCS:
        path = ROOT / name
        body = path.read_text(encoding="utf-8-sig")
        if not body.startswith("# ") or body.count("\x60\x60\x60") % 2:
            raise ValueError(f"Check heading or fenced blocks in {name}")
        for link in re.findall(r"\]\(([^)]+)\)", body):
            if "://" not in link and not link.startswith("#"):
                target = (path.parent / link.split("#")[0]).resolve()
                if not target.is_relative_to(ROOT) or not target.is_file():
                    raise ValueError(f"Invalid local link in {name}: {link}")
    print(f"Checked {len(DOCS)} documents and local file links")

    private = (
        ".env", ".env.local", "backend/.venv/bin/python", "frontend/node_modules/a",
        ".threatlens/input.py", "snapshots/source.py", "results.sarif",
        ".threatlens/backend/evidence.sqlite3", ".threatlens/backend/attempts/run/stdout",
        "scan-results/run.json", "local.sqlite3-wal", "private.key", "logs/a.log",
        "fixtures/curated/.env", "evaluation/curated/private.pem",
    )
    public = (
        ".env.example", "fixtures/labels/cases.json", "fixtures/curated/demo.sarif",
        "evaluation/curated/demo.sarif", "evaluation/held-out/labels.json",
        "backend/app/main.py", "frontend/src/main.tsx",
        "docs/demo/example.sarif", "evaluation/results.json", "frontend/package-lock.json",
    )
    # GitHub source archives omit .git. Test the shipped rules in isolation.
    with ExitStack() as stack:
        worktree = ROOT
        if not (ROOT / ".git").exists():
            worktree = Path(stack.enter_context(TemporaryDirectory()))
            (worktree / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
            subprocess.run(["git", "init", "--quiet"], cwd=worktree, check=True)
        for path in private + public:
            status = subprocess.run(
                ["git", "check-ignore", "--no-index", "--quiet", "--", path], check=False, cwd=worktree,
            ).returncode
            if status != (0 if path in private else 1):
                raise RuntimeError(f"Unexpected Git ignore result for {path}: {status}")
    print(f"Checked {len(private) + len(public)} Git paths")

    db = sqlite3.connect(":memory:")
    try:
        db.execute("CREATE VIRTUAL TABLE sample USING fts5(body)")
        db.executemany("INSERT INTO sample VALUES (?)", [("lens",), ("other",)])
        rows = db.execute("SELECT body FROM sample WHERE sample MATCH ?", ("lens",))
        if rows.fetchall() != [("lens",)]:
            raise RuntimeError("Unexpected FTS5 result")
        print(f"SQLite {sqlite3.sqlite_version} FTS5 search passed")
    finally:
        db.close()


if __name__ == "__main__":
    main()
