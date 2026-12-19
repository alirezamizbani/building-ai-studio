"""Opt-in durable immutable study snapshots, not a mutable project database."""
import hashlib
import json
import sqlite3
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

MAX_SNAPSHOT = 2 * 1024**2


class ArchiveError(RuntimeError):
    pass


class StudyArchive:
    def __init__(self, path):
        self.path = Path(path).expanduser().resolve()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self.connect()) as db, db:
            db.execute("""CREATE TABLE IF NOT EXISTS study_snapshot (
                id TEXT PRIMARY KEY, version INTEGER NOT NULL, kind TEXT NOT NULL,
                created_at TEXT NOT NULL, digest TEXT NOT NULL, payload BLOB NOT NULL
            )""")
            db.execute("""CREATE TABLE IF NOT EXISTS plan_revision_link (
                id TEXT PRIMARY KEY REFERENCES study_snapshot(id),
                parent_id TEXT REFERENCES study_snapshot(id)
            )""")
            db.execute("CREATE INDEX IF NOT EXISTS revision_parent ON plan_revision_link(parent_id)")
            db.execute("""CREATE TABLE IF NOT EXISTS tool_experience (
                cache_key TEXT PRIMARY KEY, created_at TEXT NOT NULL,
                digest TEXT NOT NULL, payload BLOB NOT NULL
            )""")

    def connect(self):
        db = sqlite3.connect(self.path, timeout=3)
        db.execute("PRAGMA synchronous=FULL")
        db.execute("PRAGMA foreign_keys=ON")
        return db

    def append(self, kind, value, *, parent_id=None):
        ident = uuid4().hex
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")
        if len(payload) > MAX_SNAPSHOT:
            raise ArchiveError("Snapshot exceeds storage profile")
        digest = hashlib.sha256(payload).hexdigest()
        created = datetime.now(UTC).isoformat()
        with closing(self.connect()) as db, db:
            if parent_id is not None and (kind != "plan_revision" or db.execute(
                "SELECT 1 FROM study_snapshot WHERE id=? AND kind=?", (parent_id, "plan_revision")
            ).fetchone() is None):
                raise ArchiveError("Revision parent is not a saved plan")
            db.execute("INSERT INTO study_snapshot VALUES (?, ?, ?, ?, ?, ?)",
                       (ident, 1, kind, created, digest, payload))
            if kind == "plan_revision":
                db.execute("INSERT INTO plan_revision_link VALUES (?, ?)", (ident, parent_id))
        return {"id": ident, "version": 1, "kind": kind, "created_at": created, "sha256": digest}

    def record_experience(self, key, value):
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")
        if len(payload) > 256 * 1024:
            raise ArchiveError("Experience exceeds storage profile")
        with closing(self.connect()) as db, db:
            db.execute("INSERT OR REPLACE INTO tool_experience VALUES (?, ?, ?, ?)",
                       (key, datetime.now(UTC).isoformat(), hashlib.sha256(payload).hexdigest(), payload))
            db.execute("DELETE FROM tool_experience WHERE cache_key IN ("
                       "SELECT cache_key FROM tool_experience ORDER BY created_at DESC, cache_key DESC "
                       "LIMIT -1 OFFSET 64)")

    def read_experience(self, key):
        with closing(self.connect()) as db:
            row = db.execute("SELECT digest, payload FROM tool_experience WHERE cache_key=?", (key,)).fetchone()
        if row is None:
            return None
        digest, payload = row
        if len(payload) > 256 * 1024 or hashlib.sha256(payload).hexdigest() != digest:
            raise ArchiveError("Experience integrity mismatch")
        return json.loads(payload)

    def revision_links(self, ident):
        with closing(self.connect()) as db:
            row = db.execute("SELECT parent_id FROM plan_revision_link WHERE id=?", (ident,)).fetchone()
            children = db.execute("SELECT id FROM plan_revision_link WHERE parent_id=? ORDER BY id", (ident,)).fetchall()
        return {"parent_id": row[0] if row else None, "children": [r[0] for r in children]}

    def recent(self):
        with closing(self.connect()) as db:
            rows = db.execute("SELECT id, version, kind, created_at, digest FROM study_snapshot "
                              "ORDER BY created_at DESC, id DESC LIMIT 50").fetchall()
        return [dict(zip(("id", "version", "kind", "created_at", "sha256"), row, strict=True)) for row in rows]

    def read(self, ident):
        with closing(self.connect()) as db:
            row = db.execute("SELECT version, kind, created_at, digest, payload FROM study_snapshot WHERE id=?",
                             (ident,)).fetchone()
        if row is None:
            return None
        version, kind, created, digest, payload = row
        if version != 1 or len(payload) > MAX_SNAPSHOT or hashlib.sha256(payload).hexdigest() != digest:
            raise ArchiveError("Snapshot integrity or schema mismatch")
        return {"id": ident, "version": version, "kind": kind, "created_at": created,
                "sha256": digest, "snapshot": json.loads(payload)}
