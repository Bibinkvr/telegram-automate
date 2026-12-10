from telethon import events
from .database import rows
from .queue import enqueue

def register(client):
    @client.on(events.NewMessage(incoming=True))
    async def receive(event):
        if not event.is_channel:
            return
        for route in rows("""SELECT r.id FROM routes r JOIN registry s ON s.id=r.source
        WHERE s.peer=? AND s.enabled=1 AND r.enabled=1""",(event.chat_id,)):
            enqueue(route["id"],event.id)
