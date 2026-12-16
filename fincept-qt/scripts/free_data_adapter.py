#!/usr/bin/env python3
"""Local free/key-free data adapter for FinceptTerminal.

Replaces credit-metered Fincept Data API & Macro endpoints with direct
public/local sources (US Treasury, ECB, CoinGecko, Forex Factory, Cboe, yfinance).
"""

from __future__ import annotations

import csv
import datetime as dt
import io
import json
import sys
import urllib.parse
import urllib.request
from typing import Any

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) FinceptTerminal/1.0"
TIMEOUT_SEC = 15


def _http_get(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "*/*"})
    with urllib.request.urlopen(req, timeout=TIMEOUT_SEC) as resp:
        return resp.read()


def _http_get_json(url: str) -> Any:
    return json.loads(_http_get(url).decode("utf-8"))


def fetch_crypto_global() -> dict[str, Any]:
    raw = _http_get_json("https://api.coingecko.com/api/v3/global")
    d = raw.get("data", {})
    mcap = d.get("total_market_cap", {}) or {}
    vol = d.get("total_volume", {}) or {}
    pct = d.get("market_cap_percentage", {}) or {}
    return {
        "total_market_cap_usd": float(mcap.get("usd", 0.0) or 0.0),
        "market_cap_change_percentage_24h_usd": float(d.get("market_cap_change_percentage_24h_usd", 0.0) or 0.0),
        "total_volume_usd": float(vol.get("usd", 0.0) or 0.0),
        "market_cap_percentage": {
            "btc": float(pct.get("btc", 0.0) or 0.0),
            "eth": float(pct.get("eth", 0.0) or 0.0),
        },
    }


def fetch_crypto_trending() -> dict[str, Any]:
    raw = _http_get_json("https://api.coingecko.com/api/v3/search/trending")
    coins = []
    for entry in raw.get("coins", []):
        item = entry.get("item", {}) if isinstance(entry, dict) else {}
        coins.append({
            "name": item.get("name", ""),
            "symbol": item.get("symbol", ""),
            "market_cap_rank": item.get("market_cap_rank") or 0,
        })
    return {"coins": coins}


def fetch_treasury_rates(params: dict[str, str]) -> dict[str, Any]:
    year = dt.date.today().year
    start_str = params.get("start_date", "")
    url = (
        f"https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
        f"daily-treasury-rates.csv/{year}/all?type=daily_treasury_yield_curve"
        f"&field_tdr_date_value={year}&page&_format=csv"
    )
    text = _http_get(url).decode("utf-8", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    col_map = {
        "1 Mo": "month_1",
        "2 Mo": "month_2",
        "3 Mo": "month_3",
        "4 Mo": "month_4",
        "6 Mo": "month_6",
        "1 Yr": "year_1",
        "2 Yr": "year_2",
        "3 Yr": "year_3",
        "5 Yr": "year_5",
        "7 Yr": "year_7",
        "10 Yr": "year_10",
        "20 Yr": "year_20",
        "30 Yr": "year_30",
    }
    rows = []
    for r in reader:
        raw_date = (r.get("Date") or "").strip()
        if not raw_date:
            continue
        try:
            iso_date = dt.datetime.strptime(raw_date, "%m/%d/%Y").strftime("%Y-%m-%d")
        except ValueError:
            iso_date = raw_date
        if start_str and iso_date < start_str:
            continue
        out_row: dict[str, Any] = {"date": iso_date}
        for csv_col, json_col in col_map.items():
            val = (r.get(csv_col) or "").strip()
            if val:
                try:
                    out_row[json_col] = float(val)
                except ValueError:
                    pass
        rows.append(out_row)
    rows.sort(key=lambda x: x["date"])
    return {"rows": rows}


def fetch_euro_curve() -> dict[str, Any]:
    maturities = [
        ("SR_3M", 0.25),
        ("SR_6M", 0.5),
        ("SR_1Y", 1.0),
        ("SR_2Y", 2.0),
        ("SR_3Y", 3.0),
        ("SR_5Y", 5.0),
        ("SR_7Y", 7.0),
        ("SR_10Y", 10.0),
        ("SR_20Y", 20.0),
        ("SR_30Y", 30.0),
    ]
    series_keys = "+".join(k for k, _ in maturities)
    url = (
        f"https://data-api.ecb.europa.eu/service/data/YC/"
        f"B.U2.EUR.4F.G_N_A.SV_C_YM.{series_keys}?lastNObservations=1&format=jsondata"
    )
    raw = _http_get_json(url)
    datasets = raw.get("dataSets", [])
    structure = raw.get("structure", {})
    series_dims = structure.get("dimensions", {}).get("series", [])
    obs_dims = structure.get("dimensions", {}).get("observation", [])

    mat_index = next((i for i, d in enumerate(series_dims) if d.get("id") == "DATA_TYPE_FM"), -1)
    mat_values = series_dims[mat_index].get("values", []) if mat_index >= 0 else []
    time_values = obs_dims[0].get("values", []) if obs_dims else []
    date_str = time_values[-1].get("id", "") if time_values else dt.date.today().isoformat()

    years_by_code = dict(maturities)
    points = []
    if datasets:
        series_map = datasets[0].get("series", {})
        for key, sdata in series_map.items():
            parts = key.split(":")
            if mat_index < 0 or mat_index >= len(parts):
                continue
            code = mat_values[int(parts[mat_index])].get("id", "")
            years = years_by_code.get(code)
            if years is None:
                continue
            obs = sdata.get("observations", {})
            if not obs:
                continue
            last_k = sorted(obs.keys(), key=int)[-1]
            rate = float(obs[last_k][0])
            points.append({"years": years, "rate": rate})
    points.sort(key=lambda p: p["years"])
    return {"date": date_str, "points": points}


def fetch_vix_futures() -> dict[str, Any]:
    # Proxy VIX term structure from official Cboe daily index CSVs (key-free).
    buckets = [
        ("VIX9D", 9, "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX9D_History.csv"),
        ("VIX", 30, "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv"),
        ("VIX3M", 93, "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX3M_History.csv"),
        ("VIX6M", 180, "https://cdn.cboe.com/api/global/us_indices/daily_prices/VIX6M_History.csv"),
    ]
    contracts = []
    settlement_date = dt.date.today().isoformat()
    for name, dte, url in buckets:
        try:
            lines = _http_get(url).decode("utf-8", errors="replace").strip().splitlines()
            if len(lines) < 2:
                continue
            headers = [h.strip().upper() for h in lines[0].split(",")]
            vals = [v.strip() for v in lines[-1].split(",")]
            row = dict(zip(headers, vals))
            close_val = float(row.get("CLOSE") or row.get(name) or vals[-1])
            raw_dt = row.get("DATE", "")
            if raw_dt:
                try:
                    settlement_date = dt.datetime.strptime(raw_dt, "%m/%d/%Y").strftime("%Y-%m-%d")
                except ValueError:
                    settlement_date = raw_dt
            contracts.append({
                "weekly": dte < 21,
                "days_to_expiration": dte,
                "settlement": round(close_val, 2),
                "symbol": name,
            })
        except Exception:
            continue

    structure = "unknown"
    front_to_second = 0.0
    if len(contracts) >= 2 and contracts[0]["settlement"] > 0:
        c0 = contracts[0]["settlement"]
        c1 = contracts[1]["settlement"]
        front_to_second = round(((c1 - c0) / c0) * 100.0, 2)
        structure = "contango" if c1 >= c0 else "backwardation"

    return {
        "settlement_date": settlement_date,
        "structure": structure,
        "front_to_second_month_pct": front_to_second,
        "contracts": contracts,
    }


def fetch_economic_calendar(params: dict[str, str]) -> dict[str, Any]:
    raw = _http_get_json("https://nfs.faireconomy.media/ff_calendar_thisweek.json")
    start_str = params.get("start_date", "")
    end_str = params.get("end_date", "")
    events = []
    for item in raw if isinstance(raw, list) else []:
        date_iso = (item.get("date") or "")[:10]
        if start_str and date_iso and date_iso < start_str:
            continue
        if end_str and date_iso and date_iso > end_str:
            continue
        events.append({
            "datetime": item.get("date", ""),
            "region": item.get("country", ""),
            "event": item.get("title", ""),
            "period": item.get("impact", ""),
            "actual": "",
            "consensus": item.get("forecast", ""),
            "prior": item.get("previous", ""),
            "revised_from": "",
        })
    return {
        "events": events,
        "pagination": {"page": 1, "page_size": len(events), "total": len(events), "has_next": False},
    }


def fetch_yfinance_calendar(kind: str, params: dict[str, str]) -> dict[str, Any]:
    try:
        import yfinance as yf  # type: ignore
    except ImportError:
        return {"events": [], "pagination": {"page": 1, "page_size": 0, "total": 0, "has_next": False}}

    symbol_param = (params.get("symbol") or "").strip().upper()
    symbols = [symbol_param] if symbol_param else [
        "AAPL", "MSFT", "NVDA", "AMZN", "GOOGL", "META", "TSLA", "JPM", "V", "UNH", "XOM", "WMT"
    ]
    start_str = params.get("start_date", "")
    end_str = params.get("end_date", "")
    events = []

    for sym in symbols:
        try:
            t = yf.Ticker(sym)
            info = getattr(t, "fast_info", None)
            mcap = float(getattr(info, "market_cap", 0.0) or 0.0) if info else 0.0
            if kind == "calendar.earnings":
                cal = t.calendar or {}
                edates = cal.get("Earnings Date") if isinstance(cal, dict) else None
                if not edates:
                    continue
                first_dt = edates[0] if isinstance(edates, (list, tuple)) else edates
                iso = str(first_dt)[:10]
                if start_str and iso < start_str:
                    continue
                if end_str and iso > end_str:
                    continue
                eps_est = cal.get("Earnings Average") if isinstance(cal, dict) else None
                events.append({
                    "datetime": iso,
                    "symbol": sym,
                    "company": sym,
                    "event": f"{sym} Earnings",
                    "timing": "TNS",
                    "eps_estimate": float(eps_est) if eps_est is not None else None,
                    "eps_actual": None,
                    "eps_surprise_pct": None,
                    "market_cap": mcap,
                })
            elif kind == "calendar.splits":
                splits = t.splits
                if splits is None or splits.empty:
                    continue
                for idx, ratio in splits.tail(3).items():
                    iso = str(idx)[:10]
                    if start_str and iso < start_str:
                        continue
                    if end_str and iso > end_str:
                        continue
                    events.append({
                        "payable_date": iso,
                        "symbol": sym,
                        "company": sym,
                        "old_shares": 1.0,
                        "new_shares": float(ratio),
                        "optionable": True,
                    })
        except Exception:
            continue

    return {
        "events": events,
        "pagination": {"page": 1, "page_size": len(events), "total": len(events), "has_next": False},
    }


def main() -> int:
    if len(sys.argv) < 2:
        print(json.dumps({"error": "Missing dataset_id"}))
        return 1
    dataset_id = sys.argv[1]
    params = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}

    try:
        if dataset_id == "crypto.global":
            out = fetch_crypto_global()
        elif dataset_id == "crypto.trending":
            out = fetch_crypto_trending()
        elif dataset_id == "rates.treasury":
            out = fetch_treasury_rates(params)
        elif dataset_id == "rates.euro_curve":
            out = fetch_euro_curve()
        elif dataset_id == "volatility.vix_futures":
            out = fetch_vix_futures()
        elif dataset_id == "calendar.economic":
            out = fetch_economic_calendar(params)
        elif dataset_id in ("calendar.earnings", "calendar.splits"):
            out = fetch_yfinance_calendar(dataset_id, params)
        else:
            out = {"error": f"Unsupported local dataset: {dataset_id}"}
            print(json.dumps(out))
            return 2
        print(json.dumps(out))
        return 0
    except Exception as exc:
        print(json.dumps({"error": str(exc)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
