from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from telethon.utils import get_peer_id
from .database import rows, write
from .history import scan
from .operations import backup

class Entry(StatesGroup):
    value=State()

def keyboard(items):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=label,callback_data=data)] for label,data in items])

def build_dashboard(client, admin):
    router=Router()
    router.message.filter(F.from_user.id==admin,F.chat.type=="private")
    router.callback_query.filter(F.from_user.id==admin,F.message.chat.type=="private")
    home=[("Source channels","d:list:source:0"),("Destination channels","d:list:destination:0"),
          ("Converter bots","d:list:converter:0"),("Routes","d:routes:0"),
          ("Queue & statistics","d:stats"),("Backup","d:backup"),("Account","d:account")]
    back=("Main menu","d:home")
    async def show(m,text,buttons):
        await m.answer(text,reply_markup=keyboard(buttons))
    @router.message(Command("start","panel","cancel"))
    async def start(m,state:FSMContext):
        await state.clear()
        await show(m,"Telegram Automate | Control Center",home)
    @router.callback_query(F.data.startswith("d:"))
    async def action(q,state:FSMContext):
        await q.answer()
        await state.clear()
        m=q.message
        p=q.data.split(":")
        op=p[1]
        if op=="home":
            return await show(m,"Control Center",home)
        if op=="list":
            kind,page=p[2],int(p[3])
            if kind not in ("source","destination","converter"): return
            records=rows("SELECT * FROM registry WHERE kind=? ORDER BY id LIMIT 9 OFFSET ?",(kind,page*8))
            buttons=[(f"{'ON' if r['enabled'] else 'OFF'} | {r['name'][:40]}",f"d:view:{r['id']}") for r in records[:8]]
            if page: buttons.append(("Previous",f"d:list:{kind}:{page-1}"))
            if len(records)>8: buttons.append(("Next",f"d:list:{kind}:{page+1}"))
            return await show(m,kind.title()+" registry",buttons+[("Add new",f"d:add:{kind}"),back])
        if op=="view":
            records=rows("SELECT * FROM registry WHERE id=?",(int(p[2]),))
            if not records: return await show(m,"Record missing",[back])
            r=records[0]; ident=r["id"]
            return await show(m,f"{r['name']}\nPeer: {r['peer']}\nEnabled: {bool(r['enabled'])}",[
                ("Edit label",f"d:edit:{ident}"),("Disable" if r["enabled"] else "Enable",f"d:toggle:{ident}:{int(not r['enabled'])}"),
                ("Archive",f"d:confirm:{ident}"),("Test access",f"d:test:{ident}"),("Back",f"d:list:{r['kind']}:0"),back])
        if op=="confirm":
            return await show(m,"Archive registry record? Telegram content will not be deleted.",[("Confirm archive",f"d:toggle:{p[2]}:0"),back])
        if op=="toggle":
            write("UPDATE registry SET enabled=? WHERE id=?",(int(p[3]),int(p[2])))
            return await show(m,"Record updated.",[("View record",f"d:view:{p[2]}"),back])
        if op=="test":
            records=rows("SELECT peer FROM registry WHERE id=?",(int(p[2]),))
            try:
                await client.get_entity(records[0]["peer"])
                result="Peer resolved. Publishing permissions are not verified."
            except Exception:
                result="Peer unavailable."
            return await show(m,result,[back])
        if op in ("add","edit"):
            await state.set_state(Entry.value)
            await state.update_data(operation=op,target=p[2])
            return await show(m,"Send Telegram username or link." if op=="add" else "Send new display label.",[back])
        if op=="routes":
            page=int(p[2])
            records=rows("SELECT * FROM routes ORDER BY id LIMIT 9 OFFSET ?",(page*8,))
            buttons=[(f"Route {r['id']} | {'ON' if r['enabled'] else 'OFF'}",f"d:route:{r['id']}") for r in records[:8]]
            if page: buttons.append(("Previous",f"d:routes:{page-1}"))
            if len(records)>8: buttons.append(("Next",f"d:routes:{page+1}"))
            return await show(m,"Route manager",buttons+[("Create route","d:newroute:0"),back])
        if op=="route":
            records=rows("SELECT * FROM routes WHERE id=?",(int(p[2]),))
            if not records: return await show(m,"Route missing",[back])
            r=records[0]; rid=r["id"]
            return await show(m,f"Route {rid}\nSource #{r['source']} → Destination #{r['destination']}\nConverter #{r['converter']}\nEnabled: {bool(r['enabled'])}",[
                ("Pause" if r["enabled"] else "Enable",f"d:rstate:{rid}:{int(not r['enabled'])}"),
                ("Scan history",f"d:history:{rid}"),("Edit mapping",f"d:newroute:{rid}"),("Archive route",f"d:rconfirm:{rid}"),
                ("Back","d:routes:0"),back])
        if op=="rconfirm":
            return await show(m,"Archive route and retain job history?",[("Confirm",f"d:rstate:{p[2]}:0"),back])
        if op=="rstate":
            write("UPDATE routes SET enabled=? WHERE id=?",(int(p[3]),int(p[2])))
            return await show(m,"Route state updated.",[("View route",f"d:route:{p[2]}"),back])
        if op=="newroute":
            await state.set_state(Entry.value)
            await state.update_data(operation="route",target=p[2])
            return await show(m,"Enter source ID, destination ID and converter ID separated by spaces. Find IDs in the registries. Pause existing routes before editing.",[back])
        if op=="history":
            await state.set_state(Entry.value)
            await state.update_data(operation="history",target=p[2])
            return await show(m,"Enter all, or FIRST_ID LAST_ID (inclusive). Route must be enabled.",[back])
        if op=="backup":
            return await show(m,"Create a local database backup? Session credentials are excluded.",[("Confirm backup","d:backup_run"),back])
        if op=="backup_run":
            try:
                path=backup()
                return await show(m,f"Backup saved on server: {path.name}",[back])
            except Exception:
                return await show(m,"Backup failed.",[back])
        if op=="stats":
            counts=rows("SELECT status,count(*) AS n FROM jobs GROUP BY status")
            return await show(m,"Queue statistics\n"+("\n".join(f"{r['status']}: {r['n']}" for r in counts) or "No jobs"),[("Refresh","d:stats"),back])
        if op=="account":
            return await show(m,"Authorized" if await client.is_user_authorized() else "Login required. Stop service and run python -m app.login on trusted server. Never send OTPs here.",[back])
    @router.message(Entry.value,F.text)
    async def input_value(m,state:FSMContext):
        data=await state.get_data()
        op,target=data["operation"],data["target"]
        try:
            if op=="add":
                entity=await client.get_entity(m.text.strip())
                if target=="converter":
                    if not getattr(entity,"bot",False): raise ValueError()
                elif not (getattr(entity,"broadcast",False) or getattr(entity,"megagroup",False)): raise ValueError()
                write("INSERT INTO registry(kind,peer,name) VALUES(?,?,?)",(target,get_peer_id(entity),m.text.strip()))
            elif op=="history":
                value=m.text.strip().lower()
                lo,hi=0,0
                if value!="all":
                    first,last=map(int,value.split())
                    if first<1 or last<first: raise ValueError()
                    lo,hi=first-1,last+1
                await m.answer("Scanning history.")
                count=await scan(client,int(target),lo,hi)
                await state.clear()
                return await show(m,f"Scanned {count} messages.",[back])
            elif op=="edit":
                write("UPDATE registry SET name=? WHERE id=?",(m.text.strip()[:100],int(target)))
            elif op=="route":
                ids=tuple(map(int,m.text.split()))
                if len(ids)!=3: raise ValueError()
                peers=[]
                for ident,kind in zip(ids,("source","destination","converter")):
                    record=rows("SELECT peer FROM registry WHERE id=? AND kind=? AND enabled=1",(ident,kind))
                    if not record: raise ValueError()
                    peers.append(record[0]["peer"])
                if peers[0]==peers[1]: raise ValueError()
                if int(target):
                    if not rows("SELECT id FROM routes WHERE id=? AND enabled=0",(int(target),)): raise ValueError()
                    write("UPDATE routes SET source=?,destination=?,converter=? WHERE id=?",(*ids,int(target)))
                else:
                    write("INSERT INTO routes(source,destination,converter) VALUES(?,?,?)",ids)
            await state.clear()
            await show(m,"Saved.",[back])
        except Exception:
            await show(m,"Invalid input, duplicate or unavailable record. Try again or cancel.",[back])
    return router
