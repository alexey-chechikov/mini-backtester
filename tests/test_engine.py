"""Tests for the backtest engine — run with `pytest`."""

import pandas as pd

from mini_backtester.engine import run_backtest
from mini_backtester.metrics import total_return
from mini_backtester.strategy import Strategy


def _candles(closes: list[float]) -> pd.DataFrame:
    """Build a minimal OHLCV frame where open == close for each bar."""
    times = pd.date_range("2024-01-01", periods=len(closes), freq="1h")
    return pd.DataFrame({
        "open_time": times,
        "open": closes,
        "high": closes,
        "low": closes,
        "close": closes,
        "volume": [1.0] * len(closes),
    })


class BuyOnceHold(Strategy):
    """Buy on the first bar, then hold to the end."""

    def __init__(self) -> None:
        self._bought = False

    def on_bar(self, bar, position):
        if not self._bought:
            self._bought = True
            return "BUY"
        return None


def test_no_trades_on_empty_strategy():
    class DoNothing(Strategy):
        def on_bar(self, bar, position):
            return None

    result = run_backtest(_candles([100, 101, 102]), DoNothing(), fee=0.0)
    assert result.trades == []
    assert total_return(result) == 0.0


def test_buy_and_hold_captures_price_move():
    # The BUY raised on bar 0 fills at bar 1's open (120) -- no look-ahead.
    # Entry 120 -> exit 200 at the final close => +66.7%.
    result = run_backtest(_candles([100, 120, 150, 200]), BuyOnceHold(), fee=0.0)
    assert len(result.trades) == 1
    assert abs(total_return(result) - (200 / 120 - 1.0)) < 1e-9


def test_fees_reduce_return():
    no_fee = run_backtest(_candles([100, 100]), BuyOnceHold(), fee=0.0)
    with_fee = run_backtest(_candles([100, 100]), BuyOnceHold(), fee=0.01)
    # Flat price but fees on entry and exit -> result must be negative.
    assert total_return(with_fee) < total_return(no_fee)
    assert total_return(with_fee) < 0.0
