import csv, io, logging, requests, config
from typing import List

logger = logging.getLogger(__name__)
FALLBACK = ["AAPL", "TSLA", "NVDA", "META", "AMZN", "MSFT", "GOOGL", "AMD", "SPY", "QQQ"]

def load_tickers() -> List[str]:
    url = config.BASKET_SHEET_URL
    if not url:
        return FALLBACK
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        tickers = []
        for row in csv.reader(io.StringIO(resp.text)):
            if not row: continue
            raw = row[0].strip().upper()
            if raw in ("TICKER", "SYMBOL", "STOCK", "NAME", ""): continue
            clean = raw.replace("/", ".").replace(" ", "")
            if 1 <= len(clean) <= 6 and all(c.isalpha() or c == "." for c in clean):
                tickers.append(clean)
        logger.info(f"Loaded {len(tickers)} tickers from sheet")
        return tickers if tickers else FALLBACK
    except Exception as e:
        logger.error(f"Sheet load failed: {e}")
        return FALLBACK
