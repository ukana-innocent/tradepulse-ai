from typing import List, Dict
from app.models.trade import Trade

def calculate_account_metrics(trades: List[Trade], initial_balance: float) -> Dict:
    if not trades:
        return {
            "total_trades": 0,
            "win_rate": 0.0,
            "net_profit": 0.0,
            "current_balance": round(initial_balance, 2),
            "profit_factor": 0.0,
            "max_drawdown_pct": 0.0,
            "equity_curve": [{"step": 0, "label": "Start", "balance": round(initial_balance, 2), "drawdown_pct": 0.0}],
            "symbol_breakdown": []
        }

    total_trades = len(trades)
    wins = [t for t in trades if t.profit > 0]
    losses = [t for t in trades if t.profit < 0]

    gross_profit = sum(t.profit for t in wins)
    gross_loss = abs(sum(t.profit for t in losses))
    net_profit = sum(t.profit for t in trades)

    win_rate = round((len(wins) / total_trades) * 100, 2)
    profit_factor = round(gross_profit / gross_loss, 2) if gross_loss > 0 else round(gross_profit, 2)

    balance = initial_balance
    peak = initial_balance
    max_drawdown_pct = 0.0
    equity_curve = [{"step": 0, "label": "Start", "balance": round(initial_balance, 2), "drawdown_pct": 0.0}]
    symbol_map: Dict[str, Dict] = {}

    for idx, t in enumerate(trades, start=1):
        balance += t.profit
        if balance > peak:
            peak = balance
        dd = ((peak - balance) / peak * 100) if peak > 0 else 0.0
        if dd > max_drawdown_pct:
            max_drawdown_pct = dd

        equity_curve.append({
            "step": idx,
            "label": f"#{idx} {t.symbol}",
            "date": getattr(t, "closed_at", "") or "",
            "pnl": round(t.profit, 2),
            "balance": round(balance, 2),
            "drawdown_pct": round(dd, 2)
        })

        sym = t.symbol.upper()
        if sym not in symbol_map:
            symbol_map[sym] = {"symbol": sym, "trades": 0, "wins": 0, "gross_profit": 0.0, "gross_loss": 0.0, "net_profit": 0.0}
        entry = symbol_map[sym]
        entry["trades"] += 1
        entry["net_profit"] += t.profit
        if t.profit > 0:
            entry["wins"] += 1
            entry["gross_profit"] += t.profit
        elif t.profit < 0:
            entry["gross_loss"] += abs(t.profit)

    symbol_breakdown = []
    for sym, data in symbol_map.items():
        wr = round((data["wins"] / data["trades"]) * 100, 1) if data["trades"] > 0 else 0.0
        pf = round(data["gross_profit"] / data["gross_loss"], 2) if data["gross_loss"] > 0 else round(data["gross_profit"], 2)
        symbol_breakdown.append({
            "symbol": sym,
            "trades": data["trades"],
            "win_rate": wr,
            "profit_factor": pf,
            "net_profit": round(data["net_profit"], 2)
        })
    symbol_breakdown.sort(key=lambda x: x["net_profit"], reverse=True)

    return {
        "total_trades": total_trades,
        "win_rate": win_rate,
        "net_profit": round(net_profit, 2),
        "current_balance": round(balance, 2),
        "profit_factor": profit_factor,
        "max_drawdown_pct": round(max_drawdown_pct, 2),
        "equity_curve": equity_curve,
        "symbol_breakdown": symbol_breakdown
    }
