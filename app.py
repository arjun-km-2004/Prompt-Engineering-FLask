"""Flask REST API for stock market data retrieval and analysis using yfinance."""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Tuple

from flask import Flask, jsonify, render_template_string, request
import yfinance as yf

app = Flask(__name__)


DASHBOARD_TEMPLATE = """
<!DOCTYPE html>
<html lang=\"en\">
<head>
    <meta charset=\"utf-8\" />
    <title>Flask Stock Market Insights API</title>
    <style>
        :root {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            color: #101828;
            background: #f5f7fb;
        }
        body { margin: 0; padding: 2rem; background: linear-gradient(135deg, #f5f7fb, #eef2ff); }
        main { max-width: 960px; margin: 0 auto; background: #fff; border-radius: 18px; padding: 2.5rem; box-shadow: 0 25px 55px rgba(15, 23, 42, 0.08); }
        h1 { margin-top: 0; font-size: 2.2rem; }
        p.lead { color: #475467; font-size: 1.05rem; }
        .cards { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 1.25rem; margin-top: 1.5rem; }
        .card { border: 1px solid #e4e7ec; border-radius: 16px; padding: 1.25rem; background: linear-gradient(160deg, #ffffff, #f8fafc); }
        .method { font-size: 0.85rem; text-transform: uppercase; color: #1d4ed8; letter-spacing: 0.08em; }
        pre { background: #0f172a; color: #e2e8f0; padding: 0.75rem; border-radius: 10px; font-size: 0.9rem; overflow-x: auto; }
        code { background: #eef2ff; padding: 0.15rem 0.35rem; border-radius: 6px; font-size: 0.95rem; }
        a.button { display: inline-block; margin-top: 0.75rem; padding: 0.5rem 0.9rem; border-radius: 10px; background: #1d4ed8; color: #fff; text-decoration: none; font-size: 0.9rem; }
        .section { margin-top: 2.5rem; }
    </style>
</head>
<body>
    <main>
        <h1>Flask Stock Market Insights API</h1>
        <p class=\"lead\">Use the quick links below to explore each endpoint or run the bundled PowerShell helper to spin everything up locally.</p>

        <section class=\"section\">
            <h2>API Endpoints</h2>
            <div class=\"cards\">
                {% for endpoint in endpoints %}
                <article class=\"card\">
                    <div class=\"method\">{{ endpoint.method }}</div>
                    <h3>{{ endpoint.name }}</h3>
                    <p>{{ endpoint.description }}</p>
                    <p><strong>Path:</strong> {{ endpoint.path }}</p>
                    {% if endpoint.method == 'GET' %}
                        <a class=\"button\" href=\"{{ endpoint.example }}\">Open Example</a>
                    {% else %}
                        <p><strong>Sample Payload:</strong></p>
                        <pre>{{ endpoint.payload_schema | tojson(indent=2) }}</pre>
                    {% endif %}
                </article>
                {% endfor %}
            </div>
        </section>

        <section class=\"section\">
            <h2>PowerShell Quick Start</h2>
            <p>Run <code>.\\run_app.ps1</code> to install dependencies and launch the dev server. The script now stops any running Flask dev server on port 5000 before starting a fresh one.</p>
            <p><strong>Manual commands:</strong> <code>pip install -r requirements.txt</code> then <code>python app.py</code>.</p>
        </section>
    </main>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------

def _normalize_symbol(symbol: str | None) -> str | None:
    """Normalize user supplied symbol to uppercase ticker format."""
    if not symbol:
        return None
    return symbol.strip().upper()


def _parse_date(date_str: str, label: str) -> datetime:
    """Parse YYYY-MM-DD date strings into datetime objects with validation."""
    try:
        return datetime.strptime(date_str, "%Y-%m-%d")
    except (TypeError, ValueError) as exc:  # pragma: no cover - defensive branch
        raise ValueError(f"Invalid {label}. Use YYYY-MM-DD format.") from exc


def _build_ticker(symbol: str) -> yf.Ticker:
    """Return a yfinance.Ticker instance for downstream helpers."""
    return yf.Ticker(symbol)


def _company_officers(info: Dict) -> List[Dict[str, str]]:
    officers = []
    for officer in info.get("companyOfficers", []) or []:
        name, title = officer.get("name"), officer.get("title")
        if name and title:
            officers.append({"name": name, "title": title})
    return officers


def _historical_data(symbol: str, start: datetime, end: datetime):
    ticker = _build_ticker(symbol)
    history = ticker.history(start=start.strftime("%Y-%m-%d"), end=end.strftime("%Y-%m-%d"))
    return history


def _format_history_rows(history) -> List[Dict[str, float]]:
    rows = []
    if history.empty:
        return rows
    history = history.reset_index()
    for _, row in history.iterrows():
        rows.append(
            {
                "date": row["Date"].strftime("%Y-%m-%d"),
                "open": round(float(row["Open"]), 2),
                "high": round(float(row["High"]), 2),
                "low": round(float(row["Low"]), 2),
                "close": round(float(row["Close"]), 2),
                "volume": int(row["Volume"]),
            }
        )
    return rows


def _analysis_metrics(history) -> Dict[str, object]:
    if history.empty:
        return {}

    closes = history["Close"]
    average_price = round(float(closes.mean()), 2)

    daily_returns = closes.pct_change().dropna()
    volatility = round(float(daily_returns.std()), 4)

    first_close, last_close = float(closes.iloc[0]), float(closes.iloc[-1])
    if last_close > first_close:
        trend = "uptrend"
    elif last_close < first_close:
        trend = "downtrend"
    else:
        trend = "sideways"

    return {
        "average_close_price": average_price,
        "volatility": volatility,
        "trend": trend,
        "insight": _trend_sentence(trend),
    }


def _trend_sentence(trend: str) -> str:
    messages = {
        "uptrend": "Price momentum is positive — consider trend-following strategies.",
        "downtrend": "Price momentum is negative — tighten risk controls.",
        "sideways": "Price is range-bound — mean reversion setups may work best.",
    }
    return messages.get(trend, "Trend unavailable.")


def _validate_history_payload(payload: Dict[str, str]) -> Tuple[str, datetime, datetime]:
    if not payload:
        raise ValueError("JSON body is required.")

    symbol = _normalize_symbol(payload.get("symbol"))
    if not symbol:
        raise ValueError("Stock symbol is required.")

    start_raw, end_raw = payload.get("start_date"), payload.get("end_date")
    start_date = _parse_date(start_raw, "start_date")
    end_date = _parse_date(end_raw, "end_date")

    if start_date >= end_date:
        raise ValueError("start_date must be earlier than end_date.")

    return symbol, start_date, end_date


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------


@app.route("/", methods=["GET"])
def index():
    base_url = request.host_url.rstrip("/")
    endpoints = [
        {
            "name": "Company Information",
            "method": "GET",
            "path": "/company-info",
            "example": f"{base_url}/company-info?symbol=AAPL",
            "description": "Company profile details such as summary, sector, and officers.",
        },
        {
            "name": "Market Data",
            "method": "GET",
            "path": "/market-data",
            "example": f"{base_url}/market-data?symbol=MSFT",
            "description": "Current price snapshot with day and 52-week metrics.",
        },
        {
            "name": "Historical Data",
            "method": "POST",
            "path": "/historical-data",
            "example": f"{base_url}/historical-data",
            "description": "Daily OHLCV for a symbol between start_date and end_date.",
            "payload_schema": {"symbol": "AAPL", "start_date": "2024-01-01", "end_date": "2024-02-01"},
        },
        {
            "name": "Analysis",
            "method": "POST",
            "path": "/analysis",
            "example": f"{base_url}/analysis",
            "description": "Actionable metrics (average close, volatility, trend).",
            "payload_schema": {"symbol": "AAPL", "start_date": "2024-01-01", "end_date": "2024-02-01"},
        },
    ]
    return render_template_string(DASHBOARD_TEMPLATE, endpoints=endpoints)


@app.route("/company-info", methods=["GET"])
def company_info():
    symbol = _normalize_symbol(request.args.get("symbol"))
    if not symbol:
        return jsonify({"success": False, "error": "Query parameter 'symbol' is required."}), 400

    ticker = _build_ticker(symbol)
    info = ticker.get_info()
    if not info:
        return jsonify({"success": False, "error": "Unable to find company information."}), 404

    response = {
        "symbol": symbol,
        "company_name": info.get("longName"),
        "business_summary": info.get("longBusinessSummary"),
        "industry": info.get("industry"),
        "sector": info.get("sector"),
        "key_officers": _company_officers(info),
    }
    return jsonify({"success": True, "data": response})


@app.route("/market-data", methods=["GET"])
def market_data():
    symbol = _normalize_symbol(request.args.get("symbol"))
    if not symbol:
        return jsonify({"success": False, "error": "Query parameter 'symbol' is required."}), 400

    ticker = _build_ticker(symbol)
    fast = ticker.fast_info
    if not fast:
        return jsonify({"success": False, "error": "Unable to fetch market data."}), 404

    previous_close = fast.get("previous_close")
    last_price = fast.get("last_price") or fast.get("last_price")

    if last_price is None or previous_close is None:
        return jsonify({"success": False, "error": "Incomplete market data returned."}), 502

    price_change = last_price - previous_close
    percent_change = (price_change / previous_close) * 100 if previous_close else 0

    response = {
        "symbol": symbol,
        "market_state": fast.get("market_state"),
        "current_price": round(float(last_price), 2),
        "price_change": round(float(price_change), 2),
        "percent_change": round(float(percent_change), 2),
        "previous_close": round(float(previous_close), 2),
        "day_high": _safe_round(fast.get("day_high")),
        "day_low": _safe_round(fast.get("day_low")),
        "open": _safe_round(fast.get("open")),
        "fifty_two_week_high": _safe_round(fast.get("year_high")),
        "fifty_two_week_low": _safe_round(fast.get("year_low")),
    }
    return jsonify({"success": True, "data": response})


@app.route("/historical-data", methods=["POST"])
def historical_data():
    try:
        symbol, start_date, end_date = _validate_history_payload(request.get_json(silent=True))
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    history = _historical_data(symbol, start_date, end_date)
    rows = _format_history_rows(history)
    if not rows:
        return jsonify({"success": False, "error": "No historical data available for the given range."}), 404

    return jsonify({"success": True, "data": {"symbol": symbol, "records": rows}})


@app.route("/analysis", methods=["POST"])
def analysis():
    try:
        symbol, start_date, end_date = _validate_history_payload(request.get_json(silent=True))
    except ValueError as exc:
        return jsonify({"success": False, "error": str(exc)}), 400

    history = _historical_data(symbol, start_date, end_date)
    metrics = _analysis_metrics(history)
    if not metrics:
        return jsonify({"success": False, "error": "Not enough data to analyze the selected range."}), 404

    metrics.update({"symbol": symbol, "start_date": start_date.strftime("%Y-%m-%d"), "end_date": end_date.strftime("%Y-%m-%d")})
    return jsonify({"success": True, "data": metrics})


def _safe_round(value):
    if value is None:
        return None
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return None


if __name__ == "__main__":
    app.run(debug=True)
