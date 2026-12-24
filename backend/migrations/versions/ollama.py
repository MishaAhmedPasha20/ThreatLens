"""Allow Ollama while preserving existing investigation and child records."""
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    op.execute("""CREATE TABLE investigations_new(
    id TEXT PRIMARY KEY NOT NULL, finding TEXT NOT NULL REFERENCES findings,
    provider TEXT NOT NULL CHECK(provider IN ('mock','ollama')), model TEXT NOT NULL, policy TEXT NOT NULL,
    state TEXT NOT NULL CHECK(state IN ('suggested','denied','timeout','exhausted','failed')),
    elapsed_ms INTEGER NOT NULL CHECK(elapsed_ms>=0), created TEXT DEFAULT CURRENT_TIMESTAMP)""")
    op.execute("""INSERT INTO investigations_new
    SELECT id,finding,provider,model,policy,state,elapsed_ms,created FROM investigations""")
    # SQLite validates trigger SQL during the rename. This child trigger refers
    # to the parent being replaced, so drop and restore it within the migration.
    op.execute("DROP TRIGGER valid_submission")
    op.execute("DROP TABLE investigations")
    op.execute("ALTER TABLE investigations_new RENAME TO investigations")
    op.execute("CREATE INDEX investigation_history ON investigations(finding,created)")
    op.execute("CREATE UNIQUE INDEX investigation_scope ON investigations(id,finding)")
    op.execute("""CREATE TRIGGER valid_submission BEFORE INSERT ON suggestions WHEN NOT EXISTS(
    SELECT 1 FROM investigations i JOIN tool_calls c ON i.id=c.investigation
    WHERE i.id=new.investigation AND i.state='suggested' AND c.tool='submit_triage' AND c.outcome='ok')
    BEGIN SELECT RAISE(ABORT,'invalid submission'); END""")
    # Child-table triggers and constraints stay attached to their original
    # tables. Only triggers attached to the replaced parent need recreation.
    for action in ("UPDATE", "DELETE"):
        op.execute(
            f"CREATE TRIGGER lock_investigations_{action} BEFORE {action} ON investigations BEGIN SELECT RAISE(ABORT,'immutable'); END"
        )


def downgrade() -> None:
    raise RuntimeError("Restore a verified backup to preserve history.")
