# rETH liquidity snapshot

- Network: mainnet · Block: 26549646 · Generated: 2026-12-03T12:35:29.013981+00:00
- Exchange rate: 1 rETH = 1.176880 ETH
- Deposit pool: 0.336320 ETH (excess 0.000000 ETH, headroom 6021503.663680 ETH)
- Redemption collateral: 0.000000 ETH (burn capacity 0.000000 rETH)
- Queues: express 214 · standard 458

## Findings

- [info] Deposits are enabled: minting rETH at the protocol rate is open (minimum 0.010000 ETH, maximum single deposit 6021503.663680 ETH).
- [attention] Redemption collateral is effectively zero (10715351621 wei) at this block: rETH cannot be burned at the protocol rate right now, so exits depend on secondary-market liquidity until collateral refills.
- [info] 672 validator(s) are queued for user capital (express 214, standard 458); new deposits are assigned against this demand.
- [info] User balance is negative (-2687.663680 ETH): node operators have bonded more ETH into the validator queue than users have deposited, so new deposits are assigned against queued demand immediately.

## What these numbers mean

- **deposit_pool_balance**: ETH currently held by the deposit pool, waiting to be assigned to validators or available as excess collateral. Docs: https://docs.rocketpool.net/guides/staking/overview
- **excess_balance**: Deposit-pool ETH above what the validator queues can absorb. This excess can move to the rETH contract to collateralise redemptions (burns).
- **user_balance**: Signed user-side pool balance (pool balance minus node bond ETH in the queue). It is negative when queued node bonds exceed user deposits — a sign of strong validator demand for capital, not an accounting error.
- **total_collateral**: ETH immediately available for rETH redemptions: the rETH contract balance plus deposit-pool excess. A burn larger than this cannot settle at the protocol rate right now.
- **exchange_rate**: ETH value of 1 rETH at the protocol rate. rETH is non-rebasing, so staking rewards accrue through this rate rising over time. Docs: https://docs.rocketpool.net/guides/staking/reth
- **queues**: Validators waiting for user capital: the express queue is served first, then the standard queue. Long queues mean new deposits are assigned quickly; empty queues mean deposits wait in the pool.
- **utilisation**: Share of protocol ETH actively staked, as reported by the network balances contract at its last balances update.

This snapshot reports dated on-chain conditions only. It does not mint, redeem, or recommend a trade.
