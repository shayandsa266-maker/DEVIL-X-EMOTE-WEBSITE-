# প্রতিটি ওয়েবসাইট অ্যাকাউন্টের নিজস্ব বট। বট ওয়েবসাইট থেকে কাজ করে,
# আর গেমের চ্যাটে লেখা /join /evo /exit /5 কমান্ডও মানে।
import asyncio, hashlib, json, os, time
from Crypto.Cipher import AES
import core
import bot_core as bc

MAX_BOTS = int(os.environ.get("MAX_BOTS", "30"))   # একসাথে সর্বোচ্চ কয়টা বট
SESSION = 7 * 60 * 60                              # ৭ ঘণ্টা পর নতুন করে লগইন
COMMANDS = ("/join", "/evo", "/exit", "/leave", "/5")
import coins

BOTS = {}                                          # ওয়েবসাইট ইউজারনেম -> Bot
_file = ""
_key = b""


class Bot:
    def __init__(self, uid, password, region):
        self.uid, self.password, self.region_pref = uid, password, region
        self.status = "connecting"
        self.writer = None
        self.keys = self.bot_uid = self.region = None
        self.name = ""
        self.joined = ""
        self.lock = asyncio.Lock()
        self.chat = None
        self.owner = None
        self.jobs = set()
        self.task = asyncio.create_task(self.run())

    def online(self):
        return bool(self.status == "online" and self.writer and not self.writer.is_closing())

    async def send(self, packet):
        if not self.online():
            raise ConnectionError("bot offline")
        self.writer.write(packet)
        await self.writer.drain()

    async def reply(self, kind, sender, chat_id, message):
        try:
            key, iv = self.keys
            packet = await bc.SEndMsG(kind, "[B][C][00FF00]" + message, sender, chat_id, key, iv)
            if packet:
                self.chat.write(packet)
                await self.chat.drain()
        except Exception as e:
            print(f"[CHAT] reply failed: {type(e).__name__}: {e}")

    async def command(self, parts, sender, chat_id, kind):
        """গেমের চ্যাটের কমান্ড: /join, /evo, /exit, /5"""
        name, args = parts[0], parts[1:]
        print(f"[CHAT] {sender}: {' '.join(parts)}")

        async def say(message):
            await self.reply(kind, sender, chat_id, message)

        if not all(a.isdigit() for a in args):
            return await say("Wrong command")
        if name == "/join" and len(args) != 1:
            return await say("/join TEAMCODE")
        if name == "/evo" and not 2 <= len(args) <= 5:
            return await say("/evo UID UID UID UID EMOTECODE")
        if self.lock.locked():
            return await say("Bot is busy, try again")
        async with self.lock:
            key, iv = self.keys
            paid = False
            try:
                if name in ("/exit", "/leave"):
                    await say("Bot left the team")
                    await self.send(await bc.ExiT(None, key, iv))
                    self.joined = ""
                elif name == "/join":
                    if self.joined:
                        await self.send(await bc.ExiT(None, key, iv))
                        await asyncio.sleep(1)
                        self.joined = ""
                    await say(f"Joining team {args[0]}")
                    await self.send(await bc.JoinSq_original(args[0], key, iv))
                    self.joined = args[0]
                elif name == "/evo":
                    if not self.joined:
                        return await say("/join TEAMCODE")
                    if not coins.take(self.owner):   # প্রতি সেন্ডে ১ কয়েন
                        return await say("No coins. Redeem a coupon on the website")
                    paid = True
                    for u in args[:-1]:
                        await self.send(await bc.Emote_k(int(u), int(args[-1]), key, iv, self.region))
                        await asyncio.sleep(0.1)
                    paid = False
                    await say("Emote sent")
                    # ইমোট চালু হওয়ার পরপরই গ্রুপ থেকে বের হয়ে যায়
                    await asyncio.sleep(1)
                    await self.send(await bc.ExiT(None, key, iv))
                    self.joined = ""
                else:   # /5 [UID] - UID না দিলে যে লিখেছে তাকেই ইনভাইট
                    target = int(args[0]) if args else int(sender)
                    self.joined = ""
                    await self.send(await bc.OpEnSq_new(key, iv, self.region))
                    await asyncio.sleep(1.5)
                    await self.send(await bc.cHSq_new(5, int(self.bot_uid), key, iv, self.region))
                    await asyncio.sleep(1.5)
                    for _ in range(3):
                        await self.send(await bc.SEnd_InV_new(5, target, key, iv, self.region))
                        await asyncio.sleep(1)
                    await asyncio.sleep(1)
                    await self.send(await bc.ExiT(None, key, iv))
                    await say("Invite sent")
            except Exception as e:
                if paid:
                    coins.add(self.owner, 1)
                print(f"[CHAT] command failed: {type(e).__name__}: {e}")

    async def session(self):
        r = await core.do_login(self.uid, self.password, self.region_pref)
        if not r:
            raise ConnectionError("login failed")
        key, iv, region = r["key"], r["iv"], r["region"]
        args = (int(r["bot_uid"]), r["token"], int(r["timestamp"]), key, iv)
        chat_auth = bc.create_auth_token_chat(*args, region=region)
        online_auth, _ = bc.build_ob56_online_auth(*args, region=region)
        writers, tasks = [], []

        async def connect(ip, port, auth, every):
            reader, writer = await asyncio.open_connection(ip, int(port))
            writers.append(writer)
            writer.write(auth)
            await writer.drain()
            tasks.append(asyncio.create_task(bc._keepalive_loop(writer, region, every)))
            return reader, writer

        async def read_chat(reader):
            while data := await reader.read(9999):
                h = data.hex()
                if not h.startswith("120000"):
                    continue
                try:
                    d = (await bc.DecodeWhisperMessage(h[10:])).Data
                    sender, chat_id, kind, text = d.uid, d.Chat_ID, d.chat_type, d.msg.strip().lower()
                except Exception:
                    continue
                parts = text.split()
                if parts and parts[0] in COMMANDS and str(sender) != str(self.bot_uid):
                    job = asyncio.create_task(self.command(parts, sender, chat_id, kind))
                    self.jobs.add(job)
                    job.add_done_callback(self.jobs.discard)

        async def read_online(reader):
            while data := await reader.read(9999):
                h = data.hex()
                if not h.startswith("0500"):
                    continue
                # স্কোয়াডে ঢুকলে স্কোয়াড চ্যাটেও যুক্ত হয়, না হলে টিম চ্যাটের কমান্ড আসে না
                try:
                    packet = json.loads(await bc.DeCode_PackEt(h[10:]))
                    owner, chat_code, _ = await bc.GeTSQDaTa(packet)
                    if owner is not None:
                        self.chat.write(await bc.AutH_Chat(3, owner, chat_code, key, iv))
                        await self.chat.drain()
                except Exception:
                    pass

        try:
            # পুরনো প্রজেক্টের মতো: আগে চ্যাট সার্ভার, ১ সেকেন্ড পরে গেম সার্ভার
            chat, self.chat = await connect(r["chat_ip"], r["chat_port"], bytes.fromhex(chat_auth), 8.0)
            chat_task = asyncio.create_task(read_chat(chat))
            tasks.append(chat_task)
            await asyncio.sleep(1)
            online, writer = await connect(r["online_ip"], r["online_port"], online_auth, 3.0)
            online_task = asyncio.create_task(read_online(online))
            tasks.append(online_task)
            self.writer, self.keys = writer, (key, iv)
            self.bot_uid, self.region, self.name = r["bot_uid"], region, r["account_name"]
            self.joined, self.status = "", "online"
            # যেকোনো একটা কানেকশন কেটে গেলে দুইটাই নতুন করে যুক্ত হবে
            done, _ = await asyncio.wait({chat_task, online_task}, return_when=asyncio.FIRST_COMPLETED)
            for t in done:
                t.result()
            self.status = "connecting"
        finally:
            for t in tasks:
                t.cancel()
            for w in writers:
                w.close()

    async def run(self):
        wait = 5
        while True:
            started = time.time()
            try:
                await asyncio.wait_for(self.session(), SESSION)
                self.status = "connecting"
            except asyncio.TimeoutError:
                self.status = "connecting"
            except Exception as e:
                print(f"[BOT] session error: {type(e).__name__}")
                self.status = "failed"
            wait = 5 if time.time() - started > 60 else min(wait * 2, 300)
            await asyncio.sleep(wait)

    def stop(self):
        self.task.cancel()
        self.status = "offline"


def _read():
    try:
        with open(_file, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def _write(data):
    with open(_file + ".tmp", "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(_file + ".tmp", _file)


def _encrypt(text):
    c = AES.new(_key, AES.MODE_GCM)
    body, tag = c.encrypt_and_digest(text.encode())
    return (c.nonce + tag + body).hex()


def _decrypt(value):
    raw = bytes.fromhex(value)
    return AES.new(_key, AES.MODE_GCM, nonce=raw[:16]).decrypt_and_verify(raw[32:], raw[16:32]).decode()


def add(user, uid, password, region):
    """সেভ করে বট চালু করে। সমস্যা হলে মেসেজ ফেরত দেয়।"""
    data = _read()
    if any(v["uid"] == uid and k != user for k, v in data.items()):
        return "This bot UID is already added by another account"
    if user not in data and len(data) >= MAX_BOTS:
        return "Bot limit reached. Contact the owner"
    data[user] = {"uid": uid, "password": _encrypt(password), "region": region}
    _write(data)
    if user in BOTS:
        BOTS[user].stop()
    BOTS[user] = Bot(uid, password, region)
    BOTS[user].owner = user
    return ""


def remove(user):
    data = _read()
    data.pop(user, None)
    _write(data)
    if user in BOTS:
        BOTS.pop(user).stop()


def info(user):
    b = BOTS.get(user)
    return {"uid": b.uid, "region": b.region_pref, "name": b.name, "status": b.status} if b else None


def start(data_dir, secret):
    global _file, _key
    _file = os.path.join(data_dir, "bots.json")
    _key = hashlib.sha256(b"bots" + secret).digest()
    for user, v in _read().items():
        try:
            BOTS[user] = Bot(v["uid"], _decrypt(v["password"]), v["region"])
            BOTS[user].owner = user
        except ValueError:
            print(f"[BOT] could not decrypt the bot of {user}")
