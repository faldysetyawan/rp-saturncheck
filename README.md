# rp-saturncheck

Read-only Saturn-era readiness reports for Rocket Pool node operators.
Given a node address, `rp-saturncheck` reads public protocol state at one
pinned block number and produces a dated, reproducible report (JSON +
Markdown): registration, legacy minipools and their states, megapool
validators/bond/debt, RPL stake, express-queue tickets, and plain-language
findings. Every contract address is resolved through RocketStorage at
runtime, so reports stay correct across protocol upgrades.

**Read-only by design:** no keys, no signing, no transactions — only
`eth_call` against a public RPC endpoint. Pure Python 3.10+ standard
library, zero dependencies.

## Quickstart (10 minutes)

```bash
git clone https://github.com/faldysetyawan/rp-saturncheck
cd rp-saturncheck

# Offline demo against the bundled fixture (no network needed)
python3 -m rp_saturncheck readiness 0x1111111111111111111111111111111111111111 \
  --fixture fixtures/synthetic_mainnet.json \
  --out report.json --markdown report.md

# Live report for a real node (mainnet)
python3 -m rp_saturncheck readiness <node-address> \
  --out report.json --markdown report.md

# rETH liquidity snapshot (JSON + HTML + CSV + Markdown)
python3 -m rp_saturncheck liquidity \
  --out liquidity.json --html liquidity.html \
  --csv liquidity.csv --markdown liquidity.md

# Offline liquidity demo against the bundled synthetic fixture
python3 -m rp_saturncheck liquidity \
  --fixture fixtures/liquidity_synthetic.json --out liquidity.json

# Hoodi testnet
python3 -m rp_saturncheck readiness <node-address> --network hoodi \
  --out report.json --markdown report.md

# Reproduce a published report exactly
python3 -m rp_saturncheck readiness <node-address> --block <block-number>

# Run the test suite (offline)
python3 -m unittest discover -s tests
```

Options: `--rpc <url>` for your own endpoint, `--record <path>` to save
the RPC responses as a fixture while generating a report.

## What the report contains

- **Findings first** — expired megapool delegate, locked validators,
  megapool debt, legacy RPL stake below minimum, minipools waiting in
  Prelaunch, dissolved minipools, express-ticket status, unclaimed rewards.
- **Registration** — registration time, timezone, withdrawal address,
  average node fee, smoothing-pool opt-in.
- **Bond, stake, queue** — ETH bonded/borrowed (split megapool/minipool),
  RPL staked/unstaking/locked, collateralisation ratio, the live
  1-validator bond requirement read from the contracts, deposit credit,
  express tickets.
- **Minipools** — counts plus per-minipool status, bond, user ETH, fee.
- **Megapool** — validator counts, per-validator state (staked, in queue,
  exiting, locked, dissolved), bond/capital, debt, pending rewards,
  delegate expiry.
- **Protocol context** — deposit-pool excess balance, express/standard
  queue lengths, rETH exchange rate and collateral.
- **Contracts** — every address resolved via RocketStorage at that block.
- **What these numbers mean** — plain-language explanations of bond,
  RPL stake, express tickets, megapool debt/locked validators and
  protocol context, each linked to the official Rocket Pool docs.

## Liquidity snapshot

`rp-saturncheck liquidity` produces a dated snapshot of the conditions
that matter to people minting or redeeming rETH, at one pinned block:

- **Deposit pool** — balance (node/user split; the user balance is a
  signed value and goes negative when queued node bonds exceed user
  deposits), excess balance, maximum single deposit,
  express/standard queue lengths.
- **Deposit settings** — deposits enabled, minimum deposit, pool-size
  cap, deposit fee.
- **rETH** — exchange rate, total collateral, collateral rate, total
  supply, ETH value of 1 rETH and rETH value of 1 ETH, contract ETH
  balance.
- **Network balances** — total ETH, total rETH supply, balances
  block/timestamp, ETH utilisation rate.
- **Derived** — redemption capacity (ETH and max burnable rETH),
  deposit-pool headroom, collateral share of supply.
- **Findings + explanations** — plain-language summary with links to
  official docs. The snapshot reports conditions only; it never mints,
  redeems, or recommends a trade.

Outputs: JSON, a self-contained static HTML page, a flat CSV export
(`metric,value_wei_or_raw,value_eth`) for archiving/diffing, and
Markdown. Sample outputs live in `samples/`.

**Recorded mainnet sample** (`samples/liquidity-mainnet-sample.*`,
fixture `fixtures/liquidity_mainnet.json`, block 26549646,
2026-12-03): 1 rETH = 1.176880 ETH; rETH supply 300,918.47;
deposit-pool balance 0.336320 ETH against 2,688 ETH of queued node
bonds (signed user balance −2,687.663680 ETH); 672 validators queued
(express 214, standard 458); redemption collateral effectively zero
(10,715,351,621 wei) — protocol-rate burns were constrained at that
block while validator demand for capital was high. Reproduce it
offline with
`python3 -m rp_saturncheck liquidity --fixture fixtures/liquidity_mainnet.json`.

## Fixtures

Tests replay recorded RPC responses so results are reproducible without
network access. `fixtures/synthetic_mainnet.json` and
`fixtures/liquidity_synthetic.json` are offline-generated fixtures with
invented values (see their `note` fields) used by the test suite;
regenerate them with `python3 fixtures/make_synthetic_fixture.py` and
`python3 fixtures/make_synthetic_liquidity_fixture.py`. Recorded
mainnet fixtures are produced with `--record` and carry the block
number they were taken at: `fixtures/mainnet_sample.json` (readiness)
and `fixtures/liquidity_mainnet.json` (liquidity, block 26549646) are
real recorded chain responses.

## Roadmap

- M2: rETH liquidity snapshot (HTML + CSV/JSON), completed report
  explanations, and the recorded mainnet liquidity sample — built,
  tested, and recorded pre-award.
- M3: Bahasa Indonesia operator & rETH guide, v1.0.

## Documentation

- [Panduan operator (Bahasa Indonesia)](docs/panduan-operator-id.md) —
  full operator guide: installation, both commands with verified
  examples, how to read every finding, offline fixture reproduction,
  troubleshooting, Saturn context, glossary, and FAQ.

## Sources

Contract names, function signatures and struct layouts follow the
official interfaces in
[rocket-pool/rocketpool](https://github.com/rocket-pool/rocketpool)
(`contracts/interface/…`). RocketStorage addresses follow the official
docs, [Contracts & Integrations](https://docs.rocketpool.net/).
Protocol documentation: https://docs.rocketpool.net/

## License

MIT — see [LICENSE](LICENSE).
