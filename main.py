import asyncio
import websockets
import json
import telegram
from telegram.request import HTTPXRequest # برای تنظیم تایم‌اوت
from flask import Flask
from threading import Thread
import time

# --- تنظیمات ---
TOKEN = "6459611707:AAEZn1fuHHwF_ky14gYYoL1FEWuYh0bA4GE"
WS_URL = "wss://socket.coinex.com/"
TARGET_COINS = ["BTCUSDT", "ETHUSDT", "DOGEUSDT", "PEPEUSDT", "SHIBUSDT", "SOLUSDT"]
PUMP_THRESHOLD = 0.5 

# --- سرور بیدارباش ---
app = Flask('')
@app.route('/')
def home(): return "✅ Robot is ALIVE and FIGHTING!"
def run_http(): app.run(host='0.0.0.0', port=7860)
def keep_alive(): Thread(target=run_http).start()

# --- تنظیمات تلگرام (ضد هنگ) ---
# این خط باعث میشه اگر تلگرام فیلتر بود یا جواب نداد، ربات گیر نکنه
request = HTTPXRequest(connection_pool_size=8, connect_timeout=10, read_timeout=10)
bot = telegram.Bot(token=TOKEN, request=request)

chat_id = None
last_update_id = 0

# تابع چاپ پیام (که حتما در لاگ دیده بشه)
def log(text):
    print(f"📝 {text}", flush=True)

async def command_listener():
    global chat_id, last_update_id
    log("SYSTEM: Command Listener Started... Waiting for /start")
    
    while True:
        try:
            # دریافت پیام‌ها با تایم‌اوت کوتاه
            updates = await bot.get_updates(offset=last_update_id + 1, timeout=5)
            
            for u in updates:
                last_update_id = u.update_id
                
                if u.message and u.message.text:
                    text = u.message.text
                    sender = u.message.chat_id
                    log(f"📩 New Message from {sender}: {text}")
                    
                    # ذخیره رئیس
                    if chat_id is None:
                        chat_id = sender
                        log(f"👑 ADMIN FOUND: {chat_id}")
                        await bot.send_message(chat_id, text="🦅 <b>سلام قربان! ربات به هوش آمد.</b>\nاتصال به بازار برقرار شد.", parse_mode='HTML')
                    
                    if text == "/start":
                         await bot.send_message(sender, text="✅ من آنلاینم! منتظر شکارم...")

        except Exception as e:
            log(f"⚠️ Telegram Connection Error: {e}")
            await asyncio.sleep(5)

async def crypto_hunter():
    log("SYSTEM: Crypto Hunter Engine Started")
    while True:
        try:
            log(f"🔌 Connecting to Coinex WebSocket...")
            async with websockets.connect(WS_URL) as websocket:
                log("✅ WebSocket Connected!")
                await websocket.send(json.dumps({"method": "state.subscribe", "params": TARGET_COINS, "id": 1}))
                
                while True:
                    msg = await websocket.recv()
                    # اینجا فقط برای اینکه قطع نشه دیتا میگیریم
                    # لاجیک اصلی رو بعدا اضافه میکنیم، الان فقط میخوایم ربات جواب بده
                    pass
