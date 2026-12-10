import sqlite3
from pathlib import Path

Path("data").mkdir(exist_ok=True)
db = sqlite3.connect("data/state.db")
db.row_factory = sqlite3.Row
db.executescript("""
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS registry(
 id INTEGER PRIMARY KEY, kind TEXT NOT NULL CHECK(kind IN ('source','destination','converter')),
 peer INTEGER NOT NULL, name TEXT NOT NULL, enabled INTEGER DEFAULT 1,
 UNIQUE(kind,peer));
CREATE TABLE IF NOT EXISTS routes(
 id INTEGER PRIMARY KEY, source INTEGER REFERENCES registry(id),
 destination INTEGER REFERENCES registry(id), converter INTEGER REFERENCES registry(id),
 enabled INTEGER DEFAULT 0, UNIQUE(source,destination,converter));
CREATE TABLE IF NOT EXISTS jobs(
 id INTEGER PRIMARY KEY, route INTEGER REFERENCES routes(id), source_peer INTEGER NOT NULL,
 message_id INTEGER NOT NULL, destination_peer INTEGER NOT NULL, converter_peer INTEGER NOT NULL,
 status TEXT DEFAULT 'pending', UNIQUE(source_peer,message_id,destination_peer));
CREATE TABLE IF NOT EXISTS converter_requests(
 id INTEGER PRIMARY KEY, converter_peer INTEGER NOT NULL,
 job_id INTEGER NOT NULL REFERENCES jobs(id), created INTEGER NOT NULL);
CREATE INDEX IF NOT EXISTS converter_request_time ON converter_requests(converter_peer,created);
CREATE TABLE IF NOT EXISTS delivery_index(
 job_id INTEGER PRIMARY KEY REFERENCES jobs(id),
 destination_peer INTEGER NOT NULL, destination_message INTEGER NOT NULL,
 content_hash TEXT NOT NULL, deleted INTEGER NOT NULL DEFAULT 0,
 UNIQUE(destination_peer,destination_message));
CREATE INDEX IF NOT EXISTS delivery_hash ON delivery_index(destination_peer,content_hash);
CREATE TABLE IF NOT EXISTS audit(
 id INTEGER PRIMARY KEY, action TEXT NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP);
""")
def write(sql, args=()):
    with db:
        return db.execute(sql,args).lastrowid

def rows(sql,args=()):
    return db.execute(sql,args).fetchall()
