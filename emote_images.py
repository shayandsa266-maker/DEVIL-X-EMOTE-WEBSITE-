# ইমোটের আসল ছবি সার্ভারে একবার ডাউনলোড করে images/ ফোল্ডারে রাখে
import asyncio, json, os
import aiohttp

SOURCES = ("https://cdn.jsdelivr.net/gh/ShahGCreator/icon@main/PNG/{}.png",
           "https://cdn.jsdelivr.net/gh/Shahilali5/FFICONS@main/PNG/{}.png")

def name(code):
    return f"emote_{code}.png"

async def download(emotes_file, folder):
    os.makedirs(folder, exist_ok=True)
    with open(emotes_file, encoding="utf-8") as f:
        codes = sorted({str(e["id"]) for e in json.load(f).values() if str(e["id"]).isdigit()})
    limit = asyncio.Semaphore(8)

    async def one(session, code):
        path = os.path.join(folder, name(code))
        if os.path.exists(path):
            return True
        for url in SOURCES:
            try:
                async with limit, session.get(url.format(code)) as r:
                    data = await r.read() if r.status == 200 else b""
                if data.startswith(b"\x89PNG") and len(data) < 2_000_000:
                    with open(path + ".tmp", "wb") as f:
                        f.write(data)
                    os.replace(path + ".tmp", path)
                    return True
            except Exception:
                pass
        return False

    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
        done = await asyncio.gather(*(one(session, c) for c in codes))
    missing = [c for c, ok in zip(codes, done) if not ok]
    print(f"[IMG] {len(codes) - len(missing)}/{len(codes)} emote images ready")
    if missing:
        print("[IMG] missing:", " ".join(missing))
