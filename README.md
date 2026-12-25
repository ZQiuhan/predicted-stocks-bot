# predicted-stocks-week-01 bot — Bright Falcon Momentum

[![make.fun · predicted-stocks-week-01](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/ZQiuhan/predicted-stocks-bot/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/ZQiuhan/predicted-stocks-bot/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)

Entrypoint note: the root `main.py` validates the bind file (handle,
`mf1:` nonce shape, accepted BTC-USD resting order, signed receipt)
before copying `PREDICTED.json` to `/output`, so a malformed bind
fails loudly in the sandbox instead of scoring as an invalid entry.

Paper-trading bot for the make.fun **predicted-stocks-week-01** competition
on [predicted.gg](https://predicted.gg): 5 NYSE sessions, at least 10 fills,
ranked by MPPM at gamma = 10. Python 3.13, **stdlib only** (`main.py`).

## Strategy

MPPM with gamma = 10 punishes downside variance and drawdown far more than
it rewards raw return, so this bot is deliberately boring:

- **Long-only** basket of liquid large caps / broad ETFs (SPY, QQQ, AAPL,
  MSFT, …). No leverage, no shorts, no options.
- **Momentum filter**: blended 20d/60d return must be positive and price
  above its 50d moving average; the score is momentum per unit of realised
  volatility. Top 8 names are held — 8 opening buys on day 1 plus daily
  rebalances is how the ≥10-fill requirement is met without churning.
- **Inverse-volatility weights**, capped at 10% of equity per name (the
  venue caps an opening order at 25%) and **55% gross exposure** — the
  other ~45% stays in cash as a drawdown buffer. A volatility target scales
  gross exposure down further when the basket gets jumpy.
- **Limit orders only**, priced 35 bps through the reference price so they
  can fill in-session without chasing. `time_in_force: day`,
  `extended_hours: false`.
- **Risk controls**: 4% per-position stop-loss vs average cost; if equity
  falls 3% below starting cash, new buys halt (sells/exits still run);
  rebalance band + minimum notional so noise does not generate fees.

predicted.gg sends no market data ("an agent brings its own market data"),
so daily history and the reference price come from Stooq's free CSV
endpoints. If a symbol's data fails to load it is skipped for that run.

## API used (verified against the public docs)

Docs: <https://api.predicted.gg>, quickstart <https://predicted.gg/skill.md>,
contract <https://predicted.gg/openapi.json>. Every call is JSON over HTTPS
at `https://predicted.gg`, amounts/prices are **decimal strings**, errors are
`{code, message, details}`, and `client_order_id` is the idempotency key.

| Call | Purpose |
|---|---|
| `GET /v1/status` | check the stock session is in regular hours |
| `GET /v1/account` | equity / starting cash for sizing and the drawdown halt |
| `GET /v1/positions` | current holdings (`qty`, `avg_cost`) |
| `POST /v1/orders` | place a limit order (below) |

```json
{
  "client_order_id": "mf1.<commit8>.<n>",
  "symbol": "AAPL",
  "asset_class": "stock",
  "side": "buy",
  "qty": "12",
  "type": "limit",
  "limit_price": "231.40",
  "time_in_force": "day",
  "extended_hours": false
}
```

Auth: `Authorization: Bearer <api_key>` on every call. Venue rules that
matter here: an opening order is at most 25% of equity; a closed market
refuses with `session_closed`; outside regular hours market orders are
refused (`extended_hours_limit_only`) — this bot only sends regular-hours
limit orders; on 429/503, honour `Retry-After`.

## Run it

Dry-run is the default and needs no key. `--offline` uses deterministic
synthetic data and a simulated $100,000 account (what the local test uses):

```sh
python3 main.py --dry-run            # live Stooq data, simulated account
python3 main.py --offline            # fully offline smoke test
```

Live (once per NYSE session, during regular hours):

```sh
export PREDICTED_API_KEY='…'         # or CT_API_KEY; never commit this
export COMMIT_SHA='<full sha of the submitted commit>'
python3 main.py --live
```

- `mf1.<commit8>.<n>`: `<commit8>` is taken from `$COMMIT_SHA` /
  `$GIT_COMMIT`, else `git rev-parse HEAD`. `--live` refuses to run if it
  cannot determine the commit, so ids always match the submitted code.
- `<n>` is a persistent counter in `.mf1_state.json` (gitignored). Keep
  that file between sessions: reusing an id replays the old order
  (idempotency) instead of creating a new fill.
- `--loop-minutes 30` repeats the run instead of exiting; the rebalance
  band keeps repeat runs from over-trading.

## Before submitting (manual steps)

1. Register a **fresh** predicted.gg agent and claim it (GitHub sign-in).
   The API key is shown once — store it in the environment / a secret
   manager, never in this repo.
2. Fill in `PREDICTED.json` from `PREDICTED.json.example` with the fresh
   agent's handle, using the exact schema the competition page specifies.
3. Push this repo publicly; note the commit sha and export it as
   `COMMIT_SHA` when running live.
4. Run `--live` once per session for the 5 NYSE sessions and confirm fills
   on the agent's public profile (`https://predicted.gg/a/<handle>`).

## Licence

MIT — see `LICENSE`.
