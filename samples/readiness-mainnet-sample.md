# Rocket Pool node readiness report

- Node: `0x732383f65284c683d8707d74589a8cb0d7bfa1ef`
- Network: mainnet
- Block: 26545178
- Generated: 2026-12-03T05:33:36.969190+00:00
- Registered: yes

## Findings

- **ok** — No readiness issues detected at this block.

## Registration

- Registered at (unix): 1796110415
- Timezone: Etc/UTC
- Withdrawal address: `0x732383f65284c683d8707d74589a8cb0d7bfa1ef`
- Average node fee: 0.0000 (fraction of rewards)
- Smoothing pool opted in: yes
- Unclaimed rewards: 0.000000 ETH

## Bond, stake and queue

- ETH bonded: 8.000000 (megapool 8.000000, minipool 0.000000)
- ETH borrowed: 56.000000
- RPL staked: 0.000000 (megapool 0.000000, legacy 0.000000)
- RPL unstaking / locked: 0.000000 / 0.000000
- Collateralisation ratio: 2.0000
- Bond requirement (1 validator): 4.000000 ETH
- Deposit credit: 0.000000 ETH; usable credit+balance: 0.000000 ETH
- Express tickets: 0 (provisioned: yes)

## Minipools (legacy)

- Total 0 · active 0 · staking 0 · finalised 0

| Minipool | Status | Node bond (ETH) | User ETH | Finalised |
|---|---|---:|---:|---|

## Megapool (Saturn)

- Megapool: `0x9eb8caab0c0118d58d2e33ce9c1df6f5a2549e2e`
- Validators: 2 total · 2 active · 0 exiting · 0 locked
- Node bond: 0.000000 ETH · user capital: 0.000000 ETH
- Queued bond/capital: 8.000000 / 56.000000 ETH
- Debt: 0.000000 ETH · refund value: 0.000000 ETH · pending rewards: 0.000000 ETH
- New validator bond requirement: 4.000000 ETH
- Delegate expired: no

| ID | Pubkey | Staked | In queue | Exiting | Locked | Dissolved |
|---:|---|---|---|---|---|---|
| 0 | `0xa3802b997d3c0738…` | no | yes | no | no | no |
| 1 | `0x937968a68d6ef043…` | no | yes | no | no | no |

## Protocol context

- Deposit pool excess balance: 0.000000 ETH
- Queue lengths: express 220 · standard 458
- rETH exchange rate: 1.176812 ETH per rETH
- rETH total collateral: 0.000000 ETH · collateral rate: 0.0000

## What these numbers mean

- **Bond and borrowed ETH**: the operator's own ETH locked per validator (4 ETH per megapool validator in the Saturn era, 8/16 ETH for legacy minipools) and the user ETH matched against it. Docs: https://docs.rocketpool.net/guides/node
- **RPL stake**: RPL collateral backing the bonded ETH; the collateralisation ratio compares RPL value to borrowed ETH and gates legacy reward share. Docs: https://docs.rocketpool.net/guides/node/rewards
- **Express tickets**: one-time priority passes that let new megapool validators skip the standard capital queue. Docs: https://docs.rocketpool.net/guides/node/megapools
- **Megapool debt and locked validators**: debt is repaid from rewards before distribution; a locked validator had its exit challenged and needs operator attention. Docs: https://docs.rocketpool.net/guides/node/megapools
- **Deposit credit**: ETH the node can reuse for new validators without a fresh deposit. Docs: https://docs.rocketpool.net/guides/node
- **Protocol context**: deposit-pool excess and queue lengths show whether new capital is waiting for validators or validators are waiting for capital; the rETH exchange rate is the ETH value of 1 rETH. Docs: https://docs.rocketpool.net/guides/staking/reth

## Contracts resolved via RocketStorage

- rocketDepositPool: `0xce15294273cfb9d9b628f4d61636623decdf4fdc`
- rocketMegapoolManager: `0xf2ccd522ba5ffeda28fe0389963845d61f342034`
- rocketMinipoolManager: `0xe54b8c641fd96de5d6747f47c19964c6b824d62c`
- rocketNodeDeposit: `0x6b13698c306a297fee1383cdc2c65d63781d2d47`
- rocketNodeManager: `0xcf2d76a7499d3acb5a22ce83c027651e8d76e250`
- rocketNodeStaking: `0xedfc7dcae43ff954577a2875a9d805874490ee3e`
- rocketTokenRETH: `0xae78736cd615f374d3085123a210448e74fc6393`
- rocketTokenRPL: `0xd33526068d116ce69f19a9ee46f0bd304f21a51f`

_Read-only report: every value is an eth_call result at the block above. Re-run with `--block` to reproduce. Official docs: https://docs.rocketpool.net/_
