"""One append-only sequence per finding, bound to a real suggestion."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.execute("CREATE UNIQUE INDEX investigation_scope ON investigations(id,finding)")
    op.execute("""CREATE TABLE reviews(
    finding TEXT NOT NULL REFERENCES findings, seq INTEGER NOT NULL CHECK(seq>0),
    investigation TEXT NOT NULL REFERENCES suggestions, actor TEXT NOT NULL,
    action TEXT NOT NULL CHECK(action IN ('accept','override')),
    disposition TEXT NOT NULL CHECK(disposition IN ('supported','likely_false_positive','duplicate','needs_review')),
    priority TEXT NOT NULL CHECK(priority IN ('critical','high','medium','low','informational')),
    note TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP,PRIMARY KEY(finding,seq),
    FOREIGN KEY(investigation,finding) REFERENCES investigations(id,finding))""")
    op.execute("""CREATE TRIGGER review_sequence BEFORE INSERT ON reviews WHEN new.seq !=
    (SELECT count(*)+1 FROM reviews WHERE finding=new.finding)
    BEGIN SELECT RAISE(ABORT,'invalid sequence'); END""")
    for action in ("UPDATE", "DELETE"):
        op.execute(
            f"CREATE TRIGGER keep_reviews_{action} BEFORE {action} ON reviews BEGIN SELECT RAISE(ABORT,'immutable'); END"
        )


def downgrade() -> None:
    raise RuntimeError("Restore a verified backup to preserve history.")
