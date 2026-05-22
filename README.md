# mini-backtester

A small **event-driven backtest engine** for crypto strategies, built on public Binance
OHLCV data. It walks candles one bar at a time through a strategy, simulates fills, and
reports performance metrics (PnL, drawdown, Sharpe, win rate).

This is a learning / portfolio project — a simplified, public-data version of the kind of
backtesting infrastructure I build for live trading research.

## Why event-driven?

Vectorized backtests are fast but quietly leak future information. An event-driven loop
processes one candle at a time, so the strategy only ever sees data it would have had
live — which makes results far closer to reality.

## Install

```bash
git clone https://github.com/alexey-chechikov/mini-backtester
cd mini-backtester
pip install -r requirements.txt
```

## Quick start

```bash
# 1. Download public historical candles from Binance
python -m mini_backtester.data --symbol BTCUSDT --interval 1h --days 365

# 2. Run a backtest with the built-in SMA-crossover strategy
python -m mini_backtester.run --symbol BTCUSDT --interval 1h --fast 20 --slow 50
```

Example output (real run, BTCUSDT 1h, May 2025 -> May 2026):

```
=== Backtest report: BTCUSDT 1h ===
Period:        2025-05-22 -> 2026-05-22 (8760 bars)
Strategy:      SMA crossover (fast=20, slow=50)
Trades:        94
Win rate:      33.0%
Total return:  -16.8%
Max drawdown:  -30.1%
Sharpe (ann.): -0.55
```

## On the result

The SMA crossover loses money here — and that is the expected outcome, not a bug.
A simple moving-average crossover gets repeatedly chopped up in ranging markets;
the same run across symbols and timeframes shows the pattern clearly:

| Market      | Trades | Win rate | Return  | Max DD  | Sharpe |
|-------------|--------|----------|---------|---------|--------|
| BTCUSDT 1h  | 94     | 33.0%    | -16.8%  | -30.1%  | -0.55  |
| ETHUSDT 1h  | 95     | 34.7%    | -13.2%  | -46.4%  | -0.15  |
| BTCUSDT 4h  | 25     | 44.0%    | -6.0%   | -34.1%  | -0.13  |

The point of this project is the **engine**, not this particular strategy: an honest,
look-ahead-free backtest will tell you when an idea does not work — which is exactly
what it is doing here. Lower-frequency timeframes get chopped less, but a naive
crossover is not an edge on its own.

## Project layout

```
mini_backtester/
  data.py        # download & cache public Binance OHLCV
  engine.py      # event-driven backtest loop + fill simulation
  strategy.py    # Strategy base class + SMA-crossover example
  metrics.py     # PnL, drawdown, Sharpe, win rate
  run.py         # CLI entry point
```

## Writing your own strategy

Subclass `Strategy` and implement `on_bar`:

```python
from mini_backtester.strategy import Strategy

class MyStrategy(Strategy):
    def on_bar(self, bar, position):
        if some_condition(bar):
            return "BUY"
        if other_condition(bar):
            return "SELL"
        return None  # hold
```

## Notes & limitations

- Single asset, long/flat only — kept intentionally simple.
- Fills are simulated at the next bar's open with a configurable fee.
- Not financial advice; for research and educational use.

## License

MIT
