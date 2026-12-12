"""SQLite storage for TriNova. Raw sqlite3, one connection per request."""
import os
import sqlite3
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("TRINOVA_DB", os.path.join(ROOT, "trinova.db"))

SCHEMA = """
PRAGMA journal_mode=WAL;
CREATE TABLE IF NOT EXISTS companies(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, industry TEXT NOT NULL DEFAULT '',
  size TEXT NOT NULL DEFAULT '', country TEXT NOT NULL DEFAULT '', city TEXT NOT NULL DEFAULT '',
  address TEXT NOT NULL DEFAULT '', website TEXT NOT NULL DEFAULT '', created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS users(
  id INTEGER PRIMARY KEY, company_id INTEGER REFERENCES companies(id) ON DELETE CASCADE,
  email TEXT UNIQUE NOT NULL, name TEXT NOT NULL, phone TEXT NOT NULL DEFAULT '',
  job_title TEXT NOT NULL DEFAULT '', pw_hash TEXT NOT NULL, salt TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'company', created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS sessions(
  token TEXT PRIMARY KEY, user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  created_at REAL NOT NULL);
CREATE TABLE IF NOT EXISTS programmes(
  slug TEXT PRIMARY KEY, tier TEXT NOT NULL, name TEXT NOT NULL, sphere TEXT NOT NULL,
  tagline TEXT NOT NULL, focus TEXT NOT NULL, audience TEXT NOT NULL, max_participants INTEGER,
  format TEXT NOT NULL, duration TEXT NOT NULL, outcomes TEXT NOT NULL, modules TEXT NOT NULL,
  special TEXT NOT NULL DEFAULT '', sort INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS cohorts(
  id INTEGER PRIMARY KEY, programme_slug TEXT NOT NULL REFERENCES programmes(slug) ON DELETE CASCADE,
  title TEXT NOT NULL DEFAULT '', start_date TEXT NOT NULL, end_date TEXT NOT NULL,
  mode TEXT NOT NULL, location TEXT NOT NULL DEFAULT '', capacity INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'open', created_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS ix_cohorts_prog ON cohorts(programme_slug, start_date);
CREATE TABLE IF NOT EXISTS registrations(
  id INTEGER PRIMARY KEY, ref TEXT UNIQUE, company_id INTEGER NOT NULL REFERENCES companies(id) ON DELETE CASCADE,
  user_id INTEGER REFERENCES users(id) ON DELETE SET NULL,
  programme_slug TEXT NOT NULL REFERENCES programmes(slug),
  cohort_id INTEGER REFERENCES cohorts(id) ON DELETE SET NULL,
  preferred_mode TEXT NOT NULL DEFAULT '', preferred_start TEXT NOT NULL DEFAULT '',
  participants_count INTEGER NOT NULL, objectives TEXT NOT NULL DEFAULT '',
  status TEXT NOT NULL DEFAULT 'submitted', admin_note TEXT NOT NULL DEFAULT '',
  created_at REAL NOT NULL, updated_at REAL NOT NULL);
CREATE INDEX IF NOT EXISTS ix_reg_company ON registrations(company_id);
CREATE INDEX IF NOT EXISTS ix_reg_cohort ON registrations(cohort_id);
CREATE TABLE IF NOT EXISTS participants(
  id INTEGER PRIMARY KEY, registration_id INTEGER NOT NULL REFERENCES registrations(id) ON DELETE CASCADE,
  name TEXT NOT NULL, email TEXT NOT NULL DEFAULT '', job_title TEXT NOT NULL DEFAULT '');
CREATE TABLE IF NOT EXISTS enquiries(
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, organization TEXT NOT NULL DEFAULT '',
  email TEXT NOT NULL, phone TEXT NOT NULL DEFAULT '', interest TEXT NOT NULL DEFAULT '',
  message TEXT NOT NULL DEFAULT '', handled INTEGER NOT NULL DEFAULT 0, created_at REAL NOT NULL);
"""


def connect():
    # FastAPI sync dependencies may open and close on different threads.
    con = sqlite3.connect(DB_PATH, timeout=10, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


# Columns added after first release; ALTER TABLE keeps existing databases working.
MIGRATIONS = [
    ("users", "kingschat", "TEXT NOT NULL DEFAULT ''"),
    ("enquiries", "kind", "TEXT NOT NULL DEFAULT 'enquiry'"),
    ("enquiries", "kingschat", "TEXT NOT NULL DEFAULT ''"),
    ("enquiries", "country", "TEXT NOT NULL DEFAULT ''"),
    ("enquiries", "sector", "TEXT NOT NULL DEFAULT ''"),
    ("enquiries", "org_size", "TEXT NOT NULL DEFAULT ''"),
    ("enquiries", "timeline", "TEXT NOT NULL DEFAULT ''"),
]


def migrate(con):
    for table, col, decl in MIGRATIONS:
        cols = [r[1] for r in con.execute("PRAGMA table_info(%s)" % table)]
        if col not in cols:
            con.execute("ALTER TABLE %s ADD COLUMN %s %s" % (table, col, decl))


def init():
    con = connect()
    con.executescript(SCHEMA)
    migrate(con)
    from .seed import seed
    seed(con)
    con.commit()
    con.close()


def now():
    return time.time()
