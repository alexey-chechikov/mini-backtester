"""Strategy base class and a built-in SMA-crossover example.

A strategy sees one bar at a time via `on_bar` and returns a signal:
"BUY", "SELL", or None (hold). The engine handles position state and fills.
"""

from __future__ import annotations

from collections import deque
from typing import Optional


class Strategy:
    """Base class. Subclass and implement `on_bar`."""

    def on_bar(self, bar: dict, position: int) -> Optional[str]:
        """Decide on a bar.

        Args:
            bar: dict with open/high/low/close/volume for the current candle.
            position: 1 if currently long, 0 if flat.

        Returns:
            "BUY", "SELL", or None.
        """
        raise NotImplementedError


class SmaCrossover(Strategy):
    """Classic moving-average crossover.

    Go long when the fast SMA crosses above the slow SMA, exit when it
    crosses back below. Long/flat only — no shorting.
    """

    def __init__(self, fast: int = 20, slow: int = 50) -> None:
        if fast >= slow:
            raise ValueError("fast period must be shorter than slow period")
        self.fast = fast
        self.slow = slow
        self._closes: deque[float] = deque(maxlen=slow)
        self._prev_fast: Optional[float] = None
        self._prev_slow: Optional[float] = None

    def on_bar(self, bar: dict, position: int) -> Optional[str]:
        self._closes.append(bar["close"])
        if len(self._closes) < self.slow:
            return None  # not enough history yet

        closes = list(self._closes)
        fast_sma = sum(closes[-self.fast:]) / self.fast
        slow_sma = sum(closes) / self.slow

        signal: Optional[str] = None
        if self._prev_fast is not None:
            crossed_up = self._prev_fast <= self._prev_slow and fast_sma > slow_sma
            crossed_down = self._prev_fast >= self._prev_slow and fast_sma < slow_sma
            if crossed_up and position == 0:
                signal = "BUY"
            elif crossed_down and position == 1:
                signal = "SELL"

        self._prev_fast, self._prev_slow = fast_sma, slow_sma
        return signal
