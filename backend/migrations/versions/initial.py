"""Synthetic snapshot, queue, evidence and lexical indexes."""

from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    statements = [
        "CREATE TABLE repositories(id TEXT PRIMARY KEY NOT NULL, root TEXT UNIQUE NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)",
        """CREATE TABLE snapshots(id TEXT PRIMARY KEY NOT NULL, repository TEXT NOT NULL REFERENCES repositories,
        digest TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)""",
        """CREATE TABLE approvals(snapshot TEXT PRIMARY KEY NOT NULL REFERENCES snapshots, created TEXT DEFAULT CURRENT_TIMESTAMP)""",
        """CREATE TABLE files(id TEXT PRIMARY KEY NOT NULL, snapshot TEXT NOT NULL REFERENCES snapshots,
        path TEXT NOT NULL, body TEXT NOT NULL, digest TEXT NOT NULL, UNIQUE(snapshot,path), UNIQUE(snapshot,id))""",
        """CREATE TABLE jobs(id TEXT PRIMARY KEY NOT NULL, snapshot TEXT NOT NULL REFERENCES approvals,
        state TEXT NOT NULL CHECK(state IN ('queued','running','completed','incomplete','failed')),
        reason TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP, updated TEXT DEFAULT CURRENT_TIMESTAMP, UNIQUE(snapshot,id))""",
        "CREATE INDEX queue ON jobs(state,created)",
        "CREATE UNIQUE INDEX one_active ON jobs(snapshot) WHERE state IN ('queued','running')",
        """CREATE TABLE runs(id TEXT PRIMARY KEY NOT NULL,job TEXT NOT NULL REFERENCES jobs,
        tool TEXT NOT NULL CHECK(tool IN ('osv','semgrep')), status TEXT NOT NULL,
        manifest TEXT NOT NULL CHECK(json_valid(manifest)), UNIQUE(job,tool))""",
        """CREATE TABLE raw(id TEXT PRIMARY KEY NOT NULL,run TEXT NOT NULL REFERENCES runs,
        stream TEXT NOT NULL CHECK(stream IN ('stdout','stderr')), digest TEXT NOT NULL,
        data BLOB NOT NULL CHECK(length(data)<=1048576), UNIQUE(run,stream))""",
        """CREATE TABLE findings(id TEXT PRIMARY KEY NOT NULL,run TEXT NOT NULL REFERENCES runs,
        file TEXT NOT NULL REFERENCES files, fingerprint TEXT NOT NULL,
        detail TEXT NOT NULL CHECK(json_valid(detail)), duplicate_of TEXT REFERENCES findings, UNIQUE(run,id))""",
        "CREATE INDEX matching ON findings(fingerprint)",
        """CREATE TRIGGER finding_scope BEFORE INSERT ON findings BEGIN
        SELECT RAISE(ABORT,'scope') WHERE NOT EXISTS(
        SELECT 1 FROM runs r JOIN jobs j ON r.job=j.id JOIN files f ON f.snapshot=j.snapshot
        JOIN raw b ON b.run=r.id AND b.stream='stdout'
        WHERE r.id=new.run AND f.id=new.file AND r.status='complete'
        AND (new.duplicate_of IS NULL OR EXISTS(SELECT 1 FROM findings d WHERE d.id=new.duplicate_of AND d.run=r.id AND d.fingerprint=new.fingerprint))); END""",
        """CREATE TABLE audit(id TEXT PRIMARY KEY NOT NULL, snapshot TEXT NOT NULL REFERENCES snapshots,
        subject TEXT NOT NULL, event TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)""",
        "CREATE INDEX history ON audit(snapshot,created)",
        """CREATE TABLE guidance(id TEXT PRIMARY KEY NOT NULL,title TEXT NOT NULL,body TEXT NOT NULL,
        url TEXT NOT NULL,version TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP)""",
        """CREATE TRIGGER seal_files BEFORE INSERT ON files
        WHEN EXISTS(SELECT 1 FROM approvals WHERE snapshot=new.snapshot)
        BEGIN SELECT RAISE(ABORT,'approved snapshot'); END""",
        """CREATE TRIGGER queue_only BEFORE INSERT ON jobs WHEN new.state<>'queued'
        BEGIN SELECT RAISE(ABORT,'invalid start state'); END""",
        """CREATE TRIGGER running_only BEFORE INSERT ON runs WHEN NOT EXISTS
        (SELECT 1 FROM jobs WHERE id=new.job AND state='running')
        BEGIN SELECT RAISE(ABORT,'inactive job'); END""",
        "CREATE VIRTUAL TABLE excerpts USING fts5(file_id UNINDEXED,body)",
        "CREATE VIRTUAL TABLE references_fts USING fts5(reference_id UNINDEXED,title,body)",
        """CREATE TRIGGER excerpt_add AFTER INSERT ON files BEGIN
        INSERT INTO excerpts(file_id,body) VALUES(new.id,new.body); END""",
        """CREATE TRIGGER reference_add AFTER INSERT ON guidance BEGIN
        INSERT INTO references_fts(reference_id,title,body) VALUES(new.id,new.title,new.body); END""",
        """INSERT INTO guidance(id,title,body,url,version) VALUES
        ('marker','Synthetic marker','A dummy password marker tests rule plumbing. Verify context before making a decision.','scanner-configs/marker.yml','1'),
        ('dependency','Offline dependency matching','Check package version, ecosystem and advisory database availability. Mock thresholds are fictional.','fixtures/README.md','1')""",
    ]
    for statement in statements:
        op.execute(statement)
    for table in (
        "repositories",
        "snapshots",
        "approvals",
        "files",
        "runs",
        "raw",
        "findings",
        "audit",
        "guidance",
    ):
        for action in ("UPDATE", "DELETE"):
            op.execute(
                f"CREATE TRIGGER lock_{table}_{action} BEFORE {action} ON {table} BEGIN SELECT RAISE(ABORT,'immutable'); END"
            )
    op.execute("""CREATE TRIGGER job_transition BEFORE UPDATE ON jobs WHEN
      new.snapshot<>old.snapshot OR new.id<>old.id OR NOT
      ((old.state='queued' AND new.state='running') OR
      (old.state='running' AND new.state IN ('completed','failed','incomplete')))
      BEGIN SELECT RAISE(ABORT,'invalid transition'); END""")
    op.execute(
        "CREATE TRIGGER keep_jobs BEFORE DELETE ON jobs BEGIN SELECT RAISE(ABORT,'immutable'); END"
    )


def downgrade() -> None:
    raise RuntimeError(
        "Evidence-preserving migration. Restore a verified backup instead."
    )
