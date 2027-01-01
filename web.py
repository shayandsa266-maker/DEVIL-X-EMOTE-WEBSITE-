# ওয়েবসাইট: বটের সাথে একই প্রসেসে চলে
import asyncio, hashlib, hmac, json, os, re, secrets, time
from urllib.parse import urlsplit
from aiohttp import web
import bot_core as bc
import botpool
import coins
import emote_images
import emote_names

PASSWORD = os.environ.get("PANEL_PASSWORD", "")   # খালি থাকলে পাসওয়ার্ড লাগবে না
ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
USERS = os.path.join(os.environ.get("DATA_DIR") or os.path.dirname(os.path.abspath(__file__)), "users.json")
DATA = os.environ.get("DATA_DIR") or ROOT_DIR
IMAGES = os.path.join(DATA, "images")
CUSTOM = os.path.join(DATA, "custom_emotes.json")
NAMES = os.path.join(DATA, "emote_names.json")
ADMIN_PATH = "/" + (os.environ.get("ADMIN_PATH", "").strip("/") or "admin")
os.makedirs(IMAGES, exist_ok=True)
ADMIN_PASSWORD = "3107932106"   # শুধু এই পাসওয়ার্ডে অ্যাডমিন লগইন হবে
SECRET_FILE = os.path.join(DATA, "secret.key")
if not os.path.exists(SECRET_FILE):
    with open(SECRET_FILE, "wb") as f:
        f.write(secrets.token_bytes(32))
with open(SECRET_FILE, "rb") as f:
    SECRET = f.read()   # রিস্টার্ট হলেও লগইন থাকবে   # রিস্টার্ট হলে আবার লগইন করতে হবে
ROOT = os.path.dirname(os.path.abspath(__file__))

def sign(data):
    return hmac.new(SECRET, data.encode(), hashlib.sha256).hexdigest()

def current_user(req):
    try:
        email, exp, sig = req.cookies.get("session", "").rsplit("|", 2)
        if hmac.compare_digest(sig.encode(), sign(f"{email}|{exp}").encode()) and time.time() < int(exp):
            return email
    except ValueError:
        pass
    return ""

def load_users():
    try:
        with open(USERS, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def hash_pw(password, salt):
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()

async def read_form(req):
    try:
        d = await req.json()
        return str(d.get("username", "")).strip().lower(), str(d.get("password", ""))
    except Exception:
        return "", ""

def set_session(req, res, cookie, value, age=86400):
    https = req.secure or req.headers.get("X-Forwarded-Proto") == "https"
    res.set_cookie(cookie, value, max_age=age, httponly=True, secure=https, samesite="Lax")
    return res

def keep_login(req, res, name):
    # লগইন থেকে যায়, আর এই ফোনে (ব্রাউজারে) অ্যাকাউন্ট আছে বলে চিহ্ন থাকে
    data = f"{name}|{int(time.time()) + 400 * 86400}"
    set_session(req, res, "session", f"{data}|{sign(data)}", 400 * 86400)
    return set_session(req, res, "device", name, 400 * 86400)

def signed_in(req, name, message):
    return keep_login(req, web.json_response({"message": message}), name)

def is_admin(req):
    try:
        exp, sig = req.cookies.get("admin", "").split("|")
        return hmac.compare_digest(sig.encode(), sign("admin:" + ADMIN_PASSWORD + ":" + exp).encode()) and time.time() < int(exp)
    except ValueError:
        return False

async def admin_login(req):
    try:
        pw = str((await req.json())["password"])
    except Exception:
        pw = ""
    await asyncio.sleep(1)
    if not ADMIN_PASSWORD or not hmac.compare_digest(pw.encode(), ADMIN_PASSWORD.encode()):
        return web.json_response({"error": "Wrong password"}, status=401)
    exp = str(int(time.time()) + 86400)
    return set_session(req, web.json_response({"message": "Login successful"}), "admin", f"{exp}|{sign('admin:' + ADMIN_PASSWORD + ':' + exp)}")

async def register(req):
    name, pw = await read_form(req)
    await asyncio.sleep(1)
    if not re.fullmatch(r"[a-z0-9_]{3,20}", name):
        return web.json_response({"error": "Username: 3-20 characters (a-z, 0-9, _)"}, status=400)
    if not 6 <= len(pw) <= 100:
        return web.json_response({"error": "Password must be at least 6 characters"}, status=400)
    if req.cookies.get("device") in load_users() or current_user(req):
        return web.json_response({"error": "This phone already has an account. Please login"}, status=403)
    users = load_users()
    if name in users:
        return web.json_response({"error": "Username already exists"}, status=409)
    if len(users) >= 500:
        return web.json_response({"error": "Account limit reached"}, status=403)
    salt = secrets.token_hex(16)
    users[name] = {"salt": salt, "hash": hash_pw(pw, salt)}
    with open(USERS, "w", encoding="utf-8") as f:
        json.dump(users, f)
    return signed_in(req, name, "Account created")

async def login(req):
    name, pw = await read_form(req)
    await asyncio.sleep(1)
    users = load_users()
    u = users.get(name)
    if not u or len(pw) > 100 or not hmac.compare_digest(u["hash"], hash_pw(pw, u["salt"])):
        return web.json_response({"error": "Wrong username or password"}, status=401)
    device = req.cookies.get("device")
    if device in users and device != name:
        return web.json_response({"error": "This phone already has another account"}, status=403)
    return signed_in(req, name, "Login successful")

def load_custom():
    try:
        with open(CUSTOM, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}

def save_custom(items):
    with open(CUSTOM, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)

def image_ext(data):
    if data.startswith(b"\x89PNG"):
        return "png"
    if data.startswith(b"\xff\xd8\xff"):
        return "jpg"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return "webp"
    return ""

async def admin_page(req):
    return web.FileResponse(os.path.join(ROOT, "web", "admin.html"))

async def admin_list(req):
    if not is_admin(req):
        return web.json_response({"error": "Admin login required"}, status=401)
    return web.json_response({"emotes": all_emotes()})

async def admin_add(req):
    if not is_admin(req):
        return web.json_response({"error": "Admin login required"}, status=401)
    def fail(msg):
        return web.json_response({"error": msg}, status=400)
    form = await req.post()
    code = str(form.get("code", "")).strip()
    name = str(form.get("name", "")).strip()[:40]
    if not re.fullmatch(r"[0-9]{5,12}", code):
        return fail("Enter a valid emote code")
    if not name:
        return fail("Enter the emote name")
    items = load_custom()
    if code not in items and len(items) >= 3000:
        return fail("Emote limit reached")
    image = items.get(code, {}).get("image", "")
    file = form.get("image")
    if hasattr(file, "file"):
        data = file.file.read()
        ext = image_ext(data)
        if not ext or len(data) > 1024 * 1024:
            return fail("Use a PNG, JPG or WEBP image under 1 MB")
        fname = f"{code}_{secrets.token_hex(4)}.{ext}"
        with open(os.path.join(IMAGES, fname), "wb") as f:
            f.write(data)
        if image:
            remove_image(image)
        image = "/images/" + fname
    cat = str(form.get("cat", ""))
    if cat not in ("evos", "rare", "epic", "mythic", "artifact", "upcoming"):
        return fail("Select a category")
    items[code] = {"id": code, "name": name, "image": image, "cat": cat}
    save_custom(items)
    return web.json_response({"message": "Emote saved"})

def remove_image(url):
    try:
        os.remove(os.path.join(IMAGES, os.path.basename(url)))
    except OSError:
        pass

async def admin_delete(req):
    if not is_admin(req):
        return web.json_response({"error": "Admin login required"}, status=401)
    try:
        code = str((await req.json())["code"])
    except Exception:
        return web.json_response({"error": "Bad request"}, status=400)
    items = load_custom()
    item = items.get(code)
    if item and item.get("image"):
        remove_image(item["image"])
    items[code] = {"id": code, "hidden": True}   # আসল তালিকার ইমোটও লুকানো থাকবে
    save_custom(items)
    return web.json_response({"message": "Emote deleted"})

REVIEWS = os.path.join(DATA, "reviews.json")
last_post = {}

def load_reviews():
    try:
        with open(REVIEWS, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return []

def save_reviews(items):
    with open(REVIEWS, "w", encoding="utf-8") as f:
        json.dump(items, f, ensure_ascii=False)

async def review_list(req):
    return web.json_response({"reviews": load_reviews(), "user": current_user(req)})

async def _review_add(req):
    def fail(msg, status=400):
        return web.json_response({"error": msg}, status=status)
    user = current_user(req)
    if not user:
        return fail("Please login first", 401)
    if time.time() - last_post.get(user, 0) < 3:
        return fail("Please wait a moment", 429)
    form = await req.post()
    text = str(form.get("text", "")).strip()[:500]
    image, data, ext = "", b"", ""
    file = form.get("image")
    if hasattr(file, "file"):
        data = file.file.read()
        ext = image_ext(data)
        if not ext or len(data) > 1024 * 1024:
            return fail("Use a PNG, JPG or WEBP photo under 1 MB")
    if not text and not data:
        return fail("Write something or add a photo")
    if data:
        fname = f"r_{secrets.token_hex(8)}.{ext}"
        with open(os.path.join(IMAGES, fname), "wb") as f:
            f.write(data)
        image = "/images/" + fname
    items = load_reviews()
    items.append({"id": secrets.token_hex(6), "user": user, "text": text, "image": image, "time": int(time.time())})
    for old in items[:-300]:
        if old["image"]:
            remove_image(old["image"])
    save_reviews(items[-300:])
    last_post[user] = time.time()
    return web.json_response({"message": "Posted"})

async def review_add(req):
    try:
        return await _review_add(req)
    except Exception as e:
        print(f"[REVIEW] {type(e).__name__}: {e}")
        return web.json_response({"error": f"Server: {type(e).__name__}"}, status=500)

async def review_delete(req):
    if not is_admin(req):
        return web.json_response({"error": "Admin login required"}, status=401)
    try:
        rid = str((await req.json())["id"])
    except Exception:
        return web.json_response({"error": "Bad request"}, status=400)
    items = load_reviews()
    for r in items:
        if r["id"] == rid and r["image"]:
            remove_image(r["image"])
    save_reviews([r for r in items if r["id"] != rid])
    return web.json_response({"message": "Review deleted"})

# হোম পেজের দুইটা জয়েন বাটনের লিংক (অ্যাডমিন প্যানেল থেকে বদলানো যায়)
LINKS = os.path.join(DATA, "links.json")
LINK_KEYS = ("money", "website", "redeem")

def load_links():
    try:
        with open(LINKS, encoding="utf-8") as f:
            saved = json.load(f)
    except (FileNotFoundError, ValueError):
        saved = {}
    return {k: str(saved.get(k, "")) for k in LINK_KEYS}

def clean_link(url):
    url = url.strip()
    if not url:
        return ""   # খালি রাখলে লিংক মুছে যাবে
    if "://" not in url:
        url = "https://" + url
    try:
        p = urlsplit(url)
        ok = p.scheme in ("http", "https") and "." in (p.hostname or "")
    except ValueError:
        ok = False
    return url if ok and len(url) <= 500 and not re.search(r"\s", url) else None

async def link_list(req):
    if not is_admin(req):
        return web.json_response({"error": "Admin login required"}, status=401)
    return web.json_response({"links": load_links()})

async def link_save(req):
    if not is_admin(req):
        return web.json_response({"error": "Admin login required"}, status=401)
    try:
        d = await req.json()
        links = {k: clean_link(str(d.get(k, ""))) for k in LINK_KEYS}
    except Exception:
        return web.json_response({"error": "Bad request"}, status=400)
    if None in links.values():
        return web.json_response({"error": "Enter a valid link (https://...)"}, status=400)
    with open(LINKS, "w", encoding="utf-8") as f:
        json.dump(links, f)
    return web.json_response({"message": "Links saved", "links": links})

MY_NAMES = os.path.join(DATA, "my_names.json")

async def names_save(req):
    if not is_admin(req):
        return web.json_response({"error": "Admin login required"}, status=401)
    try:
        text = str((await req.json())["text"])
    except Exception:
        return web.json_response({"error": "Bad request"}, status=400)
    new = dict(re.findall(r"^\s*(\d{5,12})[\s=,:-]+(\S.{0,39}?)\s*$", text, re.M))
    if not new:
        return web.json_response({"error": "Write: code name (one per line)"}, status=400)
    names = {**emote_names.load(MY_NAMES), **new}
    with open(MY_NAMES, "w", encoding="utf-8") as f:
        json.dump(names, f, ensure_ascii=False)
    custom = load_custom()   # নিজের যোগ করা ইমোটের নামও বদলাবে
    for code, name in new.items():
        if code in custom and not custom[code].get("hidden"):
            custom[code]["name"] = name
    save_custom(custom)
    return web.json_response({"message": f"{len(new)} names saved"})

def all_emotes():
    with open(os.path.join(ROOT, "emotes.json"), encoding="utf-8") as f:
        emotes = list(json.load(f).values())
    # ছবি ইমোট কোড দিয়ে অনলাইন থেকে আসে (অ্যাডমিনের আপলোড করা ছবি থাকলে সেটাই দেখায়)
    for e in emotes:   # ডাউনলোড হয়ে থাকলে সার্ভারের ছবি
        if os.path.exists(os.path.join(IMAGES, emote_images.name(e["id"]))):
            e["local"] = "/images/" + emote_images.name(e["id"])
    custom = load_custom()
    emotes = [{**e, "image": e.get("local") or emote_images.SOURCES[0].format(e["id"])} for e in emotes]
    custom = load_custom()
    real = emote_names.load(NAMES)
    emotes = [{**e, "name": e["name"] if e.get("v") else real.get(str(e["id"]), e["name"])} for e in emotes]
    built = {str(e["id"]): e for e in emotes}   # ছবি না দিলে আগের ছবিই থাকবে
    custom = {k: {**v, "image": v.get("image") or built.get(k, {}).get("image", "")} for k, v in custom.items()}
    emotes = list(custom.values()) + [e for e in emotes if str(e["id"]) not in custom]
    mine = emote_names.load(MY_NAMES)   # অ্যাডমিনের দেওয়া নাম সবার আগে
    emotes = [{**e, "name": mine.get(str(e["id"]), e["name"])} for e in emotes]
    emotes = list({str(e["id"]): e for e in reversed(emotes)}.values())[::-1]   # একই কোড একবার
    return [e for e in emotes if not e.get("hidden")]

async def state(req):
    emotes = all_emotes()
    user = current_user(req)
    bot = botpool.info(user) if user else None   # শুধু নিজের বটের তথ্য
    res = web.json_response({"online": bool(bot and bot["status"] == "online"), "locked": bool(PASSWORD),
                              "emotes": emotes, "user": user, "bot": bot, "links": load_links(),
                              "coins": coins.balance(user) if user else None})
    return keep_login(req, res, user) if user else res

async def redeem(req):
    user = current_user(req)
    if not user:
        return web.json_response({"error": "Please login first"}, status=401)
    await asyncio.sleep(1)   # বারবার কোড আন্দাজ করা ধীর করতে
    try:
        code = str((await req.json()).get("code", ""))
    except Exception:
        return web.json_response({"error": "Bad request"}, status=400)
    amount, error = coins.redeem(user, code)
    if error:
        return web.json_response({"error": error}, status=400)
    return web.json_response({"message": f"{amount} coins added"})

# ফ্রি কুপন ওয়েবসাইট (/coupon): প্রতি অ্যাকাউন্টে অন্তত ১ সেকেন্ড বিরতি
# Free reward: successful account verification credits coins directly.
FREE = os.path.join(DATA, "free.json")
FREE_COOLDOWN_SECONDS = 1
_free_lock = asyncio.Lock()

def load_free():
    data = emote_names.load(FREE)
    return {"coins": 20, "users": data.get("users", {})}

def save_free(data):
    tmp = FREE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, FREE)

async def coupon_page(req):
    return web.FileResponse(os.path.join(ROOT, "web", "coupon.html"))

async def free_coupon(req):
    user = current_user(req)
    if not user:
        return web.json_response({"error": "Login on the main page, then verify"}, status=401)
    if req.method == "GET":
        data = load_free()
        last = data["users"].get(user) or {}
        remaining = max(0.0, FREE_COOLDOWN_SECONDS - (time.time() - float(last.get("time", 0))))
        return web.json_response({"used": remaining > 0, "remaining": round(remaining, 2)})
    async with _free_lock:
        data = load_free()
        last = data["users"].get(user) or {}
        remaining = FREE_COOLDOWN_SECONDS - (time.time() - float(last.get("time", 0)))
        if remaining > 0:
            return web.json_response({"error": "Please wait 1 second before claiming again",
                                      "used": True, "remaining": round(remaining, 2)}, status=429)
        amount = int(data.get("coins", 20))
        if not 1 <= amount <= 100000:
            return web.json_response({"error": "Reward is not configured"}, status=500)
        coins.add(user, amount)
        data["users"][user] = {"time": time.time(), "coins": amount}
        save_free(data)
        return web.json_response({"message": f"{amount} coins added to your account",
                                  "coins_added": amount, "balance": coins.balance(user)})

async def bot_add(req):
    def fail(msg, status=400):
        return web.json_response({"error": msg}, status=status)
    user = current_user(req)
    if not user:
        return fail("Please login first", 401)
    try:
        d = await req.json()
        uid, pw = str(d.get("uid", "")).strip(), str(d.get("password", "")).strip()
        region = str(d.get("region", "BD")).upper()
    except Exception:
        return fail("Bad request")
    if not re.fullmatch(r"[0-9]{6,15}", uid):
        return fail("Enter a valid bot UID")
    if not 1 <= len(pw) <= 200:
        return fail("Enter the bot password")
    if region not in ("BD", "IND", "ID", "ME", "PK", "SG"):
        return fail("Unknown region")
    error = botpool.add(user, uid, pw, region)
    return fail(error) if error else web.json_response({"message": "Bot added. Connecting..."})

async def bot_remove(req):
    user = current_user(req)
    if not user:
        return web.json_response({"error": "Please login first"}, status=401)
    botpool.remove(user)
    return web.json_response({"message": "Bot removed"})

async def act(req):
    def fail(msg, status=400):
        return web.json_response({"error": msg}, status=status)
    user = current_user(req)
    if not user:
        return fail("Please login first", 401)
    try:
        d = await req.json()
        kind = d.get("kind")
        uids = [u for u in (str(x).strip() for x in d.get("uids", [])) if u][:4]
        team, code = str(d.get("team", "")).strip(), str(d.get("code", ""))
    except Exception:
        return fail("Bad request")
    if PASSWORD and not hmac.compare_digest(str(d.get("password", "")).encode(), PASSWORD.encode()):
        await asyncio.sleep(1)
        return fail("Wrong password", 401)
    if kind not in ("join", "emote", "exit", "five"):
        return fail("Unknown action")
    if kind in ("emote", "five") and not (uids and all(u.isdigit() and 6 <= len(u) <= 15 for u in uids)):
        return fail("Enter a valid player UID")
    if kind == "join" and not team.isdigit():
        return fail("Enter the team code")
    if kind == "emote" and not (code.isdigit() and (not team or team.isdigit())):
        return fail("Enter a valid emote code")
    bot = botpool.BOTS.get(user)
    if not bot:
        return fail("Add your bot account first", 409)
    if not bot.online():
        return fail("Your bot is offline", 503)
    if bot.lock.locked():
        return fail("Your bot is busy, try again", 429)
    async with bot.lock:
        key, iv = bot.keys
        region = bot.region
        send = bot.send
        paid = False
        try:
            if kind == "exit":
                await send(await bc.ExiT(None, key, iv))
                bot.joined = ""
                return web.json_response({"message": "Bot left the team"})
            if kind == "emote" and (team or bot.joined):
                if not coins.take(user):   # প্রতি সেন্ডে ১ কয়েন
                    return fail("No coins. Redeem a coupon", 402)
                paid = True
            if kind in ("join", "emote"):
                if kind == "emote" and not (team or bot.joined):
                    return fail("Enter the team code")
                # /join: সবসময় নতুন করে জয়েন; /evo: আগে থেকে ওই টিমে থাকলে আর জয়েন করে না
                if kind == "join" or (team and bot.joined != team):
                    if bot.joined:
                        await send(await bc.ExiT(None, key, iv))
                        await asyncio.sleep(1)
                        bot.joined = ""
                    await send(await bc.JoinSq_original(team, key, iv))
                    bot.joined = team
                    await asyncio.sleep(3)
                if kind == "join":
                    return web.json_response({"message": "Bot joined the team"})
                # /evo <uid...> <emote code>
                print(f"[WEB] evo uids={uids} code={code} region={region}")
                for u in uids:
                    await send(await bc.Emote_k(int(u), int(code), key, iv, region))
                    await asyncio.sleep(0.1)
                # ইমোট চালু হওয়ার পরপরই গ্রুপ থেকে বের হয়ে যায়
                await asyncio.sleep(1)
                await send(await bc.ExiT(None, key, iv))
                bot.joined = ""
                return web.json_response({"message": "Emote sent, bot left the team"})
            # /5 <uid>
            bot.joined = ""
            await send(await bc.OpEnSq_new(key, iv, region))
            await asyncio.sleep(1.5)
            await send(await bc.cHSq_new(5, int(bot.bot_uid), key, iv, region))
            await asyncio.sleep(1.5)
            for _ in range(3):
                await send(await bc.SEnd_InV_new(5, int(uids[0]), key, iv, region))
                await asyncio.sleep(1)
            await asyncio.sleep(1)
            await send(await bc.ExiT(None, key, iv))
            return web.json_response({"message": "Invite sent"})
        except Exception as e:
            if paid:
                coins.add(user, 1)
            print(f"[WEB] {e}")
            return fail("Bot could not do that", 500)

async def page(req):
    return web.FileResponse(os.path.join(ROOT, "web", "index.html"))

async def start():
    app = web.Application(client_max_size=2 * 1024 * 1024)
    app.router.add_get("/", page)
    app.router.add_get(ADMIN_PATH, admin_page)
    app.router.add_post(ADMIN_PATH + "/login", admin_login)
    app.router.add_get(ADMIN_PATH + "/list", admin_list)
    app.router.add_post(ADMIN_PATH + "/add", admin_add)
    app.router.add_post(ADMIN_PATH + "/delete", admin_delete)
    app.router.add_get(ADMIN_PATH + "/links", link_list)
    app.router.add_post(ADMIN_PATH + "/links", link_save)
    app.router.add_static("/images/", IMAGES)
    app.router.add_static("/static/", os.path.join(ROOT, "web", "static"))
    app.router.add_post(ADMIN_PATH + "/names", names_save)
    app.router.add_get("/api/reviews", review_list)
    app.router.add_post("/api/review", review_add)
    app.router.add_post(ADMIN_PATH + "/review-delete", review_delete)
    app.router.add_get("/api/state", state)
    app.router.add_post("/api/redeem", redeem)
    app.router.add_get("/coupon", coupon_page)
    app.router.add_get("/api/free", free_coupon)
    app.router.add_post("/api/free", free_coupon)
    app.router.add_post("/api/act", act)
    app.router.add_post("/api/bot", bot_add)
    app.router.add_post("/api/bot/remove", bot_remove)
    app.router.add_post("/api/login", login)
    app.router.add_post("/api/register", register)
    botpool.start(DATA, SECRET)
    global images_task   # পেছনে ছবি নামে, ওয়েবসাইট সাথে সাথে চালু হয়
    images_task = asyncio.create_task(emote_images.download(os.path.join(ROOT, "emotes.json"), IMAGES))
    names_task = asyncio.create_task(emote_names.download(NAMES))
    runner = web.AppRunner(app)
    await runner.setup()
    port = int(os.environ.get("PORT", 8080))
    await web.TCPSite(runner, "0.0.0.0", port).start()
    print(f"[WEB] Website running on port {port}")
