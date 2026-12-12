# Codex Trader AI Research

An offline companion for evaluating paper forecasts. This is the standalone evaluation component, not the hosted Mason assistant or a live trading bot. It cannot connect to an account, generate live predictions or place an order.

## Quick start

Requires Python 3.10+. No installation, network access, credentials or third-party dependencies.

```sh
python3 trader.py examples/forecasts.json examples/results.json
python3 -m unittest discover -s tests -v
```

The included files are fictional. The CLI should print 4 submitted forecasts, 2 scored, 2 paired, 1 late and 1 pending. The model Brier score is 0.125 and the shared-event baseline is 0.14125. These fixtures verify the math, not a trading edge.

## Bring your own research data

- Forecast row: `event`, `revision`, `issued_at`, `closes_at`, `probability`, optional `baseline`.
- Outcome row: `event`, `revision`, `status` (`final`, `pending` or `void`), `settled_at`, and for finals only, integer `outcome` (`0` or `1`). For pending/void rows use the time you checked or recorded the status.
- Use ISO timestamps with time zones and exact matching event/revision identifiers. Keep your own forecast file before outcomes are known. This tool checks timestamps, but cannot prove that pasted timestamps reflect genuine precommitments or that results are official.
- Brier score is the mean squared probability error; lower is better. The paired comparison uses identical events for both forecasts. Unpaired model results are reported separately. No inference about accuracy or profitability is justified by the fictional example.
- Use only results you have permission to use. Keep personal data and production logs out of issues and examples.

A useful contribution is a reproducible scoring bug or an independently generated fictional test case. Research only; no investment or betting advice.
