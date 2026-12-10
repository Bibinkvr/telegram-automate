from telethon import events
from .database import rows
from .queue import enqueue
from .delivery import mark_destination_deleted
from .database import write

def register(client):
    @client.on(events.NewMessage(incoming=True))
    async def receive(event):
        if not event.is_channel:
            return
        for route in rows("""SELECT r.id FROM routes r JOIN registry s ON s.id=r.source
        WHERE s.peer=? AND s.enabled=1 AND r.enabled=1""",(event.chat_id,)):
            enqueue(route["id"],event.id)

    @client.on(events.MessageDeleted())
    async def deleted(event):
        if event.chat_id is None:
            return
        mark_destination_deleted(event.chat_id,event.deleted_ids)
        for ident in event.deleted_ids:
            write("UPDATE jobs SET status='cancelled' WHERE source_peer=? AND message_id=? AND status='pending'",(event.chat_id,ident))

    @client.on(events.MessageEdited(incoming=True))
    async def edited(event):
        if event.chat_id is None:
            return
        write("UPDATE jobs SET status='quarantined' WHERE source_peer=? AND message_id=? AND status='converting'",(event.chat_id,event.id))
