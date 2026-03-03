import asyncio, logging, signal, sys
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Dict, List
import pandas as pd
import pytz

import config
from base_strategy import BaseStrategy, Signal
from strategy_loader import discover_strategies
from basket_loader import load_tickers
from notifier import send_signal, send_startup, send_summary

logger = logging.getLogger(__name__)
ET = pytz.timezone("US/Eastern")

class SignalEngine:
    def __init__(self):
        self.strategies: List[BaseStrategy] = []
        self.tickers: List[str] = []
        self.signals_today: List[Signal] = []
        self.bars: Dict[str, List[dict]] = defaultdict(list)
        self._fired_today: set = set()
        self._current_date = None

    def setup(self):
        self.strategies = discover_strategies()
        if not self.strategies:
            logger.error("No strategies found!"); sys.exit(1)
        self.tickers = load_tickers()
        if not self.tickers:
            logger.error("No tickers!"); sys.exit(1)
        logger.info(f"Engine ready: {len(self.strategies)} strategies × {len(self.tickers)} tickers")

    def fetch_warmup_bars(self):
        from alpaca.data.historical import StockHistoricalDataClient
        from alpaca.data.requests import StockBarsRequest
        from alpaca.data.timeframe import TimeFrame
        max_warmup = max(s.warmup_days for s in self.strategies)
        logger.info(f"Fetching {max_warmup} days of warmup bars...")
        client = StockHistoricalDataClient(api_key=config.ALPACA_API_KEY, secret_key=config.ALPACA_SECRET_KEY)
        now = datetime.now(ET)
        try:
            request = StockBarsRequest(symbol_or_symbols=self.tickers, timeframe=TimeFrame.Minute,
                start=now - timedelta(days=max_warmup + 3), end=now, limit=5000)
            all_bars = client.get_stock_bars(request)
            for ticker in self.tickers:
                for b in all_bars.data.get(ticker, []):
                    self.bars[ticker].append({"open": float(b.open), "high": float(b.high),
                        "low": float(b.low), "close": float(b.close), "volume": float(b.volume),
                        "timestamp": b.timestamp.astimezone(ET)})
                logger.info(f"[{ticker}] Loaded {len(self.bars[ticker])} warmup bars")
        except Exception as e:
            logger.error(f"Warmup fetch failed: {e}")

    def _check_new_day(self, bar_dt):
        today = bar_dt.date()
        if self._current_date and today != self._current_date:
            if self.signals_today: send_summary(self.signals_today)
            self.signals_today, self._fired_today = [], set()
            for s in self.strategies:
                for t in self.tickers: s.on_new_day(t)
        self._current_date = today

    def process_bar(self, ticker, bar):
        self._check_new_day(bar["timestamp"])
        self.bars[ticker].append(bar)
        max_bars = 390 * 5
        if len(self.bars[ticker]) > max_bars:
            self.bars[ticker] = self.bars[ticker][-max_bars:]
        df = pd.DataFrame(self.bars[ticker])
        if "timestamp" not in df.columns: return
        for strategy in self.strategies:
            key = (strategy.name, ticker)
            if not strategy.allow_multiple_signals and key in self._fired_today: continue
            try:
                sig = strategy.check_signal(ticker, df)
            except Exception as e:
                logger.error(f"Strategy {strategy.name} crashed on {ticker}: {e}"); continue
            if sig:
                sig.strategy_name = strategy.name
                sig.timestamp = sig.timestamp or bar["timestamp"]
                self.signals_today.append(sig)
                self._fired_today.add(key)
                logger.info(f"🚨 [{strategy.name}] {sig.direction} {sig.ticker} @ {sig.entry_price:.2f}")
                send_signal(sig)

    async def run(self):
        from alpaca.data.live import StockDataStream
        self.setup()
        self.fetch_warmup_bars()
        send_startup(self.strategies, self.tickers)
        stream = StockDataStream(api_key=config.ALPACA_API_KEY, secret_key=config.ALPACA_SECRET_KEY)
        async def on_bar(bar):
            if bar.symbol not in self.tickers: return
            self.process_bar(bar.symbol, {"open": float(bar.open), "high": float(bar.high),
                "low": float(bar.low), "close": float(bar.close), "volume": float(bar.volume),
                "timestamp": bar.timestamp.astimezone(ET)})
        stream.subscribe_bars(on_bar, *self.tickers)
        logger.info(f"Connected! Listening for bars on {len(self.tickers)} tickers...")
        try:
            await stream._run_forever()
        except KeyboardInterrupt:
            send_summary(self.signals_today)

def main():
    logging.basicConfig(level=getattr(logging, config.LOG_LEVEL),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%H:%M:%S")
    engine = SignalEngine()
    def handle_sigint(sig, frame):
        send_summary(engine.signals_today); sys.exit(0)
    signal.signal(signal.SIGINT, handle_sigint)
    asyncio.run(engine.run())

if __name__ == "__main__":
    main()
