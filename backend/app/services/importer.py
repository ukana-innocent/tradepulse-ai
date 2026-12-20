import csv, io, re
from html.parser import HTMLParser
from datetime import datetime, timezone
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

def _extract_meta(val: str):
    m = re.search(r"(\d{4})[.\-/](\d{2})[.\-/](\d{2})(?:\s+(\d{2}):(\d{2}))?", val or "")
    if not m:
        now = datetime.now(timezone.utc)
        return now.strftime("%Y-%m-%d"), "London", now.strftime("%A")
    y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
    hr = int(m.group(4)) if m.group(4) else 10
    dt = datetime(y, mo, d)
    day_name = dt.strftime("%A")
    if 0 <= hr < 8:
        sess = "Asian"
    elif 8 <= hr < 13:
        sess = "London"
    elif 13 <= hr < 17:
        sess = "NY Overlap"
    else:
        sess = "New York"
    return f"{y:04d}-{mo:02d}-{d:02d}", sess, day_name

def _clean_date(val: str) -> str:
    m = re.search(r"(\d{4})[.\-/](\d{2})[.\-/](\d{2})", val or "")
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}" if m else datetime.now(timezone.utc).strftime("%Y-%m-%d")

def _decode_bytes(raw: bytes) -> str:
    if raw.startswith((b"\xff\xfe", b"\xfe\xff")) or b"\x00" in raw[:100]:
        return raw.decode("utf-16", errors="ignore")
    return raw.decode("utf-8-sig", errors="ignore")

def parse_broker_report(filename: str, content_bytes: bytes) -> List[Dict]:
    text = _decode_bytes(content_bytes)
    lower_name = filename.lower()
    parsed_trades: List[Dict] = []

    if lower_name.endswith((".html", ".htm")) or "<table" in text.lower():
        parser = _HTMLTableParser()
        parser.feed(text)
        for row in parser.rows:
            if len(row) < 12:
                continue
            row_lower = [c.lower() for c in row]
            side = None
            side_idx = -1
            for idx, cell in enumerate(row_lower):
                if cell in ("buy", "sell"):
                    side = cell.upper()
                    side_idx = idx
                    break
            if not side or side_idx < 1:
                continue
            # Skip MT5 'Orders' section rows (e.g. '0.2 / 0.2' or 'filled')
            if any("/" in c or c in ("filled", "canceled", "placed") for c in row_lower):
                continue
            try:
                # MT5 Positions with hidden comment cell at side_idx+1:
                # [Time, Ticket, Symbol(side_idx-1), Type(side_idx), '', Volume(+2), Entry(+3), SL(+4), TP(+5), CloseTime(+6), Exit(+7), Comm, Swap, Profit(-1)]
                if side_idx >= 2 and row[side_idx + 1] == "" and len(row) >= side_idx + 9:
                    symbol = re.sub(r"[^A-Za-z0-9._-]", "", row[side_idx - 1]).upper()
                    lot_size = _clean_float(row[side_idx + 2])
                    entry_price = _clean_float(row[side_idx + 3])
                    closed_at, session, day_of_week = _extract_meta(row[side_idx + 6])
                    exit_price = _clean_float(row[side_idx + 7])
                    profit = _clean_float(row[-1])
                # MT5 Positions without hidden cell:
                elif side_idx >= 2 and len(row) >= side_idx + 8:
                    symbol = re.sub(r"[^A-Za-z0-9._-]", "", row[side_idx - 1]).upper()
                    lot_size = _clean_float(row[side_idx + 1])
                    entry_price = _clean_float(row[side_idx + 2])
                    closed_at, session, day_of_week = _extract_meta(row[side_idx + 5])
                    exit_price = _clean_float(row[side_idx + 6])
                    profit = _clean_float(row[-1])
                else:
                    # Classic MT4 layout
                    lot_size = _clean_float(row[side_idx + 1])
                    symbol = re.sub(r"[^A-Za-z0-9._-]", "", row[side_idx + 2]).upper()
                    entry_price = _clean_float(row[side_idx + 3])
                    closed_at, session, day_of_week = _extract_meta(row[side_idx + 6])
                    exit_price = _clean_float(row[side_idx + 7])
                    profit = _clean_float(row[-1])

                if symbol and lot_size > 0 and exit_price > 0:
                    parsed_trades.append({
                        "symbol": symbol,
                        "direction": side,
                        "lot_size": lot_size,
                        "entry_price": entry_price,
                        "exit_price": exit_price,
                        "profit": profit,
                        "closed_at": closed_at,
                        "session": session,
                        "day_of_week": day_of_week
                    })
            except Exception:
                continue
        return parsed_trades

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
            closed_at, session, day_of_week = _extract_meta(row.get("close time") or row.get("closed_at") or row.get("date") or "")
            profit = _clean_float(row.get("profit") or row.get("net profit") or row.get("pnl") or "0")
            parsed_trades.append({
                "symbol": symbol,
                "direction": direction,
                "lot_size": lot_size if lot_size > 0 else 0.01,
                "entry_price": entry_price,
                "exit_price": exit_price,
                "profit": profit,
                        "closed_at": closed_at,
                        "session": session,
                        "day_of_week": day_of_week
            })
        except Exception:
            continue
    return parsed_trades
