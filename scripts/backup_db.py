"""Online SQLite snapshot and integrity verification. Never prints private row contents."""
import argparse
import os
from pathlib import Path
import sqlite3
import tempfile

def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True, timeout=5)

def verify(path):
    if not Path(path).is_file():
        raise FileNotFoundError("Snapshot does not exist")
    conn = readonly(path)
    try:
        if conn.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise RuntimeError("SQLite integrity check failed")
        if conn.execute("PRAGMA foreign_key_check").fetchone():
            raise RuntimeError("Snapshot foreign-key check failed")
        if conn.execute("SELECT count(*) FROM restaurants").fetchone()[0] != 120:
            raise RuntimeError("Unexpected restaurant count")
        if conn.execute("SELECT count(*) FROM dishes").fetchone()[0] != 3000:
            raise RuntimeError("Unexpected dish count")
    finally:
        conn.close()

def snapshot(source, destination):
    source, destination = Path(source).resolve(), Path(destination).absolute()
    if not source.is_file():
        raise FileNotFoundError("Source database does not exist")
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Will not overwrite an existing snapshot")
    # A private, unique temporary file in the destination filesystem; atomic publish.
    fd, filename = tempfile.mkstemp(prefix=".twiggy-backup-", dir=destination.parent)
    os.close(fd)
    temp = Path(filename)
    try:
        src = readonly(source)
        try:
            dst = sqlite3.connect(temp)
            try:
                src.backup(dst, pages=128, sleep=0.05)
            finally:
                dst.close()
        finally:
            src.close()
        verify(temp)
        with temp.open("rb") as handle:
            os.fsync(handle.fileno())
        os.link(temp, destination)  # Atomic, exclusive, even if another process races.
    finally:
        temp.unlink(missing_ok=True)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action", required=True)
    backup = sub.add_parser("snapshot")
    backup.add_argument("source")
    backup.add_argument("destination")
    check = sub.add_parser("verify")
    check.add_argument("snapshot")
    args = parser.parse_args()
    if args.action == "snapshot":
        snapshot(args.source, args.destination)
    else:
        verify(args.snapshot)
    print("Snapshot verified. Contains private state; keep encrypted, access-controlled and out of source control.")

if __name__ == "__main__":
    main()
