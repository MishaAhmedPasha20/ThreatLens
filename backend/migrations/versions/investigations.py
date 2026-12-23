"""Append-only mock investigation records."""

from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    op.execute("""CREATE TABLE investigations(
    id TEXT PRIMARY KEY NOT NULL, finding TEXT NOT NULL REFERENCES findings,
    provider TEXT NOT NULL CHECK(provider='mock'), model TEXT NOT NULL, policy TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('suggested','denied','timeout','exhausted','failed')),
    elapsed_ms INTEGER NOT NULL CHECK(elapsed_ms>=0), created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    op.execute("CREATE INDEX investigation_history ON investigations(finding,created)")
    op.execute("""CREATE TABLE tool_calls(
    investigation TEXT NOT NULL REFERENCES investigations, seq INTEGER NOT NULL CHECK(seq BETWEEN 1 AND 8),
    tool TEXT NOT NULL, outcome TEXT NOT NULL, PRIMARY KEY(investigation,seq))""")
    op.execute("""CREATE TABLE run_evidence(
    investigation TEXT NOT NULL, id TEXT NOT NULL, seq INTEGER NOT NULL, kind TEXT NOT NULL,
    origin TEXT NOT NULL, digest TEXT NOT NULL, PRIMARY KEY(investigation,id),
    FOREIGN KEY(investigation,seq) REFERENCES tool_calls)""")
    op.execute("""CREATE TABLE suggestions(
    investigation TEXT PRIMARY KEY NOT NULL REFERENCES investigations,
    disposition TEXT NOT NULL CHECK(disposition IN ('supported','likely_false_positive','duplicate','needs_review')),
    priority TEXT NOT NULL CHECK(priority IN ('critical','high','medium','low','informational')),
    reason TEXT NOT NULL, recommendation TEXT NOT NULL, uncertainty TEXT NOT NULL,
    review_required INTEGER NOT NULL CHECK(review_required=1))""")
    op.execute("""CREATE TABLE citations(
    investigation TEXT NOT NULL REFERENCES suggestions, evidence TEXT NOT NULL,
    PRIMARY KEY(investigation,evidence), FOREIGN KEY(investigation,evidence) REFERENCES run_evidence)""")
    op.execute("""CREATE TRIGGER valid_submission BEFORE INSERT ON suggestions WHEN NOT EXISTS(
    SELECT 1 FROM investigations i JOIN tool_calls c ON i.id=c.investigation
    WHERE i.id=new.investigation AND i.state='suggested' AND c.tool='submit_triage' AND c.outcome='ok')
    BEGIN SELECT RAISE(ABORT,'invalid submission'); END""")
    for table in (
        "investigations",
        "tool_calls",
        "run_evidence",
        "suggestions",
        "citations",
    ):
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f"CREATE TRIGGER lock_{table}_{action} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'immutable'); END"
            )


def downgrade() -> None:
    raise RuntimeError("Restore a verified backup to preserve history.")
