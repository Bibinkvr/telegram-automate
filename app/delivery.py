import hashlib
from .database import db, rows, write

async def publish_verified(client, job, text):
    """Only call after independent converter response verification."""
    digest=hashlib.sha256(text.strip().encode()).hexdigest()
    ident=job["id"]
    with db:
        active=db.execute("""SELECT j.id FROM jobs j JOIN routes r ON r.id=j.route
        JOIN registry s ON s.id=r.source JOIN registry d ON d.id=r.destination
        JOIN registry c ON c.id=r.converter
        WHERE j.id=? AND j.status='converting' AND r.enabled=1
        AND s.enabled=1 AND d.enabled=1 AND c.enabled=1
        AND s.peer=j.source_peer AND d.peer=j.destination_peer AND c.peer=j.converter_peer""",(ident,)).fetchone()
        if not active:
            db.execute("UPDATE jobs SET status='quarantined' WHERE id=?",(ident,))
            return
        if db.execute("SELECT 1 FROM delivery_index WHERE destination_peer=? AND content_hash=?",(job["destination_peer"],digest)).fetchone():
            db.execute("UPDATE jobs SET status='duplicate' WHERE id=?",(ident,))
            return
        db.execute("UPDATE jobs SET status='publishing' WHERE id=?",(ident,))
    try:
        sent=await client.send_message(job["destination_peer"],text,parse_mode=None,link_preview=False)
        with db:
            db.execute("INSERT INTO delivery_index(job_id,destination_peer,destination_message,content_hash) VALUES(?,?,?,?)",(ident,job["destination_peer"],sent.id,digest))
            db.execute("UPDATE jobs SET status='delivered' WHERE id=?",(ident,))
    except Exception:
        write("UPDATE jobs SET status='quarantined' WHERE id=?",(ident,))
        raise

def mark_destination_deleted(peer, message_ids):
    with db:
        db.executemany("UPDATE delivery_index SET deleted=1 WHERE destination_peer=? AND destination_message=?",[(peer,i) for i in message_ids])
