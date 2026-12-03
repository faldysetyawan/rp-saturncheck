# rETH liquidity snapshot

- Network: mainnet · Block: 26000000 · Generated: 2026-12-03T12:35:29.159917+00:00
- Exchange rate: 1 rETH = 1.200000 ETH
- Deposit pool: 500.000000 ETH (excess 50.000000 ETH, headroom 10000.000000 ETH)
- Redemption collateral: 120.000000 ETH (burn capacity 100.000000 rETH)
- Queues: express 3 · standard 7

## Findings

- [info] Deposits are enabled: minting rETH at the protocol rate is open (minimum 0.010000 ETH, maximum single deposit 10000.000000 ETH).
- [info] Redemption collateral is 120.000000 ETH, enough to burn up to 100.000000 rETH at the protocol rate at this block.
- [info] 10 validator(s) are queued for user capital (express 3, standard 7); new deposits are assigned against this demand.

## What these numbers mean

- **deposit_pool_balance**: ETH currently held by the deposit pool, waiting to be assigned to validators or available as excess collateral. Docs: https://docs.rocketpool.net/guides/staking/overview
- **excess_balance**: Deposit-pool ETH above what the validator queues can absorb. This excess can move to the rETH contract to collateralise redemptions (burns).
- **user_balance**: Signed user-side pool balance (pool balance minus node bond ETH in the queue). It is negative when queued node bonds exceed user deposits — a sign of strong validator demand for capital, not an accounting error.
- **total_collateral**: ETH immediately available for rETH redemptions: the rETH contract balance plus deposit-pool excess. A burn larger than this cannot settle at the protocol rate right now.
- **exchange_rate**: ETH value of 1 rETH at the protocol rate. rETH is non-rebasing, so staking rewards accrue through this rate rising over time. Docs: https://docs.rocketpool.net/guides/staking/reth
- **queues**: Validators waiting for user capital: the express queue is served first, then the standard queue. Long queues mean new deposits are assigned quickly; empty queues mean deposits wait in the pool.
- **utilisation**: Share of protocol ETH actively staked, as reported by the network balances contract at its last balances update.

This snapshot reports dated on-chain conditions only. It does not mint, redeem, or recommend a trade.
