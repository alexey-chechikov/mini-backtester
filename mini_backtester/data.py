"""Download and cache public OHLCV candles from the Binance REST API.

The Binance klines endpoint is public and needs no API key. Candles are cached
as CSV under ./data so repeated backtests don't re-download.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

import pandas as pd
import requests

BINANCE_KLINES_URL = "https://api.binance.com/api/v3/klines"
DATA_DIR = Path("data")
_MAX_LIMIT = 1000  # Binance hard cap per request

# Interval -> milliseconds, used to page through history.
_INTERVAL_MS = {
    "1m": 60_000,
    "5m": 300_000,
    "15m": 900_000,
    "1h": 3_600_000,
    "4h": 14_400_000,
    "1d": 86_400_000,
}


def _cache_path(symbol: str, interval: str) -> Path:
    return DATA_DIR / f"{symbol}_{interval}.csv"


def download(symbol: str, interval: str, days: int) -> pd.DataFrame:
    """Fetch `days` of candles, paging the API in 1000-candle chunks."""
    if interval not in _INTERVAL_MS:
        raise ValueError(f"unsupported interval: {interval}")

    end_ms = int(time.time() * 1000)
    start_ms = end_ms - days * 86_400_000
    step = _INTERVAL_MS[interval]

    rows: list[list] = []
    cursor = start_ms
    while cursor < end_ms:
        resp = requests.get(
            BINANCE_KLINES_URL,
            params={
                "symbol": symbol,
                "interval": interval,
                "startTime": cursor,
                "limit": _MAX_LIMIT,
            },
            timeout=15,
        )
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        rows.extend(batch)
        # Advance past the last candle's open time.
        cursor = batch[-1][0] + step
        time.sleep(0.25)  # stay polite to the public endpoint

    df = pd.DataFrame(
        rows,
        columns=[
            "open_time", "open", "high", "low", "close", "volume",
            "close_time", "quote_volume", "trades",
            "taker_base", "taker_quote", "ignore",
        ],
    )
    df = df[["open_time", "open", "high", "low", "close", "volume"]].copy()
    df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
    for col in ("open", "high", "low", "close", "volume"):
        df[col] = df[col].astype(float)
    df = df.drop_duplicates("open_time").reset_index(drop=True)
    return df


def load_or_download(symbol: str, interval: str, days: int = 365) -> pd.DataFrame:
    """Return cached candles if present, otherwise download and cache them."""
    path = _cache_path(symbol, interval)
    if path.exists():
        df = pd.read_csv(path, parse_dates=["open_time"])
        return df
    DATA_DIR.mkdir(exist_ok=True)
    df = download(symbol, interval, days)
    df.to_csv(path, index=False)
    return df


def main() -> None:
    parser = argparse.ArgumentParser(description="Download public Binance OHLCV data")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--interval", default="1h", choices=sorted(_INTERVAL_MS))
    parser.add_argument("--days", type=int, default=365)
    args = parser.parse_args()

    df = load_or_download(args.symbol, args.interval, args.days)
    print(f"{args.symbol} {args.interval}: {len(df)} candles "
          f"({df['open_time'].iloc[0]} -> {df['open_time'].iloc[-1]})")
    print(f"cached at {_cache_path(args.symbol, args.interval)}")


if __name__ == "__main__":
    main()
