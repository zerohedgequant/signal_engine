from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, List
import pandas as pd

@dataclass
class Signal:
    ticker: str
    direction: str
    entry_price: float
    stop_loss: Optional[float] = None
    take_profit_1: Optional[float] = None
    take_profit_2: Optional[float] = None
    take_profit_3: Optional[float] = None
    strategy_name: str = ""
    reason: str = ""
    metadata: Optional[dict] = None
    timestamp: Optional[datetime] = None

class BaseStrategy(ABC):
    name: str = "Unnamed Strategy"
    description: str = ""
    version: str = "1.0"
    warmup_days: int = 2
    allow_multiple_signals: bool = False

    @abstractmethod
    def check_signal(self, ticker: str, bars: pd.DataFrame) -> Optional[Signal]:
        pass

    def on_new_day(self, ticker: str) -> None:
        pass

    def on_market_close(self) -> None:
        pass

    def __repr__(self):
        return f"<Strategy: {self.name} v{self.version}>"

def ema(series: pd.Series, length: int) -> pd.Series:
    return series.ewm(span=length, adjust=False).mean()

def sma(series: pd.Series, length: int) -> pd.Series:
    return series.rolling(window=length).mean()

def rsi(series: pd.Series, length: int = 14) -> pd.Series:
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1/length, min_periods=length).mean()
    avg_loss = loss.ewm(alpha=1/length, min_periods=length).mean()
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))

def vwap(bars: pd.DataFrame) -> pd.Series:
    typical = (bars["high"] + bars["low"] + bars["close"]) / 3
    cum_tp_vol = (typical * bars["volume"]).cumsum()
    cum_vol = bars["volume"].cumsum()
    return cum_tp_vol / cum_vol

def crossover(series_a: pd.Series, series_b: pd.Series) -> pd.Series:
    return (series_a > series_b) & (series_a.shift(1) <= series_b.shift(1))

def crossunder(series_a: pd.Series, series_b: pd.Series) -> pd.Series:
    return (series_a < series_b) & (series_a.shift(1) >= series_b.shift(1))

def atr(bars: pd.DataFrame, length: int = 14) -> pd.Series:
    high, low, close = bars["high"], bars["low"], bars["close"]
    tr = pd.concat([high - low, abs(high - close.shift(1)), abs(low - close.shift(1))], axis=1).max(axis=1)
    return tr.ewm(span=length, adjust=False).mean()

def today_bars(bars: pd.DataFrame) -> pd.DataFrame:
    if bars.empty:
        return bars
    last_date = bars["timestamp"].iloc[-1].date()
    return bars[bars["timestamp"].dt.date == last_date].copy()
