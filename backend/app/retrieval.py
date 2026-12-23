"""Bound literal FTS searches to an approved snapshot or curated guidance."""

from sqlite3 import Connection

from backend.app.snapshots import approved


def search(
    db: Connection, query: str, limit: int, snapshot: str | None = None
) -> list[dict]:
    phrase = '"' + query.replace('"', '""') + '"'
    if snapshot is None:
        sql = """SELECT g.* FROM references_fts JOIN guidance g ON g.id=references_fts.reference_id
        WHERE references_fts MATCH ? ORDER BY rank,g.id LIMIT ?"""
        params = (phrase, limit)
    else:
        approved(db, snapshot)
        sql = """SELECT f.* FROM excerpts JOIN files f ON f.id=excerpts.file_id
        WHERE excerpts MATCH ? AND f.snapshot=? ORDER BY rank,f.path LIMIT ?"""
        params = (phrase, snapshot, limit)
    return [dict(row) for row in db.execute(sql, params)]
