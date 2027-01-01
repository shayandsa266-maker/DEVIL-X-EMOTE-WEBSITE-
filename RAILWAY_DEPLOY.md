# Railway deployment

- Deploy this project as one Railway service. `railway.json` starts `python main.py`; that process starts the website and bot manager together.
- Add a Railway Volume and mount it at `/data` (or set `DATA_DIR=/data`) so account, coin, bot and settings JSON files persist across deploys.
- The admin password is fixed in `web.py`; the `ADMIN_PASSWORD` variable is ignored.
- Optional: set `PANEL_PASSWORD` if the bot-side feature needs it, and `ADMIN_PATH` to customize the admin URL.
- The coupon page is `/coupon`. A logged-in account can claim the configured reward once every 24 hours. The server credits coins directly; no coupon code or redeem step is used.
- Admin panel no longer has coupon creation or deletion. Reward amount defaults to 20 coins and is stored in `free.json` under `DATA_DIR`; change the `coins` default in `web.py` if you intentionally want a different fixed reward.
- Keep `numReplicas` at 1: this JSON-file data store is not designed for multiple concurrent Railway replicas.
