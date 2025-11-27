import asyncio
import websockets
import json
import telegram
from flask import Flask
from threading import Thread
import os

# --- تنظیمات ---
TOKEN = "6459611707:AAEZn1fuHHwF_ky14gYYoL1FEWuYh0bA4GE"

# آدرس وب‌سوکت کوینکس (پایدار برای سرورهای ابری)
WS_URL = "wss://socket.coinex.com/"

# لیستی از ارزهای مهم برای شکار (بعدا میتونی زیادش کنی)
TARGET_COINS = [
    "BTCUSDT", "ETHUSDT", "DOGEUSDT", "PEPEUSDT", "SHIBUSDT", 
    "SOLUSDT", "XRPUSDT", "ADAUSDT", "BNBUSDT", "TRXUSDT",
    "MATICUSDT", "LTCUSDT", "DOTUSDT", "AVAXUSDT", "LINKUSDT",
    "FTMUSDT", "ATOMUSDT", "NEARUSDT", "UNIUSDT", "FILUSDT"
]

# حساسیت پامپ (درصد)
# اگر قیمت بیشتر از 0.5 درصد تغییر کرد خبر بده
PUMP_THRESHOLD = 0.5 

# --- بخش 1: سرور بیدار باش (Web Server) ---
app = Flask('')

@app.route('/')
def home():
    return "✅ Crypto Hunter Bot is RUNNING! 24/7"

def run_http():
    # پورت 8000 استاندارد Koyeb است
    app.run(host='0.0.0.0', port=8000)

def keep_alive():
    t = Thread(target=run_http)
    t.start()

# --- بخش 2: منطق اصلی ربات ---
bot = telegram.Bot(token=TOKEN)
chat_id = None # آیدی ادمین که خودکار پیدا میشه
market_memory = {}

# تابع پیدا کردن ادمین (تو)
async def find_admin():
    global chat_id
    print("⏳ Waiting for Admin to start the bot...")
    while chat_id is None:
        try:
            updates = await bot.get_updates()
            if updates:
                # آخرین نفری که پیام داده رو به عنوان صاحب ربات میشناسه
                chat_id = updates[-1].message.chat_id
                print(f"✅ Admin Found: {chat_id}")
                try:
                    await bot.send_message(chat_id=chat_id, text="🦅 ربات شکارچی روی سرور ابری فعال شد! \n در حال رصد بازار...")
                except:
                    pass
                return
        except Exception as e:
            # اگر خطایی بود (مثلا نت قطع بود) 5 ثانیه صبر کن
            pass
        await asyncio.sleep(5)

# تابع شکارچی بازار
async def crypto_hunter():
    print("--- Connecting to Market ---")
    async with websockets.connect(WS_URL) as websocket:
        # درخواست اشتراک قیمت‌ها
        subscribe_msg = {
            "method": "state.subscribe",
            "params": TARGET_COINS,
            "id": 1
        }
        await websocket.send(json.dumps(subscribe_msg))
        
        while True:
            try:
                msg = await websocket.recv()
                data = json.loads(msg)
                
                if "params" in data:
                    deal_data = data["params"][0]
                    for coin, info in deal_data.items():
                        current_price = float(info['last'])
                        
                        # اگر بار اوله میبینیم، فقط یادداشت کن
                        if coin not in market_memory:
                            market_memory[coin] = current_price
                            continue
                        
                        old_price = market_memory[coin]
                        
                        # جلوگیری از تقسیم بر صفر (خیلی نادره ولی امنه)
                        if old_price == 0:
                            market_memory[coin] = current_price
                            continue

                        change_percent = ((current_price - old_price) / old_price) * 100
                        
                        # فیلتر پامپ یا دامپ
                        if abs(change_percent) >= PUMP_THRESHOLD:
                            emoji = "🚀" if change_percent > 0 else "🩸"
                            direction = "PUMP" if change_percent > 0 else "DUMP"
                            
                            txt = (
                                f"{emoji} <b>{direction} ALERT!</b>\n"
                                f"💎 <b>#{coin.replace('USDT','')}</b>\n"
                                f"💰 Price: {current_price}\n"
                                f"📊 Change: {change_percent:.3f}%"
                            )
                            
                            # ارسال به تلگرام
                            if chat_id:
                                try:
                                    await bot.send_message(chat_id=chat_id, text=txt, parse_mode='HTML')
                                except Exception as e:
                                    print(f"Telegram Error: {e}")
                            
                            # آپدیت قیمت حافظه (مهم)
                            market_memory[coin] = current_price
                            
            except Exception as e:
                print(f"Socket Error: {e}")
                await asyncio.sleep(5) 
                break # بریک میکنیم که لوپ اصلی دوباره وصل بشه

async def main():
    # 1. روشن کردن سرور وب (برای Koyeb)
    keep_alive()
    
    # 2. پیدا کردن ادمین
    await find_admin()
    
    # 3. شروع شکار (در حلقه بی‌نهایت)
    while True:
        try:
            await crypto_hunter()
        except:
            await asyncio.sleep(5)

if __name__ == "__main__":
    asyncio.run(main())
