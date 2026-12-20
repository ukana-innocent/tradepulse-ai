import os, json, re
from typing import List, Dict
from app.models.trade import Trade

def _compute_group_stats(rows: List[Dict]) -> Dict:
    total = len(rows)
    if total == 0:
        return {"trades": 0, "win_rate": 0.0, "profit_factor": 0.0, "net_profit": 0.0}
    wins = [r for r in rows if r["profit"] > 0]
    losses = [r for r in rows if r["profit"] < 0]
    gp = sum(r["profit"] for r in wins)
    gl = abs(sum(r["profit"] for r in losses))
    return {
        "trades": total,
        "win_rate": round(len(wins) / total * 100, 1),
        "profit_factor": round(gp / gl, 2) if gl > 0 else round(gp, 2),
        "net_profit": round(sum(r["profit"] for r in rows), 2)
    }

def _parse_intent_fallback(question: str) -> Dict:
    q = question.lower().strip()
    q_compact = re.sub(r"\s+", "", q)
    filters = {}

    if "overlap" in q_compact:
        filters["session"] = "NY Overlap"
    elif "london" in q_compact:
        filters["session"] = "London"
    elif "newyork" in q_compact or re.search(r"\bny\b", q):
        filters["session"] = "New York"
    elif "asian" in q_compact or "asia" in q_compact or "tokyo" in q_compact:
        filters["session"] = "Asian"

    for day in ["monday", "tuesday", "wednesday", "thursday", "friday"]:
        if day in q_compact:
            filters["day_of_week"] = day.capitalize()

    if "buy" in q and "sell" not in q:
        filters["direction"] = "BUY"
    elif "sell" in q and "buy" not in q:
        filters["direction"] = "SELL"

    # Match any symbol mentioned explicitly (e.g. EURUSD, US500, GBPJPY)
    sym_match = re.search(r"\b([A-Za-z]{3,6}\d{0,3})\b", question)
    stop_words = {"top", "worst", "best", "show", "during", "session", "trades", "trading", "profit", "factor", "win", "rate", "compare", "buy", "sell", "which", "day", "week", "most", "profitable", "instruments", "pairs", "symbols", "london", "newyork", "new", "york", "asian", "overlap", "performance", "breakdown", "what", "are", "the", "my", "for", "and", "with"}
    if sym_match and sym_match.group(1).lower() not in stop_words:
        filters["symbol"] = sym_match.group(1).upper()

    group_by = "symbol"
    if any(w in q for w in ("instrument", "pair", "symbol", "asset", "currency")):
        group_by = "symbol"
    elif "session" in q and "session" not in filters:
        group_by = "session"
    elif "day" in q or "week" in q:
        group_by = "day_of_week"
    elif ("buy" in q and "sell" in q) or "direction" in q or "side" in q or "long" in q:
        group_by = "direction"

    ascending = any(w in q for w in ["worst", "lose", "losing", "bottom", "lowest"])
    limit_match = re.search(r"(?:top|worst|bottom|best)\s+(\d+)", q)
    limit = int(limit_match.group(1)) if limit_match else 10
    sort_by = "win_rate" if "win rate" in q else ("profit_factor" if "profit factor" in q else "net_profit")

    return {"filters": filters, "group_by": group_by, "sort_by": sort_by, "ascending": ascending, "limit": limit}

def answer_custom_analytics_query(question: str, trades: List[Trade]) -> Dict:
    records = [
        {
            "symbol": (t.symbol or "").upper(),
            "direction": (t.direction or "").upper(),
            "lot_size": float(t.lot_size or 0),
            "profit": float(t.profit or 0),
            "closed_at": t.closed_at or "",
            "session": getattr(t, "session", None) or "London",
            "day_of_week": getattr(t, "day_of_week", None) or "Wednesday",
        }
        for t in trades
    ]

    spec = None
    mode = "Deterministic NLP Query Engine"
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if api_key and api_key.startswith("sk-"):
        try:
            import urllib.request
            prompt = (
                "Convert the trading analytics question into strict JSON with keys: "
                "filters (dict with optional keys: session in [Asian,London,NY Overlap,New York], "
                "day_of_week in [Monday..Friday], direction in [BUY,SELL], symbol), "
                "group_by (one of: symbol, session, day_of_week, direction), "
                "sort_by (one of: net_profit, win_rate, profit_factor, trades), "
                "ascending (bool), limit (int 1-20). Question: " + question
            )
            req = urllib.request.Request(
                "https://openai.com",
                data=json.dumps({
                    "model": "gpt-4o-mini",
                    "response_format": {"type": "json_object"},
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0
                }).encode("utf-8"),
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=8) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                spec = json.loads(body["choices"][0]["message"]["content"])
                mode = "OpenAI GPT-4o-mini Dynamic Analyst"
        except Exception:
            spec = None

    if not spec:
        spec = _parse_intent_fallback(question)

    filters = spec.get("filters") or {}
    filtered = records
    for k, v in filters.items():
        if v and k in ("session", "day_of_week", "direction", "symbol"):
            filtered = [r for r in filtered if str(r.get(k, "")).lower() == str(v).lower()]

    group_by = spec.get("group_by") if spec.get("group_by") in ("symbol", "session", "day_of_week", "direction") else "symbol"
    groups: Dict[str, List[Dict]] = {}
    for r in filtered:
        key = str(r.get(group_by, "Unknown"))
        groups.setdefault(key, []).append(r)

    breakdown = []
    for key, rows in groups.items():
        stats = _compute_group_stats(rows)
        breakdown.append({"label": key, **stats})

    sort_by = spec.get("sort_by") if spec.get("sort_by") in ("net_profit", "win_rate", "profit_factor", "trades") else "net_profit"
    ascending = bool(spec.get("ascending", False))
    limit = max(1, min(int(spec.get("limit", 10)), 25))
    breakdown.sort(key=lambda x: x[sort_by], reverse=not ascending)
    breakdown = breakdown[:limit]

    overall = _compute_group_stats(filtered)
    filter_desc = ", ".join(f"{k}={v}" for k, v in filters.items() if v) or "All Trades"

    if not breakdown:
        answer = f"No trades matched your filter ({filter_desc}). Try uploading more history or broadening your question."
    else:
        lead = breakdown[0]
        answer = (
            f"Filtered by {filter_desc} ({overall['trades']} trades, Net PnL: ${overall['net_profit']:+.2f}, "
            f"Win Rate: {overall['win_rate']}%). Grouped by {group_by.replace('_', ' ')}, "
            f"#1 is {lead['label']} with ${lead['net_profit']:+.2f} net PnL ({lead['win_rate']}% WR, {lead['profit_factor']} PF)."
        )

    return {
        "question": question,
        "mode": mode,
        "filter_applied": filter_desc,
        "grouped_by": group_by,
        "summary_metrics": overall,
        "answer": answer,
        "results": breakdown
    }
