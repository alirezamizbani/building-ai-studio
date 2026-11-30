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

    def connect(self):
        db = sqlite3.connect(self.path, timeout=3)
        db.execute("PRAGMA synchronous=FULL")
        return db

    def append(self, kind, value):
        ident = uuid4().hex
        payload = json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"),
                             allow_nan=False).encode("utf-8")
        if len(payload) > MAX_SNAPSHOT:
            raise ArchiveError("Snapshot exceeds storage profile")
        digest = hashlib.sha256(payload).hexdigest()
        created = datetime.now(UTC).isoformat()
        with closing(self.connect()) as db, db:
            db.execute("INSERT INTO study_snapshot VALUES (?, ?, ?, ?, ?, ?)",
                       (ident, 1, kind, created, digest, payload))
        return {"id": ident, "version": 1, "kind": kind, "created_at": created, "sha256": digest}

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
