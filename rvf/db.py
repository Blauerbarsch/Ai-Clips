"""SQLite-Queue: merkt sich jede Story, damit nichts doppelt produziert wird."""
import json
import sqlite3
import time

SCHEMA = """
CREATE TABLE IF NOT EXISTS stories (
    id          TEXT PRIMARY KEY,          -- reddit post id (oder manual_xxx)
    profile     TEXT NOT NULL,
    subreddit   TEXT,
    author      TEXT,
    title       TEXT NOT NULL,
    body        TEXT NOT NULL,
    score       INTEGER DEFAULT 0,
    url         TEXT,
    status      TEXT DEFAULT 'queued',     -- queued | rendered | failed | posted | skipped
    error       TEXT,
    outputs     TEXT,                      -- JSON-Liste der erzeugten Dateien
    fetched_at  REAL,
    rendered_at REAL
);
CREATE INDEX IF NOT EXISTS idx_profile_status ON stories(profile, status);
"""


class DB:
    def __init__(self, path):
        self.con = sqlite3.connect(path)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)

    def add(self, story, profile):
        cur = self.con.execute(
            "INSERT OR IGNORE INTO stories (id, profile, subreddit, author, title, body, score, url, fetched_at)"
            " VALUES (?,?,?,?,?,?,?,?,?)",
            (story["id"], profile, story.get("subreddit"), story.get("author"), story["title"],
             story["body"], story.get("score", 0), story.get("url"), time.time()))
        self.con.commit()
        return cur.rowcount == 1

    def exists(self, story_id):
        return self.con.execute("SELECT 1 FROM stories WHERE id=?", (story_id,)).fetchone() is not None

    def next_queued(self, profile, limit):
        return self.con.execute(
            "SELECT * FROM stories WHERE profile=? AND status='queued' ORDER BY score DESC LIMIT ?",
            (profile, limit)).fetchall()

    def set_status(self, story_id, status, error=None, outputs=None):
        self.con.execute(
            "UPDATE stories SET status=?, error=?, outputs=COALESCE(?, outputs),"
            " rendered_at=CASE WHEN ?='rendered' THEN ? ELSE rendered_at END WHERE id=?",
            (status, error, json.dumps(outputs) if outputs is not None else None, status, time.time(), story_id))
        self.con.commit()

    def stats(self):
        return self.con.execute(
            "SELECT profile, status, COUNT(*) n FROM stories GROUP BY profile, status ORDER BY profile, status").fetchall()
