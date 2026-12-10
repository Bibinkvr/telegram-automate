from .database import rows
from .queue import enqueue

async def scan(client, route_id, minimum=0, maximum=0, limit=None):
    route=rows("""SELECT s.peer FROM routes r JOIN registry s ON s.id=r.source
    WHERE r.id=? AND r.enabled=1 AND s.enabled=1""",(route_id,))
    if not route:
        raise ValueError("Inactive route")
    count=0
    async for message in client.iter_messages(route[0]["peer"],reverse=True,min_id=minimum,max_id=maximum,limit=limit):
        enqueue(route_id,message.id)
        count+=1
    return count
