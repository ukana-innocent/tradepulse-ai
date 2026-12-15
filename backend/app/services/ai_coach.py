import os
import json
import urllib.request
from typing import List
from app.models.trade import Trade


def generate_ai_trade_audit(account_name: str, metrics: dict, trades: List[Trade]) -> dict:
    if not trades:
        return {
            "account": account_name,
            "mode": "diagnostic",
            "risk_rating": "N/A",
            "summary": "No closed trades found yet. Log or import trades to generate an AI risk audit.",
            "recommendations": ["Ingest at least 10 closed trades for statistically meaningful analysis."]
        }

    # Analyze symbol distribution and consecutive loss streaks
    symbol_pnl = {}
    max_loss_streak = 0
    current_streak = 0

    for t in sorted(trades, key=lambda x: x.closed_at):
        symbol_pnl[t.symbol] = round(symbol_pnl.get(t.symbol, 0.0) + t.profit, 2)
        if t.profit < 0:
            current_streak += 1
            max_loss_streak = max(max_loss_streak, current_streak)
        else:
            current_streak = 0

    best_symbol = max(symbol_pnl, key=symbol_pnl.get)
    worst_symbol = min(symbol_pnl, key=symbol_pnl.get)

    api_key = os.getenv("OPENAI_API_KEY", "").strip()

    # Use live OpenAI API if configured in environment variables
    if api_key:
        prompt = (
            f"Analyze this FX trading account '{account_name}': "
            f"Total Trades={metrics['total_trades']}, Win Rate={metrics['win_rate']}%, "
            f"Net Profit={metrics['net_profit']}, Max Drawdown={metrics['max_drawdown_pct']}%, "
            f"Profit Factor={metrics['profit_factor']}, Max Loss Streak={max_loss_streak}, "
            f"Symbol PnL={symbol_pnl}. "
            "Return JSON with keys: risk_rating (Low/Moderate/High), summary (2 sentences), "
            "and recommendations (list of 3 concise actionable items)."
        )
        try:
            req = urllib.request.Request(
                "https://openai.com",
                data=json.dumps({
                    "model": "gpt-4o-mini",
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"}
                }).encode("utf-8"),
                headers={
                    "Content-Type": "application/json",
                    "Authorization": f"Bearer {api_key}"
                }
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                parsed = json.loads(data["choices"][0]["message"]["content"])
                return {
                    "account": account_name,
                    "mode": "llm-openai",
                    "max_loss_streak": max_loss_streak,
                    "symbol_breakdown": symbol_pnl,
                    **parsed
                }
        except Exception:
            pass  # Gracefully fall back to deterministic engine if API call fails

    # Deterministic quantitative fallback engine (works offline / without paid API key)
    dd = metrics["max_drawdown_pct"]
    win_rate = metrics["win_rate"]
    risk_rating = "High" if dd > 20 else ("Moderate" if dd > 10 else "Low")

    recommendations = []
    if dd > 15:
        recommendations.append(
            f"Tighten per-trade risk exposure: peak-to-trough drawdown reached {dd}%, exceeding institutional 15% guardrails."
        )
    else:
        recommendations.append(
            f"Drawdown discipline is healthy at {dd}%; maintain current position-sizing rules."
        )

    if symbol_pnl[worst_symbol] < 0:
        recommendations.append(
            f"Review entry filters on {worst_symbol} (net {symbol_pnl[worst_symbol]}), which is currently dragging overall expectancy."
        )
    else:
        recommendations.append(
            f"Capitalize on {best_symbol} (net +{symbol_pnl[best_symbol]}), your highest-performing instrument."
        )

    if max_loss_streak >= 3:
        recommendations.append(
            f"Implement a circuit-breaker rule after {max_loss_streak} consecutive losses to prevent emotional or volatility-driven overtrading."
        )
    else:
        recommendations.append(
            "Loss streaks remain well-contained; continue automated stop-loss enforcement across all sessions."
        )

    summary = (
        f"{account_name} shows a {win_rate}% win rate across {metrics['total_trades']} trades with "
        f"{risk_rating.lower()} drawdown risk ({dd}%). Best performance came from {best_symbol}, "
        f"while max consecutive losses peaked at {max_loss_streak}."
    )

    return {
        "account": account_name,
        "mode": "quantitative-engine",
        "risk_rating": risk_rating,
        "max_loss_streak": max_loss_streak,
        "symbol_breakdown": symbol_pnl,
        "summary": summary,
        "recommendations": recommendations
    }