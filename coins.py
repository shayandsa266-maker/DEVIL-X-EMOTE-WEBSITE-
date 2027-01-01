# কয়েন ও কুপন (coins.json ফাইলে থাকে)
import json, os, re, secrets

FILE = os.path.join(os.environ.get("DATA_DIR") or os.path.dirname(os.path.abspath(__file__)), "coins.json")
START = 20   # প্রতিটি নতুন অ্যাকাউন্ট পায়

def _read():
    try:
        with open(FILE, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"balance": {}, "coupons": {}}

def _write(d):
    with open(FILE + ".tmp", "w", encoding="utf-8") as f:
        json.dump(d, f)
    os.replace(FILE + ".tmp", FILE)

def balance(user):
    return _read()["balance"].get(user, START)

def add(user, n):
    d = _read()
    d["balance"][user] = d["balance"].get(user, START) + n
    _write(d)

def take(user):
    """১ কয়েন কাটে; কয়েন না থাকলে False"""
    if balance(user) < 1:
        return False
    add(user, -1)
    return True

def coupons():
    return _read()["coupons"]

def create(code, amount, uses):
    code = code.strip().upper() or secrets.token_hex(4).upper()
    if not re.fullmatch(r"[A-Z0-9-]{4,20}", code):
        return None, "Code: 4-20 letters or numbers"
    if not (1 <= amount <= 100000 and 1 <= uses <= 100000):
        return None, "Coins and users must be 1-100000"
    d = _read()
    if code in d["coupons"]:
        return None, "This code already exists"
    d["coupons"][code] = {"coins": amount, "uses": uses, "used_by": []}
    _write(d)
    return code, None

def delete(code):
    d = _read()
    d["coupons"].pop(code, None)
    _write(d)

def redeem(user, code):
    d = _read()
    c = d["coupons"].get(code.strip().upper())
    if not c:
        return None, "Wrong coupon code"
    if user in c["used_by"]:
        return None, "You already used this coupon"
    if len(c["used_by"]) >= c["uses"]:
        return None, "This coupon is finished"
    c["used_by"].append(user)
    d["balance"][user] = d["balance"].get(user, START) + c["coins"]
    _write(d)
    return c["coins"], None
