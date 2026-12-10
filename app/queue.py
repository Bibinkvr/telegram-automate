from .database import db, rows, write

def enqueue(route_id, message_id):
    with db:
        db.execute("""INSERT OR IGNORE INTO jobs(route,source_peer,message_id,destination_peer,converter_peer)
        SELECT r.id,s.peer,?,d.peer,c.peer FROM routes r
        JOIN registry s ON s.id=r.source JOIN registry d ON d.id=r.destination
        JOIN registry c ON c.id=r.converter
        WHERE r.id=? AND r.enabled=1 AND s.enabled=1 AND d.enabled=1 AND c.enabled=1
        AND s.peer<>d.peer""",(message_id,route_id))

def recover():
    # Never automatically replay an uncertain external side effect.
    write("UPDATE jobs SET status='quarantined' WHERE status IN ('converting','publishing')")

def claim():
    with db:
        job=db.execute("""SELECT j.* FROM jobs j JOIN routes r ON r.id=j.route
        JOIN registry s ON s.id=r.source JOIN registry d ON d.id=r.destination
        JOIN registry c ON c.id=r.converter
        WHERE j.status='pending' AND r.enabled=1 AND s.enabled=1 AND d.enabled=1 AND c.enabled=1
        AND s.peer=j.source_peer AND d.peer=j.destination_peer AND c.peer=j.converter_peer
        AND NOT EXISTS (SELECT 1 FROM jobs q WHERE q.converter_peer=j.converter_peer
        AND q.status IN ('converting','quarantined','publishing'))
        ORDER BY j.id LIMIT 1""").fetchone()
        if job:
            db.execute("UPDATE jobs SET status='converting' WHERE id=?",(job["id"],))
        return job

def quarantine(job_id):
    write("UPDATE jobs SET status='quarantined' WHERE id=?",(job_id,))
