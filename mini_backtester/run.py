"""CLI entry point: load data, run a backtest, print a report."""

from __future__ import annotations

import argparse

from .data import load_or_download
from .engine import run_backtest
from .metrics import summary
from .strategy import SmaCrossover


def main() -> None:
    parser = argparse.ArgumentParser(description="Run an SMA-crossover backtest")
    parser.add_argument("--symbol", default="BTCUSDT")
    parser.add_argument("--interval", default="1h")
    parser.add_argument("--days", type=int, default=365)
    parser.add_argument("--fast", type=int, default=20, help="fast SMA period")
    parser.add_argument("--slow", type=int, default=50, help="slow SMA period")
    parser.add_argument("--fee", type=float, default=0.0004, help="per-side fee")
    args = parser.parse_args()

    candles = load_or_download(args.symbol, args.interval, args.days)
    strategy = SmaCrossover(fast=args.fast, slow=args.slow)
    result = run_backtest(candles, strategy, fee=args.fee)
    stats = summary(result, args.interval)

    print(f"\n=== Backtest report: {args.symbol} {args.interval} ===")
    if result.start is not None:
        print(f"Period:        {result.start.date()} -> {result.end.date()} "
              f"({result.bars} bars)")
    print(f"Strategy:      SMA crossover (fast={args.fast}, slow={args.slow})")
    print(f"Trades:        {stats['trades']}")
    print(f"Win rate:      {stats['win_rate'] * 100:.1f}%")
    print(f"Total return:  {stats['total_return'] * 100:+.1f}%")
    print(f"Max drawdown:  {stats['max_drawdown'] * 100:.1f}%")
    print(f"Sharpe (ann.): {stats['sharpe']:.2f}\n")


if __name__ == "__main__":
    main()
