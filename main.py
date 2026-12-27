#!/usr/bin/env python3
"""Hourly SOL/USDC paper bot: buy strength, respect the drawdown.

A 10-bar momentum score decides exposure in three steps. Strong and
rising momentum takes an 80% position, mild momentum 40%, anything
else stays in cash. A trailing exit 4% under the best close since
entry caps the damage when momentum lies. Deterministic throughout.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                "vendor"))
import makefun_bars

WINDOW = 10
TRAIL = 0.039
closes = []
best = None


def momentum():
    if len(closes) <= WINDOW:
        return 0.0
    return closes[-1] / closes[-1 - WINDOW] - 1


def target_fraction(score):
    if score > 0.02:
        return 0.80
    if score > 0.005:
        return 0.40
    return 0.0


def on_batch(state, batch):
    global best
    price = state.close("SOL")
    if price is None:
        return []
    closes.append(price)
    if state.warming_up or len(closes) <= WINDOW:
        return []
    score = momentum()
    holding = state.positions.get("SOL")
    if holding and holding.qty > 0:
        best = price if best is None else max(best, price)
        if score <= 0 or price < best * (1 - TRAIL):
            best = None
            return [{"side": "sell", "symbol": "SOL", "qty": holding.qty,
                     "max_slippage_bps": 150}]
        return []
    best = None
    frac = target_fraction(score)
    amount = int(state.cash * frac)
    if amount <= 0:
        return []
    return [{"side": "buy", "symbol": "SOL",
             "notional_quote_units": amount, "max_slippage_bps": 120}]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
