"""Performance metrics computed from a BacktestResult."""

from __future__ import annotations

import math

from .engine import BacktestResult

# Annualization factor per candle interval (number of bars in a year).
_BARS_PER_YEAR = {
    "1m": 525_600,
    "5m": 105_120,
    "15m": 35_040,
    "1h": 8_760,
    "4h": 2_190,
    "1d": 365,
}


def total_return(result: BacktestResult) -> float:
    """Final equity minus starting equity, as a fraction."""
    if not result.equity_curve:
        return 0.0
    return result.equity_curve[-1] - 1.0


def max_drawdown(result: BacktestResult) -> float:
    """Largest peak-to-trough drop in the equity curve (negative fraction)."""
    peak = -math.inf
    worst = 0.0
    for value in result.equity_curve:
        peak = max(peak, value)
        worst = min(worst, value / peak - 1.0)
    return worst


def win_rate(result: BacktestResult) -> float:
    """Fraction of closed trades that were profitable."""
    if not result.trades:
        return 0.0
    wins = sum(1 for t in result.trades if t.return_pct > 0)
    return wins / len(result.trades)


def sharpe(result: BacktestResult, interval: str) -> float:
    """Annualized Sharpe ratio from per-bar equity returns (risk-free = 0)."""
    curve = result.equity_curve
    if len(curve) < 2:
        return 0.0

    rets = [curve[i] / curve[i - 1] - 1.0 for i in range(1, len(curve))]
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / len(rets)
    std = math.sqrt(var)
    if std == 0:
        return 0.0

    factor = math.sqrt(_BARS_PER_YEAR.get(interval, 8_760))
    return (mean / std) * factor


def summary(result: BacktestResult, interval: str) -> dict:
    """Bundle all metrics into a dict for reporting."""
    return {
        "trades": len(result.trades),
        "win_rate": win_rate(result),
        "total_return": total_return(result),
        "max_drawdown": max_drawdown(result),
        "sharpe": sharpe(result, interval),
    }
