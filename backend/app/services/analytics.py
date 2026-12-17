from typing import List
from app.models.trade import Trade

def calculate_account_metrics(trades: List[Trade], initial_balance: float) -> dict:
    if not trades:
        return {
            "total_trades": 0,
            "win_rate": 0.0,
            "net_profit": 0.0,
            "current_balance": initial_balance,
            "max_drawdown_pct": 0.0,
            "profit_factor": 0.0,
        }

    ordered_trades = sorted(trades, key=lambda t: t.closed_at)
    total_trades = len(ordered_trades)
    wins = [t.profit for t in ordered_trades if t.profit > 0]
    losses = [abs(t.profit) for t in ordered_trades if t.profit < 0]

    net_profit = sum(t.profit for t in ordered_trades)
    win_rate = round((len(wins) / total_trades) * 100, 2)
    profit_factor = round(sum(wins) / sum(losses), 2) if losses else round(sum(wins),2)

    # Calculate peak-to-trough maximum drawdown %
    balance = initial_balance
    peak = initial_balance
    max_dd_pct = 0.0

    for t in ordered_trades:
        balance += t.profit
        if balance > peak:
            peak = balance
        drawdown = ((peak - balance) / peak) * 100 if peak > 0 else 0.0
        if drawdown > max_dd_pct:
            max_dd_pct = drawdown

    return {
        "total_trades": total_trades,
        "win_rate": win_rate,
        "net_profit": round(net_profit, 2),
        "current_balance": round(balance, 2),
        "max_drawdown_pct": round(max_dd_pct, 2),
        "profit_factor": profit_factor,
    }