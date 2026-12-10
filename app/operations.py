import sqlite3
from pathlib import Path
from datetime import datetime, timezone
from .database import db

def backup():
    directory=Path("data/backups")
    directory.mkdir(mode=0o700,parents=True,exist_ok=True)
    path=directory / datetime.now(timezone.utc).strftime("state-%Y%m%d-%H%M%S-%f.db")
    path.touch(mode=0o600,exist_ok=False)
    try:
        with sqlite3.connect(path) as target:
            db.backup(target)
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return path
