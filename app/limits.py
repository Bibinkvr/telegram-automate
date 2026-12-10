import time
from .database import db

def reserve(peer, job_id, hourly=100, daily=1000, interval=30):
    if min(hourly,daily,interval)<1:
        raise ValueError("Invalid quota")
    now=int(time.time())
    with db:
        db.execute("BEGIN IMMEDIATE")
        records=db.execute("SELECT created FROM converter_requests WHERE converter_peer=? AND created>? ORDER BY created",(peer,now-86400)).fetchall()
        recent=[r["created"] for r in records]
        if len(recent)>=daily or sum(t>now-3600 for t in recent)>=hourly or (recent and now-recent[-1]<interval):
            return False
        db.execute("INSERT INTO converter_requests(converter_peer,job_id,created) VALUES(?,?,?)",(peer,job_id,now))
        return True
