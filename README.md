# Wave2 Five Leaders at Sixteen Percent, Eighteen-Hour Rank

[![make.fun](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-e74995a9.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-e74995a9) [![rank](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-e74995a9/shincanx/solbar-wave2-divaa-e2c-w8d5r3/rank.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-e74995a9) [![reward](https://make.fun/badge/u-bryanphan-solana-1h-bar-paper-e74995a9/shincanx/solbar-wave2-divaa-e2c-w8d5r3/reward.svg)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-e74995a9)

Entry for the make.fun bounty
[Solana 1H Bar Paper Sprint (Dec 25 Wave 2)](https://make.fun/bounty/u-bryanphan-solana-1h-bar-paper-e74995a9):
a deterministic paper-trading bot on hourly Solana bars
(`agent-fun/bars-replay/v1`), ranked by net PnL on a future 72-bar final
window, with prizes only above the buy-and-hold baseline. Paper money only;
no real funds are traded.

## Strategy

- Universe: FARTCOIN, JITOSOL, POPCAT, RAY, SOL, WETH, WIF on 1h bars,
  $10,000 paper capital, long only.
- The bot records every close it sees. It only acts on bars where
  `seq >= 18` and `seq % 6 == 0` (every six hours, after an 18-bar
  lookback exists).
- Each symbol is scored by 18-hour momentum: `close[seq] / close[seq-18] - 1`.
  The top five symbols with a strictly positive score are the leaders;
  empty slots stay in cash, so a falling tape is simply not bought.
- Held symbols that are no longer leaders are sold in full. Each leader is
  targeted at 16% of equity (five leaders = 80% invested, ~20% cash
  reserve, well under the 25% per-symbol cap) and topped up only when its
  value is below 90% of target.
- A buy is clipped by the gap to target, by cash actually on hand in the
  reply (sell proceeds never fund same-reply buys), and by headroom to the
  25% cap; buys under $1 are skipped. `max_slippage_bps` is 10000 and the
  reply is trimmed to `max_orders_per_bar` with sells kept first.

## Parameters

| Parameter | Value |
|---|---|
| Lookback | 18 bars |
| Rebalance | every 6 bars, from seq 18 |
| Leaders held | up to 5, positive momentum only |
| Target weight | 16% of equity per leader |
| Top-up threshold | below 90% of target |
| Per-symbol cap respected | 25% of equity |
| Minimum buy | $1 |
| Max slippage | 10000 bps |

## Dev metrics

Local grade on the kit's dev window (136 bars, process driver):

- Net PnL: **+37.969964 USDC** (return 0.003797)
- Max drawdown: 0.0235 (2.35%)
- Trades: 31 over 7 symbols, 0 rejected
- Fees: 55.660224 USDC; net PnL at 2x fees: -17.680395 USDC
- Guardrails (>= 8 trades, max drawdown <= 25%): met

## How it runs

`main.py` is Python standard library only. It vendors the kit shim at
`vendor/makefun_bars.py`, speaks the bars-replay line protocol on
stdin/stdout (hello, then one orders reply per batch/bar), and is fully
deterministic: no clock, network, files or randomness.

Grade locally with the competition kit:

```sh
node cli/makefun.mjs grade-local --kit . --bot <this repo> --driver docker
```

## Final window

The final phase is a future 72 hourly bars recorded after entries close.
The same rule runs unchanged: 18-hour momentum ranking every six bars,
five leaders at 16%, cash when nothing is rising. Nothing is fitted to the
dev window beyond the choice of these round parameters, so behaviour on
the unseen final tape is the same participation-in-strength, abstention-in-
weakness profile measured above.
