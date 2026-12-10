import asyncio
import os
from dotenv import load_dotenv
from aiogram import Bot, Dispatcher, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from .history import scan
from .live import register
from .converter import worker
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

@dp.message(Command("route_enable","route_pause","route_archive"))
async def route_toggle(m: Message):
    try:
        cmd, rid=m.text.split()
        write("UPDATE routes SET enabled=? WHERE id=?",(int(cmd=="/route_enable"),int(rid)))
        await m.answer("Route state updated.")
    except ValueError:
        await m.answer("Supply route ID.")

@dp.message(Command("history"))
async def history(m: Message):
    try:
        args=list(map(int,m.text.split()[1:]))
        if len(args) not in (1,3):
            raise ValueError()
        rid=args[0]
        lo,hi=(args[1]-1,args[2]+1) if len(args)==3 else (0,0)
        if lo<0 or (hi and hi<=lo):
            raise ValueError()
        await m.answer("Scanning history; existing queue records are retained.")
        count=await scan(client,rid,lo,hi)
        await m.answer(f"Scanned {count} messages.")
    except Exception:
        await m.answer("Scan failed. Use /history ROUTE_ID [FIRST_ID LAST_ID].")

@dp.message(Command("panel"))
async def panel(m: Message):
    await m.answer("Telegram Automate — Control Center", reply_markup=InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Sources",callback_data="reg:source"),InlineKeyboardButton(text="Destinations",callback_data="reg:destination")],
        [InlineKeyboardButton(text="Converters",callback_data="reg:converter"),InlineKeyboardButton(text="Routes",callback_data="routes")],
        [InlineKeyboardButton(text="Queue & statistics",callback_data="stats"),InlineKeyboardButton(text="Account",callback_data="login")]]))

@dp.callback_query(F.from_user.id == admin, F.message.chat.type == "private")
async def callback(q: CallbackQuery):
    await q.answer()
    if q.data.startswith("reg:"):
        kind=q.data.split(":")[1]
        records=rows("SELECT * FROM registry WHERE kind=?",(kind,))
        await q.message.answer(("\n".join(f"{r['id']} {r['name']} enabled={r['enabled']}" for r in records)[:3500] or "No records")+f"\n/add {kind} @username\n/edit ID label\n/disable ID\n/enable ID\n/delete ID")
    elif q.data=="routes":
        await routes(q.message)
        await q.message.answer("/route SOURCE_ID DEST_ID CONVERTER_ID\n/route_enable ID\n/route_pause ID\n/route_archive ID\n/history ID [FIRST LAST]")
    elif q.data=="stats":
        await status(q.message)
    elif q.data=="login":
        await login(q.message)

@dp.message(Command("route_edit"))
async def route_edit(m: Message):
    try:
        rid,source,destination,converter=map(int,m.text.split()[1:])
        for ident,kind in zip((source,destination,converter),("source","destination","converter")):
            if not rows("SELECT id FROM registry WHERE id=? AND kind=? AND enabled=1",(ident,kind)):
                raise ValueError()
        if not rows("SELECT id FROM routes WHERE id=? AND enabled=0",(rid,)):
            return await m.answer("Pause the route before editing.")
        write("UPDATE routes SET source=?,destination=?,converter=? WHERE id=?",(source,destination,converter,rid))
        await m.answer("Updated. Existing jobs retain original peers; mismatched jobs remain held.")
    except Exception:
        await m.answer("Use /route_edit ROUTE_ID SOURCE_ID DEST_ID CONVERTER_ID.")

async def main():
    await client.connect()
    tasks=[]
    if await client.is_user_authorized():
        register(client)
        domains=set(filter(None,os.getenv("INPUT_DOMAINS","").split(",")))
        outputs=set(filter(None,os.getenv("OUTPUT_DOMAINS","").split(",")))
        if domains and outputs and os.getenv("ENABLE_CONVERSION")=="1":
            tasks.append(asyncio.create_task(worker(client,domains,outputs)))
    try:
        await dp.start_polling(Bot(os.environ["BOT_TOKEN"]))
    finally:
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        await client.disconnect()

if __name__ == "__main__":
    asyncio.run(main())
