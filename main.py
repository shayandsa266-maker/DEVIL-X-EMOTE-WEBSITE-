
import asyncio
import time
import sys
import os
from cfonts import render

import shutil

# Railway Volume থাকলে সব ডাটা সেখানে থাকে (রিডিপ্লয় করলেও মোছে না)
if os.environ.get("RAILWAY_VOLUME_MOUNT_PATH"):
    os.environ.setdefault("DATA_DIR", os.environ["RAILWAY_VOLUME_MOUNT_PATH"])
if os.environ.get("DATA_DIR"):
    os.makedirs(os.environ["DATA_DIR"], exist_ok=True)
    here = os.path.dirname(os.path.abspath(__file__))
    for n in ("users.json", "coins.json", "bots.json", "custom_emotes.json", "secret.key"):
        old, new = os.path.join(here, n), os.path.join(os.environ["DATA_DIR"], n)
        if os.path.exists(old) and not os.path.exists(new):
            shutil.copy(old, new)   # আগের ডাটা প্রথমবার কপি হয়

# একবারই চলে: পুরনো সব অ্যাকাউন্ট, বট, কয়েন ও রিভিউ মুছে দেয়
def reset_old_data():
    data = os.environ.get("DATA_DIR") or os.path.dirname(os.path.abspath(__file__))
    done = os.path.join(data, "reset_2026_12_31.done")
    if os.path.exists(done):
        return
    for n in ("users.json", "coins.json", "bots.json", "free.json", "reviews.json", "secret.key"):
        path = os.path.join(data, n)
        if os.path.exists(path):
            os.remove(path)
    images = os.path.join(data, "images")
    if os.path.isdir(images):
        for n in os.listdir(images):
            if n.startswith("r_"):   # রিভিউয়ের ছবি
                os.remove(os.path.join(images, n))
    open(done, "w").close()
    print("[RESET] old account data cleared")

reset_old_data()

import web

import random

def get_random_color():
    colors = [
        "FF0000",
        "00FF00",
        "0000FF",
        "FFFF00",
        "FF00FF",
        "00FFFF",
        "FF66CC",
        "FFD700"
    ]
    return random.choice(colors)


def log(level, message):
    icons = {
        "INFO":  ("\033[1;36m", "ℹ"),
        "OK":    ("\033[1;32m", "✔"),
        "WAIT":  ("\033[1;33m", "⏳"),
        "WARN":  ("\033[1;33m", "⚠"),
        "ERROR": ("\033[1;31m", "✘"),
        "BOT":   ("\033[1;35m", "★"),
    }

    color, icon = icons.get(
        level,
        ("\033[1;37m", "•")
    )

    reset = "\033[0m"
    timestamp = time.strftime("%H:%M:%S")

    print(
        f"\033[1;90m[{timestamp}]{reset} "
        f"{color}{icon} {level:<5}{reset} │ {message}"
    )
#________________________________________________________POLLOB YT UI________________#


def log(level, message):
    icons = {
        "INFO": ("\033[1;36m", "ℹ"),
        "OK": ("\033[1;32m", "✔"),
        "WAIT": ("\033[1;33m", "⏳"),
        "WARN": ("\033[1;33m", "⚠"),
        "ERROR": ("\033[1;31m", "✘"),
        "BOT": ("\033[1;35m", "★"),
    }

    color, icon = icons.get(level, ("\033[1;37m", "•"))
    reset = "\033[0m"
    ts = time.strftime("%H:%M:%S")

    print(f"\033[1;90m[{ts}]{reset} {color}{icon} {level:<5}{reset} │ {message}")



def print_banner():
    color = get_random_color()

    print(f"\033[1;35m{'═' * 60}\033[0m")
    print(render("💎 POLLOB YT 💎", colors=["red", "white"], align="center"))
    print(render("PREMIUM TCP BOT", colors=["red", "white"], align="center"))
    print(f"\033[1;35m{'═' * 60}\033[0m")
    print(render("★ EVO • TEAM • MATCH ★", colors=["cyan", "white"], align="center"))
    print(render("© POLLOB YT BOT PREMIUM", colors=["yellow", "white"], align="center"))
    print(f"\033[1;35m{'═' * 60}\033[0m")

def print_box(title, lines, color="\033[1;35m"):
    width = 60
    reset = "\033[0m"

    print(f"\n{color}┌{'─' * width}┐{reset}")
    print(f"{color}│{reset} {title.center(width - 1)}{color}│{reset}")
    print(f"{color}├{'─' * width}┤{reset}")

    for line in lines:
        print(f"{color}│{reset} {line:<{width - 1}}{color}│{reset}")

    print(f"{color}└{'─' * width}┘{reset}")


def print_line(title, value, icon="➤"):
    print(
        f"  {icon} \033[1;36m{title:<14}\033[0m : "
        f"\033[1;33m{value}\033[0m"
    )



async def StarTinG():
    print_banner()
    await web.start()
    log("BOT", "ওয়েবসাইট চালু হয়েছে। প্রত্যেকে নিজের বট অ্যাকাউন্ট ওয়েবসাইট থেকে যোগ করবে।")
    await asyncio.Event().wait()


def open_telegram_channel():
    """Open the POLLOB RAYP Telegram channel, then wait for the user to return."""
    import subprocess

    channel_url = "https://t.me/pollobrayp"
    log("INFO", "Telegram চ্যানেল খোলা হচ্ছে: " + channel_url)

    opened = False
    try:
        # Android intent opens the link in Telegram when it is installed
        # and registered for t.me links; otherwise Android may use a browser.
        result = subprocess.run(
            ["am", "start", "-a", "android.intent.action.VIEW", "-d", channel_url],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
        opened = (result.returncode == 0)
    except (FileNotFoundError, OSError):
        pass

    if not opened:
        try:
            subprocess.run(
                ["termux-open-url", channel_url],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
            opened = True
        except (FileNotFoundError, OSError):
            pass

    if opened:
        try:
            input("\\nTelegram দেখে Termux-এ ফিরে এসে Enter চাপুন, তারপর বট চালু হবে...")
        except EOFError:
            log("WARN", "ইন্টারঅ্যাকটিভ টার্মিনাল পাওয়া যায়নি; বট চালু হচ্ছে।")
    else:
        log("WARN", "Telegram লিংক অটো-খোলা যায়নি। নিজে খুলুন: " + channel_url)
        try:
            input("Termux-এ ফিরে এসে Enter চাপুন, তারপর বট চালু হবে...")
        except EOFError:
            pass


if __name__ == '__main__':
    try:
        if sys.stdin and sys.stdin.isatty():   # সার্ভারে Enter চাপার জন্য অপেক্ষা করবে না
            open_telegram_channel()
        asyncio.run(StarTinG())
    except KeyboardInterrupt:
        print("\nবট বন্ধ করা হয়েছে।")
