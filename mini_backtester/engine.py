"""Event-driven backtest loop.

The engine walks candles one at a time. The strategy only ever sees the
current bar, so it cannot peek at the future. Signals are filled on the
*next* bar's open to avoid look-ahead bias.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .strategy import Strategy


@dataclass
class Trade:
    entry_time: pd.Timestamp
    entry_price: float
    exit_time: pd.Timestamp
    exit_price: float
    return_pct: float


@dataclass
class BacktestResult:
    equity_curve: list[float] = field(default_factory=list)
    trades: list[Trade] = field(default_factory=list)
    bars: int = 0
    start: pd.Timestamp | None = None
    end: pd.Timestamp | None = None


def run_backtest(
    candles: pd.DataFrame,
    strategy: Strategy,
    fee: float = 0.0004,
) -> BacktestResult:
    """Run a long/flat backtest.

    Args:
        candles: DataFrame with open_time/open/high/low/close/volume.
        strategy: a Strategy instance.
        fee: per-side fee as a fraction (0.0004 = 4 bps, typical taker).

    Returns:
        BacktestResult with equity curve and closed trades.
    """
    result = BacktestResult(bars=len(candles))
    if candles.empty:
        return result

    result.start = candles["open_time"].iloc[0]
    result.end = candles["open_time"].iloc[-1]

    position = 0          # 1 = long, 0 = flat
    entry_price = 0.0
    entry_time: pd.Timestamp | None = None
    equity = 1.0          # normalized account value
    pending: str | None = None  # signal to fill on the next bar's open

    rows = candles.to_dict("records")
    for i, bar in enumerate(rows):
        # --- fill any signal raised on the previous bar ---
        if pending == "BUY" and position == 0:
            position = 1
            entry_price = bar["open"] * (1 + fee)
            entry_time = bar["open_time"]
        elif pending == "SELL" and position == 1:
            exit_price = bar["open"] * (1 - fee)
            ret = exit_price / entry_price - 1.0
            equity *= 1.0 + ret
            result.trades.append(
                Trade(entry_time, entry_price, bar["open_time"], exit_price, ret)
            )
            position = 0
        pending = None

        # --- mark-to-market equity for the curve ---
        if position == 1:
            mtm = equity * (bar["close"] / entry_price)
        else:
            mtm = equity
        result.equity_curve.append(mtm)

        # --- ask the strategy for the next signal ---
        pending = strategy.on_bar(bar, position)

    # Close any open position at the final close.
    if position == 1 and entry_time is not None:
        last = rows[-1]
        exit_price = last["close"] * (1 - fee)
        ret = exit_price / entry_price - 1.0
        equity *= 1.0 + ret
        result.trades.append(
            Trade(entry_time, entry_price, last["open_time"], exit_price, ret)
        )
        result.equity_curve[-1] = equity

    return result
