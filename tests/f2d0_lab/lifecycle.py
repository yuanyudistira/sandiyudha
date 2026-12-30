"""Gated synthetic SQLite workload for a separately reviewed observation driver.

No command-line entry point. Only the owner worker may call these steps. Driver
must already have pinned an exclusive, approved disposable namespace, verified
inheritance, armed trace and an independent peer, and enabled loss detection.
An observer exception stops the workload. Never call on application state.
"""

import os
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from native import known_local, require


def connection(directory, *, restart):
    local = known_local()
    require(local == Path("C:/Users/F2D0Owner/AppData/Local"), "PROFILE")
    require(
        directory.parent == local and re.fullmatch("F2D0-Probe-[a-f0-9]{32}", directory.name),
        "BOUNDARY",
    )
    require(not directory.lstat().st_file_attributes & 0x400, "REPARSE")
    db = directory / "fixture.db"
    if restart:
        require(db.is_file() and not db.lstat().st_file_attributes & 0x400, "RESTART")
    else:
        require(not any(directory.iterdir()), "COLLISION")
        with db.open("xb"):
            pass
    return sqlite3.connect(db.as_uri() + "?mode=rw", uri=True, isolation_level=None, timeout=0.4)


def configure(db):
    db.execute("PRAGMA synchronous=FULL")
    db.execute("PRAGMA temp_store=MEMORY")
    db.execute("PRAGMA trusted_schema=OFF")
    db.execute("PRAGMA wal_autocheckpoint=0")


def exercise(directory, observe):
    """Test journal, writer, pinned reader, restart checkpoint and WAL reuse."""
    observe("armed")
    with closing(connection(directory, restart=False)) as db:
        configure(db)
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE synthetic (v INTEGER)")
        observe("rollback_journal")
        db.execute("COMMIT")
        require(db.execute("PRAGMA journal_mode=WAL").fetchone() == ("wal",), "WAL")
        db.execute("INSERT INTO synthetic VALUES (1)")
        observe("first_wal_shm")
        with closing(connection(directory, restart=True)) as reader:
            configure(reader)
            reader.execute("BEGIN")
            require(reader.execute("SELECT sum(v) FROM synthetic").fetchone() == (1,), "SNAPSHOT")
            db.execute("INSERT INTO synthetic VALUES (2)")
            busy, log, done = db.execute("PRAGMA wal_checkpoint(PASSIVE)").fetchone()
            require(busy == 0 and log > done >= 0, "READER_PIN")
            observe("reader_pinned")
        busy, log, done = db.execute("PRAGMA wal_checkpoint(RESTART)").fetchone()
        require(busy == 0 and log == done and log > 0, "CHECKPOINT")
        observe("restart_checkpoint")
        db.execute("INSERT INTO synthetic VALUES (3)")
        observe("wal_reuse")
        require(db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchone() == (0, 0, 0), "TRUNCATE")
        db.execute("INSERT INTO synthetic VALUES (4)")
        observe("post_truncate")
    observe("closed")


def crash_child(directory, observe):
    """Only in an isolated disposable worker. Supervisor must expect exit code 73."""
    db = connection(directory, restart=True)
    try:
        configure(db)
        db.execute("INSERT INTO synthetic VALUES (5)")
        db.execute("BEGIN IMMEDIATE")
        db.execute("INSERT INTO synthetic VALUES (99)")
        observe("crash_armed")
        os._exit(73)
    finally:
        db.close()


def restart_child(directory, observe):
    observe("before_restart")
    with closing(connection(directory, restart=True)) as db:
        configure(db)
        require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "INTEGRITY")
        rows = db.execute("SELECT v FROM synthetic ORDER BY v").fetchall()
        require(rows == [(1,), (2,), (3,), (4,), (5,)], "RECOVERY")
        observe("recovered")
    observe("restart_closed")
