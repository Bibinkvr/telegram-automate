import asyncio
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message
from telethon import TelegramClient
from .database import rows, write

load_dotenv()
admin = int(os.environ["ADMIN_ID"])
dp = Dispatcher()
client = TelegramClient("data/user", int(os.environ["API_ID"]), os.environ["API_HASH"])
dp.message.filter(F.from_user.id == admin, F.chat.type == "private")

@dp.message(Command("start"))
async def dashboard(m: Message):
    await m.answer("Telegram Automate\n/list — registry\n/add source|destination|converter @username\n/edit ID name\n/disable ID\n/enable ID\n/delete ID (archive)\n/routes — mappings\n/route SOURCE_ID DEST_ID CONVERTER_ID\n/login — secure login instructions\n/status — queue status")

@dp.message(Command("login"))
async def login(m: Message):
    await m.answer("Account authorized." if await client.is_user_authorized() else "On the trusted server run python -m app.login, then restart. Never send OTP or password to this bot.")

@dp.message(Command("list"))
async def listing(m: Message):
    await m.answer("\n".join(f"{r['id']} {r['kind']} {r['name']} enabled={r['enabled']}" for r in rows("SELECT * FROM registry"))[:4000] or "No records")

@dp.message(Command("add"))
async def add(m: Message):
    try:
        _, kind, name = m.text.split(maxsplit=2)
        if kind not in ("source","destination","converter"):
            raise ValueError()
        if not await client.is_user_authorized():
            return await m.answer("Login required.")
        from telethon.utils import get_peer_id
        entity = await client.get_entity(name)
        if kind == "converter" and not getattr(entity,"bot",False):
            raise ValueError()
        if kind != "converter" and not (getattr(entity,"broadcast",False) or getattr(entity,"megagroup",False)):
            raise ValueError()
        ident = write("INSERT INTO registry(kind,peer,name) VALUES(?,?,?)",(kind,get_peer_id(entity),name))
        await m.answer(f"Added record {ident}")
    except Exception:
        await m.answer("Unable to add: check type, access and duplicates.")

@dp.message(Command("edit"))
async def edit(m: Message):
    try:
        _, ident, name = m.text.split(maxsplit=2)
        write("UPDATE registry SET name=? WHERE id=?",(name,int(ident)))
        await m.answer("Display label updated; peer identity unchanged.")
    except ValueError:
        await m.answer("Usage: /edit ID label")

@dp.message(Command("disable","enable","delete"))
async def toggle(m: Message):
    try:
        cmd, ident = m.text.split()
        write("UPDATE registry SET enabled=? WHERE id=?",(int(cmd=="/enable"),int(ident)))
        await m.answer("Registry updated. Delete archives access; no Telegram content removed.")
    except ValueError:
        await m.answer("Supply record ID.")

@dp.message(Command("route"))
async def route(m: Message):
    try:
        ids = tuple(map(int,m.text.split()[1:]))
        if len(ids)!=3:
            raise ValueError()
        for ident,kind in zip(ids,("source","destination","converter")):
            if not rows("SELECT id FROM registry WHERE id=? AND kind=? AND enabled=1",(ident,kind)):
                raise ValueError()
        rid=write("INSERT INTO routes(source,destination,converter) VALUES(?,?,?)",ids)
        await m.answer(f"Route {rid} saved disabled pending converter integration.")
    except Exception:
        await m.answer("Invalid or duplicate mapping.")

@dp.message(Command("routes"))
async def routes(m: Message):
    await m.answer("\n".join(str(dict(r)) for r in rows("SELECT * FROM routes"))[:4000] or "No routes")

@dp.message(Command("status"))
async def status(m: Message):
    await m.answer("\n".join(str(dict(r)) for r in rows("SELECT status,count(*) AS total FROM jobs GROUP BY status")) or "No jobs. Conversion worker not enabled.")

async def main():
    await client.connect()
    try:
        await dp.start_polling(Bot(os.environ["BOT_TOKEN"]))
    finally:
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
