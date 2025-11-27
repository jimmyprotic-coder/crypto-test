import asyncio
import websockets
import json
import telegram
from flask import Flask
from threading import Thread
import os

# --- تنظیمات ---
TOKEN = "6459611707:AAEZn1fuHHwF_ky14gYYoL1FEWuYh0bA4GE"

WS_URL = "wss://socket.coinex.com/"

TARGET_COINS = [
    "BTCUSDT", "ETHUSDT", "DOGEUSDT", "PEPEUSDT", "SHIBUSDT", 
    "SOLUSDT", "XRPUSDT", "ADAUSDT", "BNBUSDT", "TRXUSDT",
    "MATICUSDT", "LTCUSDT", "DOTUSDT", "AVAXUSDT", "LINKUSDT",
    "FTMUSDT", "ATOMUSDT", "NEARUSDT", "UNIUSDT", "FILUSDT"
]

# متغیر حساسیت (که قراره تغییرش بدی)
# پیش‌فرض: 0.5 درصد
current_threshold = 0.5 

# --- بخش سرور وب (Koyeb Alive) ---
app = Flask('')

@app.route('/')
def home():
    return f"✅ Hunter Active! Threshold: {current_threshold}%"

def run_http():
    app.run(host='0.0.0.0', port=8000)

def keep_alive():
    t = Thread(target=run_http)
    t.start()

# --- بخش ربات ---
bot = telegram.Bot(token=TOKEN)
chat_id = None
market_memory = {}
last_update_id = 0 # برای اینکه پیام تکراری نخونیم

# 1. تابع شنود دستورات تلگرام (موازی با شکار)
async def command_listener():
    global current_threshold, chat_id, last_update_id
    print("👂 Command Listener Started...")
    
    while True:
        try:
            # دریافت پیام‌های جدید
            updates = await bot.get_updates(offset=last_update_id + 1, timeout=1)
            
            for u in updates:
                last_update_id = u.update_id
                
                # اگر پیام متنی بود
                if u.message and u.message.text:
                    text = u.message.text
                    sender_id = u.message.chat_id
                    
                    # ذخیره آیدی ادمین (اولین کسی که پیام بده)
                    if chat_id is None:
                        chat_id = sender_id
                        await bot.send_message(chat_id, text=f"🦅 ربات متصل شد!\nحساسیت فعلی: {current_threshold}%\nبرای تغییر بنویس: /set عدد")

                    # دستور تغییر حساسیت (مثلا: /set 2.5)
                    if text.startswith("/set"):
                        try:
                            # جدا کردن عدد از متن
                            parts = text.split()
                            if len(parts) == 2:
                                new_val = float(parts[1])
                                current_threshold = new_val
                                await bot.send_message(sender_id, text=f"✅ حساسیت آپدیت شد: <b>{new_val}%</b>", parse_mode='HTML')
                                print(f"Threshold updated to {new_val}")
                            else:
                                await bot.send_message(sender_id, text="❌ فرمت غلطه. بنویس: /set 1.5")
                        except ValueError:
                            await bot.send_message(sender_id, text="❌ فقط عدد انگلیسی بزن.")
                            
        except Exception as e:
            # خطای شبکه تلگرام (موقتی)
            pass
            
        await asyncio.sleep(2) # هر 2 ثانیه چک کن

# 2. تابع شکارچی
async def crypto_hunter():
    global current_threshold
    print("--- Connecting to Market ---")
    
    # حلقه اتصال مجدد (اگر قطع شد دوباره وصل شه)
    while True:
        try:
            async with websockets.connect(WS_URL) as websocket:
                subscribe_msg = {
                    "method": "state.subscribe",
                    "params": TARGET_COINS,
                    "id": 1
                }
                await websocket.send(json.dumps(subscribe_msg))
                
                while True:
                    msg = await websocket.recv()
                    data = json.loads(msg)
                    
                    if "params" in data:
                        deal_data = data["params"][0]
                        for coin, info in deal_data.items():
                            current_price = float(info['last'])
                            
                            if coin not in market_memory:
                                market_memory[coin] = current_price
                                continue
                            
                            old_price = market_memory[coin]
                            if old_price == 0: continue

                            change_percent = ((current_price - old_price) / old_price) * 100
                            
                            # استفاده از متغیر حساسیتِ قابل تغییر
                            if abs(change_percent) >= current_threshold:
                                emoji = "🚀" if change_percent > 0 else "🩸"
                                direction = "PUMP" if change_percent > 0 else "DUMP"
                                
                                txt = (
                                    f"{emoji} <b>{direction}!</b>\n"
                                    f"💎 <b>#{coin.replace('USDT','')}</b>\n"
                                    f"💰 {current_price}\n"
                                    f"📊 {change_percent:.2f}%"
                                )
                                
                                if chat_id:
                                    try:
                                        await bot.send_message(chat_id=chat_id, text=txt, parse_mode='HTML')
                                    except: pass
                                
                                market_memory[coin] = current_price
                                
        except Exception as e:
            print(f"Socket Disconnected: {e}")
            await asyncio.sleep(5)

# 3. اجرای همزمان
async def main():
    keep_alive()
    # اجرای همزمان شکارچی و شنونده دستورات
    await asyncio.gather(
        command_listener(),
        crypto_hunter()
    )

if __name__ == "__main__":
    asyncio.run(main())
