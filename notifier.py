import logging, requests, config
from base_strategy import Signal

logger = logging.getLogger(__name__)
TELEGRAM_URL = f"https://api.telegram.org/bot{config.TELEGRAM_BOT_TOKEN}"

def send_telegram(message: str) -> bool:
    try:
        resp = requests.post(f"{TELEGRAM_URL}/sendMessage",
            json={"chat_id": config.TELEGRAM_CHAT_ID, "text": message, "parse_mode": "HTML"}, timeout=10)
        return resp.status_code == 200
    except Exception as e:
        logger.error(f"Telegram failed: {e}")
        return False

def format_signal(signal: Signal) -> str:
    emoji = "🟢" if signal.direction == "LONG" else "🔴"
    risk = abs(signal.entry_price - signal.stop_loss) if signal.stop_loss else 0
    time_str = signal.timestamp.strftime("%H:%M ET") if signal.timestamp else ""
    lines = [f"{emoji} <b>{signal.direction}: {signal.ticker}</b>",
             f"📋 Strategy: <i>{signal.strategy_name}</i>", "━━━━━━━━━━━━━━━━━━"]
    if time_str: lines.append(f"⏰ {time_str}")
    lines.append(f"\n▶ <b>Entry:</b> {signal.entry_price:.2f}")
    if signal.stop_loss: lines.append(f"🛑 <b>SL:</b> {signal.stop_loss:.2f}")
    if signal.take_profit_1: lines.append(f"🎯 <b>TP1:</b> {signal.take_profit_1:.2f}")
    if signal.take_profit_2: lines.append(f"🎯 <b>TP2:</b> {signal.take_profit_2:.2f}")
    if risk > 0: lines.append(f"\n💰 Risk: ${risk:.2f}")
    if signal.reason: lines.append(f"\n💡 {signal.reason}")
    return "\n".join(lines)

def send_signal(signal: Signal) -> bool:
    return send_telegram(format_signal(signal))

def send_startup(strategies: list, tickers: list) -> bool:
    strat_list = "\n".join(f"  • {s.name} v{s.version}" for s in strategies)
    msg = (f"🚀 <b>Signal Engine Started</b>\n━━━━━━━━━━━━━━━━━━\n"
           f"<b>Strategies ({len(strategies)}):</b>\n{strat_list}\n\n"
           f"<b>Watching ({len(tickers)}):</b>\n<code>{', '.join(tickers[:20])}</code>")
    return send_telegram(msg)

def send_summary(signals: list) -> bool:
    if not signals:
        return send_telegram("📋 <b>Daily Summary:</b> No signals today.")
    lines = [f"📋 <b>Daily Summary: {len(signals)} signals</b>\n━━━━━━━━━━━━━━━━━━"]
    for s in signals:
        emoji = "🟢" if s.direction == "LONG" else "🔴"
        lines.append(f"{emoji} {s.ticker} {s.direction} @ {s.entry_price:.2f} [{s.strategy_name}]")
    return send_telegram("\n".join(lines))
