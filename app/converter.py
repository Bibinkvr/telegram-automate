import asyncio
from telethon.errors import FloodWaitError
from .database import rows, write
from .queue import claim, quarantine, recover
from .filters import eligible
from .limits import reserve
from .delivery import publish_verified
import os
from telethon.tl.types import MessageEntityUrl

async def worker(client, input_domains, output_domains, delay=30, timeout=300):
    recover()
    while True:
        job=claim()
        if not job:
            await asyncio.sleep(5)
            continue
        ident=job["id"]
        try:
            source=await client.get_messages(job["source_peer"],ids=job["message_id"])
            if not source or source.grouped_id or not eligible(source.raw_text,input_domains):
                write("UPDATE jobs SET status='skipped' WHERE id=?",(ident,))
                continue
            # Hidden links and buttons require a separately verified adapter.
            if source.buttons or any(not isinstance(e, MessageEntityUrl) for e in (source.entities or [])):
                quarantine(ident)
                continue
            if not reserve(job["converter_peer"],ident,interval=max(30,delay)):
                write("UPDATE jobs SET status='pending' WHERE id=?",(ident,))
                await asyncio.sleep(60)
                continue
            async with client.conversation(job["converter_peer"],timeout=timeout,exclusive=True) as conv:
                request=await client.forward_messages(job["converter_peer"],source)
                response=await conv.get_reply(request)
                if response.sender_id!=job["converter_peer"] or response.reply_to_msg_id!=request.id:
                    quarantine(ident)
                    continue
                if not eligible(response.raw_text,output_domains) or response.raw_text==source.raw_text:
                    quarantine(ident)
                    continue
                if response.buttons or response.media and not getattr(response,"web_preview",None) or any(not isinstance(e, MessageEntityUrl) for e in (response.entities or [])):
                    quarantine(ident)
                    continue
                # Explicit operator opt-in after verifying this converter's reply protocol.
                verified=set(os.getenv("VERIFIED_CONVERTER_PEERS","").split(","))
                if str(job["converter_peer"]) not in verified:
                    quarantine(ident)
                    continue
                await publish_verified(client,job,response.raw_text)
        except FloodWaitError as exc:
            quarantine(ident)
            await asyncio.sleep(exc.seconds+1)
        except Exception:
            quarantine(ident)
        finally:
            await asyncio.sleep(delay)
