"""SQLite transactions and programmatic Alembic upgrades."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine
from sqlalchemy.engine import URL

from backend.app.baseline import ROOT

DB = ROOT / ".threatlens" / "backend" / "evidence.sqlite3"


def migrate(path: Path = DB) -> None:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    config = Config()
    config.set_main_option(
        "script_location", str(Path(__file__).resolve().parents[1] / "migrations")
    )
    engine = create_engine(URL.create("sqlite", database=str(path)))
    try:
        # SQLite cannot toggle foreign_keys inside a transaction. Alembic table
        # rebuilds need it disabled temporarily; verify every relation before
        # committing so a migration cannot leave a broken database behind.
        with engine.connect() as conn:
            conn.exec_driver_sql("PRAGMA foreign_keys=OFF")
            conn.commit()
            with conn.begin():
                conn.exec_driver_sql("BEGIN IMMEDIATE")
                config.attributes["connection"] = conn
                command.upgrade(config, "head")
                violations = conn.exec_driver_sql("PRAGMA foreign_key_check").fetchall()
                if violations:
                    raise sqlite3.IntegrityError(
                        f"Migration produced {len(violations)} foreign-key violations"
                    )
    finally:
        engine.dispose()


@contextmanager
def transaction(path: Path, write: bool = False) -> Iterator[sqlite3.Connection]:
    db = sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)
    try:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA recursive_triggers=ON")
        db.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        with db:
            yield db
    finally:
        db.close()


if __name__ == "__main__":
    migrate()
