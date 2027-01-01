# ইমোটের আসল নাম অনলাইন থেকে নামিয়ে data ফোল্ডারে রাখে
import json
import aiohttp

SOURCES = [
    "https://raw.githubusercontent.com/0xMe/ItemID2/main/assets/data/itemData.json",
    "https://0xme.github.io/ItemID2/assets/data/itemData.json",
]

def parse(data):
    names, stack = {}, [data]
    while stack:
        x = stack.pop()
        if isinstance(x, list):
            stack.extend(x)
        elif isinstance(x, dict):
            code = str(x.get("itemID") or x.get("itemId") or x.get("id") or "")
            name = next((v for v in (x.get("name"), x.get("description"))
                         if isinstance(v, str) and 0 < len(v.strip()) <= 40 and "_" not in v), None)
            if code.startswith("909") and isinstance(name, str) and 0 < len(name.strip()) <= 40:
                names[code] = name.strip()
            stack.extend(v for v in x.values() if isinstance(v, (dict, list)))
    return names

def load(path):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}

async def download(path):
    for url in SOURCES:
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as s:
                async with s.get(url) as r:
                    r.raise_for_status()
                    names = parse(await r.json(content_type=None))
            if names:
                with open(path, "w", encoding="utf-8") as f:
                    json.dump(names, f, ensure_ascii=False)
                print(f"Emote names: {len(names)} loaded")
                return
            print(f"Emote names: nothing found at {url}")
        except Exception as e:
            print(f"Emote names: {url} failed: {e}")
