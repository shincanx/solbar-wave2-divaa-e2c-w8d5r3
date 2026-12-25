"""Wave2 five leaders at sixteen percent, eighteen-hour rank.

Design intent, written for this entry alone. The final window is a future
seventy-two hourly bars that nobody has seen, so the rule below is built to
behave sensibly on an unseen tape rather than to memorise the development
window. Capital is ten thousand paper dollars, long only, and a prize needs
final net profit above a plain buy-and-hold basket, so sitting still is not
enough yet reckless concentration is not required either.

Five names spread risk: at most five leaders are held at once, each aimed at
sixteen percent of equity. Five times sixteen is eighty, leaving roughly a
fifth of the account uncommitted even when every slot is full. That spare
cash is deliberate. One memecoin can gap hard between hourly bars, and a
single-name book would let that one gap decide the whole result, while five
names mean a bad hour in one symbol is diluted by the other four and by the
cash reserve. No symbol is ever asked to carry the account.

Momentum eighteen hours: each symbol is scored by its own close now divided
by its close eighteen bars ago, minus one, using history this bot records
itself from every batch it answers. Eighteen hours is long enough that one
noisy hourly print rarely flips the ranking, and short enough that a fresh
three-day final window still produces several independent readings. Only
positive scores qualify, so a falling tape produces no candidates at all
rather than a least-bad basket bought out of habit.

Cash default: when fewer than five symbols have positive eighteen-hour
momentum, the empty slots stay in cash. Cash is the default position, not a
failure state. In a broad selloff the buy-and-hold baseline bleeds on every
name it owns, while this bot can simply refuse to participate until some
symbol actually starts rising again. That asymmetry, participate in strength
and abstain in weakness, is the whole edge being attempted here.

Cap headroom: the harness caps any symbol at twenty-five percent of equity,
and the sixteen percent target sits well under that cap. The headroom means
a winner can appreciate for several bars before the cap binds, and a top-up
order is additionally clipped by the remaining room to the cap so a buy
never asks for weight the harness would reject. Orders are only reconsidered
every six bars, which keeps turnover, fees and slippage low, and a position
is only topped up when it has drifted below ninety percent of target, which
avoids dust orders that pay fees to move nothing.

Robust final: nothing here reads a clock, a file, the network or a random
source; the same bars always produce the same orders, bar after bar, which
the double execution check demands. Hello gives the universe and caps, each
batch gives fresh bars and the account, and the reply is a short list of
orders: sells first for names that fell out of the leaders, then buys for
leaders below target, trimmed to the per-bar order cap with sells kept
first because freeing a stale name matters more than adding a new one.
Buys are limited by the cash actually in hand when the reply is composed,
never by hoped-for sell proceeds, because the harness fills buys against
cash on hand. A generous slippage bound is used so a genuine leader is not
skipped over a small modelled move, while the modest sixteen percent sizing
keeps market impact small in the first place.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

LOOKBACK = 18
REBALANCE_EVERY = 6
LEADERS = 5
TARGET_FRACTION = 0.16
TOPUP_FRACTION = 0.9
CAP_FRACTION = 0.25
MIN_NOTIONAL = 1_000_000
SLIPPAGE_BPS = 10000

history = {}


def on_batch(state, batch):
    seq = state.seq
    for bar in batch["bars"]:
        closes = history.setdefault(bar["symbol"], {})
        closes[seq] = int(bar["c"])
        # Revision: prune closes older than the lookback anchor. The score
        # only ever reads seq and seq-18, so keeping the whole run in memory
        # was waste; dropping stale closes changes no decision.
        for stale in [s for s in closes if s < seq - LOOKBACK]:
            del closes[stale]
    if seq < LOOKBACK or seq % REBALANCE_EVERY != 0:
        return []
    scored = []
    for symbol in state.symbols:
        closes = history.get(symbol, {})
        now = closes.get(seq)
        then = closes.get(seq - LOOKBACK)
        if now is None or then is None or then <= 0:
            continue
        score = now / then - 1.0
        if score > 0:
            scored.append((score, symbol))
    scored.sort(key=lambda item: (-item[0], item[1]))
    candidates = [symbol for _, symbol in scored[:LEADERS]]
    candidate_set = set(candidates)
    orders = []
    for symbol in sorted(state.positions):
        holding = state.positions[symbol]
        if symbol not in candidate_set and holding.qty > 0:
            orders.append({
                "side": "sell",
                "symbol": symbol,
                "qty": holding.qty,
                "max_slippage_bps": SLIPPAGE_BPS,
            })
    equity = state.equity
    target = int(TARGET_FRACTION * equity)
    cash_left = state.cash
    for symbol in candidates:
        holding = state.positions.get(symbol)
        value = state.value(symbol, holding.qty) if holding else 0
        if value >= TOPUP_FRACTION * target:
            continue
        amount = min(target - value, cash_left, int(CAP_FRACTION * equity) - value)
        if amount < MIN_NOTIONAL:
            continue
        orders.append({
            "side": "buy",
            "symbol": symbol,
            "notional_quote_units": amount,
            "max_slippage_bps": SLIPPAGE_BPS,
        })
        cash_left -= amount
    cap = state.hello["caps"]["max_orders_per_bar"]
    return orders[:cap]


if __name__ == "__main__":
    makefun_bars.run(on_batch)
