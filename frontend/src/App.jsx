import { useState, useEffect } from 'react';
import { Activity, PlusCircle, BrainCircuit, TrendingUp, ShieldAlert, Upload, Trash2 } from 'lucide-react';
import './App.css'; const API_BASE = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';
function EquityCurveChart({ curve, initialBalance }) {
  const [hoverIdx, setHoverIdx] = useState(null);
  if (!curve || curve.length < 2) return null;

  const width = 760;
  const height = 220;
  const padLeft = 68;
  const padRight = 24;
  const padY = 24;
  const balances = curve.map((d) => d.balance);
  const minVal = Math.min(...balances, initialBalance);
  const maxVal = Math.max(...balances, initialBalance);
  const span = maxVal - minVal || 1;

  const toY = (val) => height - padY - ((val - minVal) / span) * (height - padY * 2);

  const points = curve.map((d, idx) => {
    const x = padLeft + (idx / (curve.length - 1)) * (width - padLeft - padRight);
    const y = toY(d.balance);
    return { ...d, x, y };
  });

  const linePath = points.map((pt, i) => `${i === 0 ? "M" : "L"} ${pt.x.toFixed(1)} ${pt.y.toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L ${points[points.length - 1].x.toFixed(1)} ${height - padY} L ${points[0].x.toFixed(1)} ${height - padY} Z`;
  const baselineY = toY(initialBalance);
  const active = hoverIdx !== null ? points[hoverIdx] : points[points.length - 1];
  const isUp = active.balance >= initialBalance;

  const yTicks = [maxVal, (maxVal + minVal) / 2, minVal];

  if (!token) {
    return (
      <div className="app-container" style={{ maxWidth: "460px", marginTop: "4rem" }}>
        <div className="card">
          <div className="brand" style={{ justifyContent: "center", marginBottom: "1rem" }}>
            <Activity size={30} color="#3b82f6" />
            <h1>TradePulse AI</h1>
          </div>
          <p style={{ textAlign: "center", color: "#9ca3af", fontSize: "0.88rem", marginBottom: "1.25rem" }}>
            {authMode === "login" ? "Sign in to access your private trading workspace" : "Create your free algorithmic journal account"}
          </p>
          {error && <div className="error-banner">{error}</div>}
          <form onSubmit={handleAuthSubmit} style={{ display: "flex", flexDirection: "column", gap: "0.85rem" }}>
            {authMode === "register" && (
              <input placeholder="Full Name (e.g., Ukana Innocent)" value={authForm.full_name} onChange={(e) => setAuthForm({ ...authForm, full_name: e.target.value })} required />
            )}
            <input type="email" placeholder="Email Address" value={authForm.email} onChange={(e) => setAuthForm({ ...authForm, email: e.target.value })} required />
            <input type="password" placeholder="Password (min 6 characters)" value={authForm.password} onChange={(e) => setAuthForm({ ...authForm, password: e.target.value })} required />
            <button type="submit" disabled={authLoading}>
              {authLoading ? "Please wait..." : (authMode === "login" ? "Sign In" : "Create Workspace")}
            </button>
          </form>
          <div style={{ textAlign: "center", marginTop: "1rem", fontSize: "0.85rem", color: "#9ca3af" }}>
            {authMode === "login" ? (
              <span>New to TradePulse AI? <button type="button" onClick={() => { setAuthMode("register"); setError(""); }} style={{ background: "transparent", color: "#60a5fa", padding: 0, textDecoration: "underline" }}>Create an account</button></span>
            ) : (
              <span>Already have an account? <button type="button" onClick={() => { setAuthMode("login"); setError(""); }} style={{ background: "transparent", color: "#60a5fa", padding: 0, textDecoration: "underline" }}>Sign in</button></span>
            )}
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="card" style={{ marginBottom: "1.5rem" }}>
      <div className="section-title" style={{ marginBottom: "0.5rem" }}>
        <span>Interactive Equity Curve &amp; Drawdown</span>
        <span style={{ fontSize: "0.85rem", color: isUp ? "#34d399" : "#f87171", fontWeight: 600 }}>
          {active.label}: ${active.balance.toLocaleString()} (DD: {active.drawdown_pct}%)
        </span>
      </div>
      <svg viewBox={`0 0 ${width} ${height}`} style={{ width: "100%", height: "220px", overflow: "visible" }}>
        <defs>
          <linearGradient id="eqGrad" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={isUp ? "#10b981" : "#ef4444"} stopOpacity="0.32" />
            <stop offset="100%" stopColor={isUp ? "#10b981" : "#ef4444"} stopOpacity="0.0" />
          </linearGradient>
        </defs>
        {yTicks.map((val, idx) => {
          const yPos = toY(val);
          return (
            <g key={idx}>
              <line x1={padLeft} y1={yPos} x2={width - padRight} y2={yPos} stroke="#1f2937" strokeWidth="1" />
              <text x={padLeft - 8} y={yPos + 4} textAnchor="end" fill="#9ca3af" fontSize="11">
                ${val.toLocaleString(undefined, { maximumFractionDigits: 0 })}
              </text>
            </g>
          );
        })}
        <line x1={padLeft} y1={baselineY} x2={width - padRight} y2={baselineY} stroke="#4b5563" strokeDasharray="4 4" strokeWidth="1" />
        <path d={areaPath} fill="url(#eqGrad)" />
        <path d={linePath} fill="none" stroke={isUp ? "#10b981" : "#ef4444"} strokeWidth="2.5" />
        {points.map((pt, idx) => (
          <g key={idx} onMouseEnter={() => setHoverIdx(idx)} style={{ cursor: "pointer" }}>
            <circle cx={pt.x} cy={pt.y} r={hoverIdx === idx ? 5.5 : 3} fill={pt.balance >= initialBalance ? "#34d399" : "#f87171"} />
            <circle cx={pt.x} cy={pt.y} r="12" fill="transparent" />
          </g>
        ))}
      </svg>
    </div>
  );
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem("tp_token") || "");
  const [currentUser, setCurrentUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem("tp_user") || "null"); } catch { return null; }
  });
  const [authMode, setAuthMode] = useState("login");
  const [authForm, setAuthForm] = useState({ full_name: "", email: "", password: "" });
  const [authLoading, setAuthLoading] = useState(false);

  const authFetch = (url, options = {}) => {
    const headers = { ...(options.headers || {}) };
    if (token) headers["Authorization"] = `Bearer ${token}`;
    return fetch(url, { ...options, headers });
  };

  const handleLogout = () => {
    localStorage.removeItem("tp_token");
    localStorage.removeItem("tp_user");
    setToken("");
    setCurrentUser(null);
    setAccounts([]);
    setSelectedId("");
    setAnalytics(null);
    setTrades([]);
    setAudit(null);
    setCustomResult(null);
  };

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthLoading(true);
    setError("");
    try {
      const endpoint = authMode === "login" ? "/api/v1/auth/login" : "/api/v1/auth/register";
      const payload = authMode === "login"
        ? { email: authForm.email, password: authForm.password }
        : authForm;
      const res = await fetch(`${API_BASE}${endpoint}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) {
        setError(data.detail || "Authentication failed.");
      } else {
        localStorage.setItem("tp_token", data.access_token);
        localStorage.setItem("tp_user", JSON.stringify(data.user));
        setToken(data.access_token);
        setCurrentUser(data.user);
        setAuthForm({ full_name: "", email: "", password: "" });
      }
    } catch {
      setError("Cannot reach FastAPI backend at " + API_BASE);
    } finally {
      setAuthLoading(false);
    }
  };  const [accounts, setAccounts] = useState([]);
const [selectedId, setSelectedId] = useState('');
const [analytics, setAnalytics] = useState(null);
const [trades, setTrades] = useState([]);
const [audit, setAudit] = useState(null);
const [loadingAudit, setLoadingAudit] = useState(false);
  const [importing, setImporting] = useState(false);
  const [statusMsg, setStatusMsg] = useState("");
  const [dateRange, setDateRange] = useState({ start: "", end: "" });
  const [customQuestion, setCustomQuestion] = useState("");
  const [customResult, setCustomResult] = useState(null);
  const [askingAi, setAskingAi] = useState(false);
const [error, setError] = useState('');
const [accForm, setAccForm] = useState({ name: '', broker: '', initial_balance: 10000 });
const [tradeForm, setTradeForm] = useState({    symbol: 'EURUSD',    direction: 'BUY',    lot_size: 1.0,    entry_price: 1.0850,    exit_price: 1.0910,    profit: 600  });
  const fetchAccounts = async () => {    try {      if (!token) return;
      const res = await authFetch(`${API_BASE}/api/v1/accounts`);
      if (res.status === 401) { handleLogout(); return; }
  const data = await res.json();
  setAccounts(data);
  if (data.length > 0 && !selectedId) {        setSelectedId(String(data[0].id));
  }      setError('');    } catch {      setError('Cannot reach FastAPI backend at http://127.0.0.1:8000. Make sure Uvicorn is running.');    }  };
  const buildQuery = (range = dateRange) => {
    const params = new URLSearchParams();
    if (range.start) params.append("start_date", range.start);
    if (range.end) params.append("end_date", range.end);
    const q = params.toString();
    return q ? `?${q}` : "";
  };

  const applyPreset = (days) => {
    if (!days) { setDateRange({ start: "", end: "" }); return; }
    const end = new Date();
    const start = new Date();
    start.setDate(end.getDate() - days);
    setDateRange({ start: start.toISOString().slice(0, 10), end: end.toISOString().slice(0, 10) });
  };

  const fetchAccountDetails = async (id) => {    if (!id) return;    try {      const [metricsRes, tradesRes] = await Promise.all([        authFetch(`${API_BASE}/api/v1/accounts/${id}/analytics${buildQuery()}`),        authFetch(`${API_BASE}/api/v1/accounts/${id}/trades${buildQuery()}`)      ]);
  setAnalytics(await metricsRes.json());      setTrades(await tradesRes.json());      setAudit(null);    } catch {      setError('Failed to load account metrics.');    }  };  useEffect(() => {    fetchAccounts();  }, []);  useEffect(() => {    if (selectedId) fetchAccountDetails(selectedId);  }, [selectedId, dateRange]);
  const handleCreateAccount = async (e) => {    e.preventDefault();    if (!accForm.name || !accForm.broker) return;    const res = await authFetch(`${API_BASE}/api/v1/accounts`, {      method: 'POST',      headers: { 'Content-Type': 'application/json' },      body: JSON.stringify({ ...accForm, initial_balance: Number(accForm.initial_balance) })    });    if (res.ok) {      const created = await res.json();
    setAccForm({ name: '', broker: '', initial_balance: 10000 });
    
    await fetchAccounts();      setSelectedId(String(created.id));    }  };
    const handleLogTrade = async (e) => {    e.preventDefault();
    
    if (!selectedId) return;
    const res = await authFetch(`${API_BASE}/api/v1/trades`, {      method: 'POST',      headers: { 'Content-Type': 'application/json' },      body: JSON.stringify({        account_id: Number(selectedId),        symbol: tradeForm.symbol.toUpperCase(),        direction: tradeForm.direction,        lot_size: Number(tradeForm.lot_size),        entry_price: Number(tradeForm.entry_price),        exit_price: Number(tradeForm.exit_price),        profit: Number(tradeForm.profit)      })    });    if (res.ok) {      fetchAccountDetails(selectedId);    }  };
    const handleFileUpload = async (e) => {
    const file = e.target.files?.[0];
    if (!file || !selectedId) return;
    setImporting(true); setError(""); setStatusMsg("");
    try {
      const fd = new FormData(); fd.append("file", file);
      const res = await authFetch(`${API_BASE}/api/v1/accounts/${selectedId}/upload-report`, { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) setError(data.detail || "Failed to parse report.");
      else { setStatusMsg(`Imported ${data.imported_count} new trades (${data.updated_count || 0} existing updated, 0 duplicates) from ${data.filename}!`); await fetchAccountDetails(selectedId); }
    } catch { setError("Error uploading broker statement."); }
    finally { setImporting(false); e.target.value = ""; }
  };
  const handleDeleteTrade = async (id) => {
    const res = await fetch(`${API_BASE}/api/v1/trades/${id}`, { method: "DELETE" });
    if (res.ok) fetchAccountDetails(selectedId);
  };
  const handleAskCustomAi = async (e, presetQ = null) => {
    if (e) e.preventDefault();
    const q = (presetQ || customQuestion).trim();
    if (!q || !selectedId) return;
    if (presetQ) setCustomQuestion(presetQ);
    setAskingAi(true);
    try {
      const res = await authFetch(`${API_BASE}/api/v1/accounts/${selectedId}/ask-ai${buildQuery()}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: q })
      });
      setCustomResult(await res.json());
    } finally {
      setAskingAi(false);
    }
  };

  const handleRunAiAudit = async () => {    if (!selectedId) return;
      setLoadingAudit(true);    try {      const res = await authFetch(`${API_BASE}/api/v1/accounts/${selectedId}/ai-audit${buildQuery()}`, { method: 'POST' });
      setAudit(await res.json());    } finally {      setLoadingAudit(false);    }  };  return (    <div className="app-container">      <header className="header">        <div className="brand">          <Activity size={28} color="#3b82f6" />          <h1>TradePulse AI</h1>          <span className="badge">Algorithmic Risk &amp; Journal</span>        </div>        <div className="account-controls">          <select value={selectedId} onChange={(e) => setSelectedId(e.target.value)}>            <option value="">Select Trading Account...</option>            {accounts.map((acc) => (              <option key={acc.id} value={acc.id}>                {acc.name} ({acc.broker})              </option>            ))}          </select>          <button className="btn-ai" onClick={handleRunAiAudit} disabled={!selectedId || loadingAudit}>            <BrainCircuit size={16} />            {loadingAudit ? 'Auditing...' : 'Run AI Strategy Audit'}          </button>        </div>      </header>      {error && <div className="error-banner">{error}</div>}
      {statusMsg && <div className="card" style={{ borderColor: "#10b981", color: "#6ee7b7", marginBottom: "1rem", padding: "0.75rem 1rem" }}>{statusMsg}</div>}      {selectedId && (
        <section className="card" style={{ marginBottom: "1.25rem", borderColor: "#3b82f6" }}>
          <div className="section-title" style={{ marginBottom: "0.5rem" }}>
            <span style={{ display: "flex", alignItems: "center", gap: "0.5rem" }}>
              <BrainCircuit size={18} color="#60a5fa" />
              Ask TradePulse AI Custom Analytics
            </span>
            {customResult && <button type="button" onClick={() => setCustomResult(null)} style={{ background: "#1f2937", padding: "0.25rem 0.6rem", fontSize: "0.75rem" }}>Clear Result</button>}
          </div>
          <form onSubmit={handleAskCustomAi} style={{ display: "flex", gap: "0.5rem", marginBottom: "0.6rem" }}>
            <input
              placeholder="Ask anything... e.g., Top 5 performing instruments during London session"
              value={customQuestion}
              onChange={(e) => setCustomQuestion(e.target.value)}
              style={{ flex: 1 }}
            />
            <button type="submit" disabled={askingAi || !customQuestion.trim()}>{askingAi ? "Analyzing..." : "Analyze"}</button>
          </form>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
            {[
              "Top 5 performing instruments during London session",
              "Compare BUY vs SELL win rate",
              "Performance breakdown by trading session",
              "Which day of the week is most profitable?"
            ].map((sample) => (
              <button key={sample} type="button" onClick={() => handleAskCustomAi(null, sample)} style={{ background: "#0b1120", border: "1px solid #1f2937", color: "#9ca3af", padding: "0.25rem 0.6rem", fontSize: "0.75rem" }}>
                {sample}
              </button>
            ))}
          </div>

          {customResult && (
            <div style={{ marginTop: "1rem", paddingTop: "1rem", borderTop: "1px solid #1f2937" }}>
              <p style={{ color: "#e5e7eb", fontSize: "0.9rem", marginBottom: "0.9rem" }}>{customResult.answer}</p>
              <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                {customResult.results?.map((item) => {
                  const maxAbs = Math.max(...customResult.results.map((r) => Math.abs(r.net_profit)), 1);
                  const pct = Math.min(100, Math.round((Math.abs(item.net_profit) / maxAbs) * 100));
                  return (
                    <div key={item.label} style={{ background: "#0b1120", border: "1px solid #1f2937", borderRadius: "0.45rem", padding: "0.55rem 0.75rem" }}>
                      <div style={{ display: "flex", justifyContent: "space-between", fontSize: "0.85rem", marginBottom: "0.3rem" }}>
                        <strong>{item.label}</strong>
                        <span>
                          <span style={{ color: "#9ca3af", marginRight: "0.75rem" }}>{item.trades} trades | {item.win_rate}% WR | {item.profit_factor} PF</span>
                          <strong className={item.net_profit >= 0 ? "text-green" : "text-red"}>{item.net_profit >= 0 ? "+" : ""}${item.net_profit.toFixed(2)}</strong>
                        </span>
                      </div>
                      <div style={{ height: "6px", background: "#1f2937", borderRadius: "999px", overflow: "hidden" }}>
                        <div style={{ width: `${pct}%`, height: "100%", background: item.net_profit >= 0 ? "#10b981" : "#ef4444" }} />
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}
        </section>
      )}

      {selectedId && (
        <div className="card" style={{ display: "flex", flexWrap: "wrap", alignItems: "center", justifyContent: "space-between", gap: "0.75rem", marginBottom: "1.25rem", padding: "0.75rem 1rem" }}>
          <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
            <span style={{ color: "#9ca3af", fontSize: "0.85rem", fontWeight: 600 }}>Date Filter:</span>
            <button type="button" onClick={() => applyPreset(null)} style={{ background: !dateRange.start && !dateRange.end ? "#3b82f6" : "#1f2937", padding: "0.35rem 0.75rem", fontSize: "0.8rem" }}>All Time</button>
            <button type="button" onClick={() => applyPreset(7)} style={{ background: "#1f2937", padding: "0.35rem 0.75rem", fontSize: "0.8rem" }}>Last 7 Days</button>
            <button type="button" onClick={() => applyPreset(30)} style={{ background: "#1f2937", padding: "0.35rem 0.75rem", fontSize: "0.8rem" }}>Last 30 Days</button>
          </div>
          <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
            <input type="date" value={dateRange.start} onChange={(e) => setDateRange({ ...dateRange, start: e.target.value })} style={{ padding: "0.35rem 0.5rem", fontSize: "0.8rem" }} />
            <span style={{ color: "#9ca3af" }}>to</span>
            <input type="date" value={dateRange.end} onChange={(e) => setDateRange({ ...dateRange, end: e.target.value })} style={{ padding: "0.35rem 0.5rem", fontSize: "0.8rem" }} />
          </div>
        </div>
      )}

      {analytics && (        <section className="kpi-grid">          <div className="card">            <div className="kpi-label">Current Balance</div>            <div className="kpi-value">${analytics.current_balance.toLocaleString()}</div>          </div>          <div className="card">            <div className="kpi-label">Net Profit / Loss</div>            <div className={`kpi-value ${analytics.net_profit >= 0 ? 'text-green' : 'text-red'}`}>              {analytics.net_profit >= 0 ? '+' : ''}${analytics.net_profit.toLocaleString()}            </div>          </div>          <div className="card">            <div className="kpi-label">Win Rate / Profit Factor ({analytics.total_trades})</div>            <div className="kpi-value">{analytics.win_rate}% <span style={{ fontSize: "0.95rem", color: "#9ca3af" }}>({analytics.profit_factor} PF)</span></div>          </div>          <div className="card">            <div className="kpi-label">Max Drawdown</div>            <div className={`kpi-value ${analytics.max_drawdown_pct > 20 ? 'text-red' : 'text-amber'}`}>              {analytics.max_drawdown_pct}%            </div>          </div>                </section>
      )}

      {analytics && analytics.equity_curve && analytics.equity_curve.length > 1 && (
        <EquityCurveChart
          curve={analytics.equity_curve}
          initialBalance={accounts.find((a) => String(a.id) === String(selectedId))?.initial_balance || 0}
        />
      )}

            {analytics && analytics.symbol_breakdown && analytics.symbol_breakdown.length > 0 && (() => {
        const top5 = analytics.symbol_breakdown.filter((x) => x.net_profit >= 0).slice(0, 5);
        const worst5 = [...analytics.symbol_breakdown].filter((x) => x.net_profit < 0).sort((a, b) => a.net_profit - b.net_profit).slice(0, 5);
        return (
          <section style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))", gap: "1.25rem", marginBottom: "1.5rem" }}>
            <div className="card">
              <div className="section-title"><span style={{ color: "#34d399" }}>Top 5 Performers</span></div>
              {top5.length === 0 ? <p style={{ color: "#9ca3af", fontSize: "0.85rem" }}>No profitable symbols in this period.</p> : (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                  {top5.map((sym) => (
                    <div key={sym.symbol} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", background: "#0b1120", border: "1px solid #1f2937", borderRadius: "0.45rem", padding: "0.55rem 0.75rem" }}>
                      <div>
                        <strong>{sym.symbol}</strong>
                        <div style={{ fontSize: "0.75rem", color: "#9ca3af" }}>{sym.trades} trades | {sym.win_rate}% WR | {sym.profit_factor} PF</div>
                      </div>
                      <span className="text-green" style={{ fontWeight: 700 }}>+${sym.net_profit.toFixed(2)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
            <div className="card">
              <div className="section-title"><span style={{ color: "#f87171" }}>Worst 5 Performers</span></div>
              {worst5.length === 0 ? <p style={{ color: "#9ca3af", fontSize: "0.85rem" }}>No losing symbols in this period.</p> : (
                <div style={{ display: "flex", flexDirection: "column", gap: "0.5rem" }}>
                  {worst5.map((sym) => (
                    <div key={sym.symbol} style={{ display: "flex", justifyContent: "space-between", alignItems: "center", background: "#0b1120", border: "1px solid #1f2937", borderRadius: "0.45rem", padding: "0.55rem 0.75rem" }}>
                      <div>
                        <strong>{sym.symbol}</strong>
                        <div style={{ fontSize: "0.75rem", color: "#9ca3af" }}>{sym.trades} trades | {sym.win_rate}% WR | {sym.profit_factor} PF</div>
                      </div>
                      <span className="text-red" style={{ fontWeight: 700 }}>${sym.net_profit.toFixed(2)}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </section>
        );
      })()}      {audit && (        <section className="card ai-panel" style={{ marginBottom: '1.5rem' }}>          <div className="section-title">            <span style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>              <ShieldAlert size={18} color="#a78bfa" />              AI Risk &amp; Strategy Audit â€” Risk Level: <strong>{audit.risk_rating}</strong>            </span>            <span className="badge">{audit.mode}</span>          </div>          <p style={{ color: '#e5e7eb', fontSize: '0.95rem' }}>{audit.summary}</p>          <ul className="ai-list">            {audit.recommendations?.map((rec, idx) => (              <li key={idx}>{rec}</li>            ))}          </ul>        </section>      )}      <div className="main-grid">        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>          <div className="card">            <div className="section-title">              <span>1. Add Trading Account</span>              <PlusCircle size={16} color="#9ca3af" />            </div>            <form onSubmit={handleCreateAccount} className="form-grid">              <input                placeholder="Account Name (e.g., Velvet Live)"                value={accForm.name}                onChange={(e) => setAccForm({ ...accForm, name: e.target.value })}                required              />              <input                placeholder="Broker (e.g., IC Markets)"                value={accForm.broker}                onChange={(e) => setAccForm({ ...accForm, broker: e.target.value })}                required              />              <input                type="number"                placeholder="Initial Balance ($)"                value={accForm.initial_balance}                onChange={(e) => setAccForm({ ...accForm, initial_balance: e.target.value })}                className="form-full"              />              <button type="submit" className="form-full">Create Account</button>            </form>          </div>          <div className="card">            <div className="section-title">              <span>2. Log Closed Trade</span>              <TrendingUp size={16} color="#9ca3af" />            </div>            <form onSubmit={handleLogTrade} className="form-grid">              <input                placeholder="Symbol (EURUSD)"                value={tradeForm.symbol}                onChange={(e) => setTradeForm({ ...tradeForm, symbol: e.target.value })}                required              />              <select                value={tradeForm.direction}                onChange={(e) => setTradeForm({ ...tradeForm, direction: e.target.value })}              >                <option value="BUY">BUY</option>                <option value="SELL">SELL</option>              </select>              <input                type="number"                step="0.01"                placeholder="Lot Size"                value={tradeForm.lot_size}                onChange={(e) => setTradeForm({ ...tradeForm, lot_size: e.target.value })}              />              <input                type="number"                step="0.01"                placeholder="Net Profit ($)"                value={tradeForm.profit}                onChange={(e) => setTradeForm({ ...tradeForm, profit: e.target.value })}                required              />              <input                type="number"                step="0.0001"                placeholder="Entry Price"                value={tradeForm.entry_price}                onChange={(e) => setTradeForm({ ...tradeForm, entry_price: e.target.value })}              />              <input                type="number"                step="0.0001"                placeholder="Exit Price"                value={tradeForm.exit_price}                onChange={(e) => setTradeForm({ ...tradeForm, exit_price: e.target.value })}              />              <button type="submit" className="form-full" disabled={!selectedId}>                Record Trade</button>
            </form>
          </div>
          <div className="card">
            <div className="section-title"><span>3. Import MT4 / MT5 Report</span><Upload size={16} color="#9ca3af" /></div>
            <p style={{ color: "#9ca3af", fontSize: "0.82rem", marginBottom: "0.75rem" }}>Upload an MT4/MT5 HTML report or CSV file to bulk-import trades.</p>
            <input type="file" accept=".csv,.html,.htm" onChange={handleFileUpload} disabled={!selectedId || importing} style={{ width: "100%" }} />
          </div>        </div>        <div className="card">          <div className="section-title">            <span>Recent Trade Execution Ledger</span>          </div>          {trades.length === 0 ? (            <p style={{ color: '#9ca3af', fontSize: '0.9rem' }}>              Create an account on the left and log your first trade to see live analytics.            </p>          ) : (            <table>              <thead>                <tr>                  <th>Symbol</th>                  <th>Side</th>                  <th>Lots</th>                  <th>Entry &rarr; Exit</th>                  <th>Net PnL</th>                </tr>              </thead>              <tbody>                {trades.map((t) => (                  <tr key={t.id}>                    <td><strong>{t.symbol}</strong></td>                    <td>{t.direction}</td>                    <td>{t.lot_size}</td>                    <td>{t.entry_price} &rarr; {t.exit_price}</td>                    <td className={t.profit >= 0 ? 'text-green' : 'text-red'}>                      {t.profit >= 0 ? '+' : ''}${t.profit.toFixed(2)}                    </td>                  </tr>                ))}              </tbody>            </table>          )}        </div>      </div>    </div>  ); }
