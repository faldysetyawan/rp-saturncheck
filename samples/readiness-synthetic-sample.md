# Rocket Pool node readiness report

- Node: `0x1111111111111111111111111111111111111111`
- Network: mainnet
- Block: 26000000
- Generated: 2026-12-03T05:33:37.146599+00:00
- Registered: yes

## Findings

- **info** — 1 minipool(s) in Prelaunch are waiting to be staked by the operator.

## Registration

- Registered at (unix): 1704067200
- Timezone: Asia/Jakarta
- Withdrawal address: `0x5555555555555555555555555555555555555555`
- Average node fee: 0.1400 (fraction of rewards)
- Smoothing pool opted in: yes
- Unclaimed rewards: 0.000000 ETH

## Bond, stake and queue

- ETH bonded: 28.000000 (megapool 12.000000, minipool 16.000000)
- ETH borrowed: 132.000000
- RPL staked: 500.000000 (megapool 300.000000, legacy 200.000000)
- RPL unstaking / locked: 0.000000 / 0.000000
- Collateralisation ratio: 5.7143
- Bond requirement (1 validator): 4.000000 ETH
- Deposit credit: 1.000000 ETH; usable credit+balance: 5.000000 ETH
- Express tickets: 2 (provisioned: yes)

## Minipools (legacy)

- Total 2 · active 2 · staking 1 · finalised 0

| Minipool | Status | Node bond (ETH) | User ETH | Finalised |
|---|---|---:|---:|---|
| `0x2222222222222222222222222222222222222222` | Staking | 8.000000 | 24.000000 | no |
| `0x3333333333333333333333333333333333333333` | Prelaunch | 8.000000 | 24.000000 | no |

## Megapool (Saturn)

- Megapool: `0x4444444444444444444444444444444444444444`
- Validators: 3 total · 2 active · 0 exiting · 0 locked
- Node bond: 12.000000 ETH · user capital: 84.000000 ETH
- Queued bond/capital: 4.000000 / 28.000000 ETH
- Debt: 0.000000 ETH · refund value: 0.000000 ETH · pending rewards: 0.250000 ETH
- New validator bond requirement: 4.000000 ETH
- Delegate expired: no

| ID | Pubkey | Staked | In queue | Exiting | Locked | Dissolved |
|---:|---|---|---|---|---|---|
| 0 | `0x0101010101010101…` | yes | no | no | no | no |
| 1 | `0x0202020202020202…` | yes | no | no | no | no |
| 2 | `0x0303030303030303…` | no | yes | no | no | no |

## Protocol context

- Deposit pool excess balance: 1500.000000 ETH
- Queue lengths: express 12 · standard 340
- rETH exchange rate: 1.150000 ETH per rETH
- rETH total collateral: 400000.000000 ETH · collateral rate: 0.2500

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
