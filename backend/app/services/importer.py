import csv
import io
import re
from html.parser import HTMLParser
from typing import List, Dict

class _HTMLTableParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.in_td = False
        self.rows: List[List[str]] = []
        self.current_row: List[str] = []
        self.current_cell: List[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.current_row = []
        elif tag in ("td", "th"):
            self.in_td = True
            self.current_cell = []

    def handle_data(self, data):
        if self.in_td:
            self.current_cell.append(data.strip())

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self.in_td:
            self.in_td = False
            self.current_row.append(" ".join("".join(self.current_cell).split()))
        elif tag == "tr" and self.current_row:
            self.rows.append(self.current_row)

def _clean_float(val: str) -> float:
    cleaned = re.sub(r"[^\d.\-]", "", val.replace(" ", ""))
    return float(cleaned) if cleaned and cleaned not in ("-", ".") else 0.0

def parse_broker_report(filename: str, content_bytes: bytes) -> List[Dict]:
    text = content_bytes.decode("utf-8", errors="ignore")
    lower_name = filename.lower()
    parsed_trades: List[Dict] = []

    # 1. Parse MetaTrader 4 / MetaTrader 5 HTML Statement
    if lower_name.endswith((".html", ".htm")) or "<table" in text.lower():
        parser = _HTMLTableParser()
        parser.feed(text)
        for row in parser.rows:
            if len(row) < 10:
                continue
            row_lower = [c.lower() for c in row]
            side = None
            side_idx = -1
            for idx, cell in enumerate(row_lower):
                if cell in ("buy", "sell"):
                    side = cell.upper()
                    side_idx = idx
                    break
            # MT4/MT5 trade row layout after 'buy'/'sell': [lots, symbol, entry_price, sl, tp, close_time, exit_price, ..., profit]
            if side and side_idx >= 1 and len(row) >= side_idx + 8:
                try:
                    lot_size = _clean_float(row[side_idx + 1])
                    symbol = re.sub(r"[^A-Za-z0-9._-]", "", row[side_idx + 2]).upper()
                    entry_price = _clean_float(row[side_idx + 3])
                    exit_price = _clean_float(row[side_idx + 7])
                    profit = _clean_float(row[-1])
                    if symbol and lot_size > 0 and exit_price > 0:
                        parsed_trades.append({
                            "symbol": symbol,
                            "direction": side,
                            "lot_size": lot_size,
                            "entry_price": entry_price,
                            "exit_price": exit_price,
                            "profit": profit
                        })
                except Exception:
                    continue
        return parsed_trades

    # 2. Parse CSV Broker Export (auto-detects comma, semicolon, or tab delimiter)
    sample = text[:2048]
    delimiter = ";" if sample.count(";") > sample.count(",") else ("\t" if sample.count("\t") > sample.count(",") else ",")
    reader = csv.DictReader(io.StringIO(text), delimiter=delimiter)

    for raw_row in reader:
        row = {k.strip().lower(): (v.strip() if v else "") for k, v in raw_row.items() if k}
        direction = (row.get("type") or row.get("direction") or row.get("side") or "").upper()
        if direction not in ("BUY", "SELL"):
            continue
        symbol = (row.get("symbol") or row.get("item") or row.get("pair") or "").upper()
        if not symbol:
            continue
        try:
            lot_size = _clean_float(row.get("volume") or row.get("lots") or row.get("lot_size") or row.get("size") or "0.01")
            entry_price = _clean_float(row.get("open price") or row.get("entry_price") or row.get("price") or "0")
            exit_price = _clean_float(row.get("close price") or row.get("exit_price") or "0")
            profit = _clean_float(row.get("profit") or row.get("net profit") or row.get("pnl") or "0")
            parsed_trades.append({
                "symbol": symbol,
                "direction": direction,
                "lot_size": lot_size if lot_size > 0 else 0.01,
                "entry_price": entry_price,
                "exit_price": exit_price,
                "profit": profit
            })
        except Exception:
            continue

    return parsed_trades