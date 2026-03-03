import os, sys, csv, io
from datetime import datetime, timedelta
from dotenv import load_dotenv
import requests
load_dotenv()

print("=" * 55)
print("  🚀 SIGNAL ENGINE — CONNECTION TEST")
print("=" * 55)

all_ok = True
tickers = []

print("\n📋 TEST 1: Google Sheet")
sheet_url = os.getenv("BASKET_SHEET_URL")
if not sheet_url:
    print("   ❌ BASKET_SHEET_URL not set!"); all_ok = False
else:
    try:
        resp = requests.get(sheet_url, timeout=15); resp.raise_for_status()
        for row in csv.reader(io.StringIO(resp.text)):
            if not row: continue
            raw = row[0].strip().upper()
            if raw in ("TICKER", "SYMBOL", "STOCK", "NAME", ""): continue
            clean = raw.replace("/", ".").replace(" ", "")
            if 1 <= len(clean) <= 6 and all(c.isalpha() or c == "." for c in clean):
                tickers.append(clean)
        if tickers: print(f"   ✅ Loaded {len(tickers)} tickers: {', '.join(tickers)}")
        else: print("   ⚠️  No valid tickers found!")
    except Exception as e:
        print(f"   ❌ Failed: {e}"); all_ok = False

print("\n📱 TEST 2: Telegram Bot")
token = os.getenv("TELEGRAM_BOT_TOKEN")
chat_id = os.getenv("TELEGRAM_CHAT_ID")
if not token or not chat_id:
    print("   ❌ Token or Chat ID missing!"); all_ok = False
else:
    try:
        msg = (f"🧪 <b>Signal Engine Test</b>\n━━━━━━━━━━━━━━━━━━\n"
               f"✅ Telegram working!\n📋 Watching: <code>{', '.join(tickers[:10])}</code>\n"
               f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        resp = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": chat_id, "text": msg, "parse_mode": "HTML"}, timeout=10)
        if resp.status_code == 200: print("   ✅ Message sent! Check your Telegram 📱")
        else: print(f"   ❌ Error: {resp.json().get('description', '')}"); all_ok = False
    except Exception as e:
        print(f"   ❌ Failed: {e}"); all_ok = False

print("\n📊 TEST 3: Alpaca API")
api_key = os.getenv("ALPACA_API_KEY")
secret_key = os.getenv("ALPACA_SECRET_KEY")
if not api_key or not secret_key:
    print("   ❌ API keys missing!"); all_ok = False
else:
    try:
        from alpaca.data.historical import StockHistoricalDataClient
        from alpaca.data.requests import StockBarsRequest
        from alpaca.data.timeframe import TimeFrame
        client = StockHistoricalDataClient(api_key=api_key, secret_key=secret_key)
        test_ticker = tickers[0] if tickers else "AAPL"
        request = StockBarsRequest(symbol_or_symbols=[test_ticker], timeframe=TimeFrame.Day,
            start=datetime.now() - timedelta(days=7), limit=3)
        bars = client.get_stock_bars(request)
        ticker_bars = bars.data.get(test_ticker, [])
        if ticker_bars:
            print(f"   ✅ API working! Recent {test_ticker} data:")
            for bar in ticker_bars:
                print(f"      {bar.timestamp.date()}  ${bar.close:.2f}")
        else: print(f"   ⚠️  Connected but no bars for {test_ticker}")
    except Exception as e:
        print(f"   ❌ Failed: {e}"); all_ok = False

print("\n" + "=" * 55)
if all_ok:
    print("  🎉 ALL TESTS PASSED!")
    print("=" * 55)
    print(f"\n  Run the engine:  python engine.py\n")
else:
    print("  ⚠️  FIX ISSUES ABOVE")
    print("=" * 55)
