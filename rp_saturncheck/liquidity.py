"""rETH liquidity snapshot: dated, read-only protocol conditions report.

Reads the deposit pool, rETH token, deposit settings and network
balances contracts at one pinned block number, so the snapshot can be
reproduced and checked against any block explorer. Function signatures
are taken from the official interfaces in
github.com/rocket-pool/rocketpool (contracts/interface/...):

- RocketDepositPoolInterface.sol           balances, excess, queues,
                                           maximum deposit amount
- RocketDAOProtocolSettingsDeposit         deposit enabled, minimum,
                                           pool-size cap, deposit fee
- RocketTokenRETHInterface.sol             exchange rate, collateral,
                                           ETH/rETH value conversions
- RocketNetworkBalancesInterface.sol       total ETH / rETH supply,
                                           balances block, utilisation

The snapshot reports conditions only. It never mints, redeems, or
recommends a trade.
"""

import csv
import html
import io
from datetime import datetime, timezone

from .abi import decode_values, encode_call
from .resolver import Resolver

WEI = 10 ** 18

LIQUIDITY_CONTRACTS = [
    "rocketDepositPool",
    "rocketTokenRETH",
    "rocketDAOProtocolSettingsDeposit",
    "rocketNetworkBalances",
]

DOCS = {
    "deposit_pool": "https://docs.rocketpool.net/guides/staking/overview",
    "reth": "https://docs.rocketpool.net/guides/staking/reth",
    "contracts": "https://docs.rocketpool.net/resources/contracts",
}


def _call(rpc, to, signature, arg_types, args, out_types, block):
    data = encode_call(signature, arg_types, args)
    raw = rpc.eth_call(to, data, block)
    values = decode_values(out_types, raw)
    return values[0] if len(values) == 1 else values


def _eth(wei: int) -> str:
    return f"{wei / WEI:.6f}"


def build_snapshot(rpc, network: str, block: int = None) -> dict:
    if block is None:
        block = rpc.block_number()
    resolver = Resolver(rpc, network, block)
    contracts = resolver.resolve_all(LIQUIDITY_CONTRACTS)

    def call(contract, signature, arg_types, args, out_types):
        return _call(rpc, contracts[contract], signature, arg_types, args,
                     out_types, block)

    deposit_pool = {
        "balance_wei": call("rocketDepositPool", "getBalance()",
                            [], [], ["uint256"]),
        "node_balance_wei": call("rocketDepositPool", "getNodeBalance()",
                                 [], [], ["uint256"]),
        # getUserBalance returns int256 in the official interface: it is
        # getBalance() - getNodeBalance() and goes negative when node
        # operators have bonded more ETH into the queue than users have
        # deposited. Decoding it as uint256 wraps to ~2**256.
        "user_balance_wei": call("rocketDepositPool", "getUserBalance()",
                                 [], [], ["int256"]),
        "excess_balance_wei": call("rocketDepositPool", "getExcessBalance()",
                                   [], [], ["uint256"]),
        "maximum_deposit_amount_wei": call(
            "rocketDepositPool", "getMaximumDepositAmount()",
            [], [], ["uint256"]),
        "express_queue_length": call(
            "rocketDepositPool", "getExpressQueueLength()",
            [], [], ["uint256"]),
        "standard_queue_length": call(
            "rocketDepositPool", "getStandardQueueLength()",
            [], [], ["uint256"]),
    }
    settings = {
        "deposit_enabled": call(
            "rocketDAOProtocolSettingsDeposit", "getDepositEnabled()",
            [], [], ["bool"]),
        "minimum_deposit_wei": call(
            "rocketDAOProtocolSettingsDeposit", "getMinimumDeposit()",
            [], [], ["uint256"]),
        "maximum_deposit_pool_size_wei": call(
            "rocketDAOProtocolSettingsDeposit", "getMaximumDepositPoolSize()",
            [], [], ["uint256"]),
        "deposit_fee_wei": call(
            "rocketDAOProtocolSettingsDeposit", "getDepositFee()",
            [], [], ["uint256"]),
    }
    reth = {
        "exchange_rate_wei": call("rocketTokenRETH", "getExchangeRate()",
                                  [], [], ["uint256"]),
        "total_collateral_wei": call("rocketTokenRETH", "getTotalCollateral()",
                                     [], [], ["uint256"]),
        "collateral_rate_wei": call("rocketTokenRETH", "getCollateralRate()",
                                    [], [], ["uint256"]),
        "total_supply_wei": call("rocketTokenRETH", "totalSupply()",
                                 [], [], ["uint256"]),
        "eth_value_of_1_reth_wei": call(
            "rocketTokenRETH", "getEthValue(uint256)",
            ["uint256"], [WEI], ["uint256"]),
        "reth_value_of_1_eth_wei": call(
            "rocketTokenRETH", "getRethValue(uint256)",
            ["uint256"], [WEI], ["uint256"]),
        "contract_eth_balance_wei": rpc.get_balance(
            contracts["rocketTokenRETH"], block),
    }
    network_balances = {
        "total_eth_balance_wei": call(
            "rocketNetworkBalances", "getTotalETHBalance()",
            [], [], ["uint256"]),
        "total_reth_supply_wei": call(
            "rocketNetworkBalances", "getTotalRETHSupply()",
            [], [], ["uint256"]),
        "balances_block": call(
            "rocketNetworkBalances", "getBalancesBlock()",
            [], [], ["uint256"]),
        "balances_timestamp": call(
            "rocketNetworkBalances", "getBalancesTimestamp()",
            [], [], ["uint256"]),
        "eth_utilisation_rate_wei": call(
            "rocketNetworkBalances", "getETHUtilizationRate()",
            [], [], ["uint256"]),
    }

    collateral = reth["total_collateral_wei"]
    max_redeemable_reth = call(
        "rocketTokenRETH", "getRethValue(uint256)",
        ["uint256"], [collateral], ["uint256"]) if collateral > 0 else 0
    derived = {
        "redemption_capacity_eth_wei": collateral,
        "max_redeemable_reth_wei": max_redeemable_reth,
        # Headroom is the protocol's own maximum single deposit
        # (pool-size cap minus the signed user balance), read directly
        # from getMaximumDepositAmount() rather than recomputed.
        "deposit_pool_headroom_wei":
            deposit_pool["maximum_deposit_amount_wei"],
        "collateral_share_of_supply_pct": (
            f"{100 * collateral / reth['total_supply_wei']:.4f}"
            if reth["total_supply_wei"] > 0 else "0.0000"),
    }

    snapshot = {
        "tool": "rp-saturncheck",
        "report": "reth-liquidity-snapshot",
        "version": "0.1.0",
        "network": network,
        "block": block,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "contracts": contracts,
        "deposit_pool": deposit_pool,
        "deposit_settings": settings,
        "reth": reth,
        "network_balances": network_balances,
        "derived": derived,
        "explanations": _explanations(),
    }
    snapshot["findings"] = _findings(snapshot)
    return snapshot


def _explanations() -> dict:
    return {
        "deposit_pool_balance": (
            "ETH currently held by the deposit pool, waiting to be "
            "assigned to validators or available as excess collateral. "
            f"Docs: {DOCS['deposit_pool']}"),
        "excess_balance": (
            "Deposit-pool ETH above what the validator queues can absorb. "
            "This excess can move to the rETH contract to collateralise "
            "redemptions (burns)."),
        "user_balance": (
            "Signed user-side pool balance (pool balance minus node bond "
            "ETH in the queue). It is negative when queued node bonds "
            "exceed user deposits — a sign of strong validator demand "
            "for capital, not an accounting error."),
        "total_collateral": (
            "ETH immediately available for rETH redemptions: the rETH "
            "contract balance plus deposit-pool excess. A burn larger "
            "than this cannot settle at the protocol rate right now."),
        "exchange_rate": (
            "ETH value of 1 rETH at the protocol rate. rETH is "
            "non-rebasing, so staking rewards accrue through this rate "
            f"rising over time. Docs: {DOCS['reth']}"),
        "queues": (
            "Validators waiting for user capital: the express queue is "
            "served first, then the standard queue. Long queues mean "
            "new deposits are assigned quickly; empty queues mean "
            "deposits wait in the pool."),
        "utilisation": (
            "Share of protocol ETH actively staked, as reported by the "
            "network balances contract at its last balances update."),
    }


def _findings(snapshot: dict) -> list:
    findings = []
    pool = snapshot["deposit_pool"]
    settings = snapshot["deposit_settings"]
    reth = snapshot["reth"]
    derived = snapshot["derived"]

    if not settings["deposit_enabled"]:
        findings.append({
            "level": "attention",
            "text": "Deposits are currently disabled by protocol settings; "
                    "new rETH cannot be minted until they re-open.",
        })
    else:
        findings.append({
            "level": "info",
            "text": "Deposits are enabled: minting rETH at the protocol "
                    f"rate is open (minimum {_eth(settings['minimum_deposit_wei'])} ETH, "
                    f"maximum single deposit {_eth(pool['maximum_deposit_amount_wei'])} ETH).",
        })

    collateral = reth["total_collateral_wei"]
    if collateral < WEI // 100:  # < 0.01 ETH counts as effectively zero
        findings.append({
            "level": "attention",
            "text": f"Redemption collateral is effectively zero "
                    f"({collateral} wei) at this block: rETH "
                    "cannot be burned at the protocol rate right now, so "
                    "exits depend on secondary-market liquidity until "
                    "collateral refills.",
        })
    else:
        findings.append({
            "level": "info",
            "text": f"Redemption collateral is {_eth(collateral)} ETH, enough "
                    f"to burn up to {_eth(derived['max_redeemable_reth_wei'])} rETH "
                    "at the protocol rate at this block.",
        })

    queues = pool["express_queue_length"] + pool["standard_queue_length"]
    if queues == 0:
        findings.append({
            "level": "info",
            "text": "Both validator queues are empty: new deposits wait "
                    "in the pool until a validator requests capital.",
        })
    else:
        findings.append({
            "level": "info",
            "text": f"{queues} validator(s) are queued for user capital "
                    f"(express {pool['express_queue_length']}, standard "
                    f"{pool['standard_queue_length']}); new deposits are "
                    "assigned against this demand.",
        })

    if pool["user_balance_wei"] < 0:
        findings.append({
            "level": "info",
            "text": f"User balance is negative "
                    f"({_eth(pool['user_balance_wei'])} ETH): node operators "
                    "have bonded more ETH into the validator queue than "
                    "users have deposited, so new deposits are assigned "
                    "against queued demand immediately.",
        })

    if derived["deposit_pool_headroom_wei"] == 0 and settings["deposit_enabled"]:
        findings.append({
            "level": "attention",
            "text": "The deposit pool is at its configured size cap; "
                    "deposits may be limited until assignments drain it.",
        })
    return findings


def _rows(snapshot: dict):
    pool = snapshot["deposit_pool"]
    settings = snapshot["deposit_settings"]
    reth = snapshot["reth"]
    balances = snapshot["network_balances"]
    derived = snapshot["derived"]
    return [
        ("block", str(snapshot["block"]), ""),
        ("deposit_pool_balance", str(pool["balance_wei"]), _eth(pool["balance_wei"])),
        ("deposit_pool_node_balance", str(pool["node_balance_wei"]), _eth(pool["node_balance_wei"])),
        ("deposit_pool_user_balance", str(pool["user_balance_wei"]), _eth(pool["user_balance_wei"])),
        ("deposit_pool_excess_balance", str(pool["excess_balance_wei"]), _eth(pool["excess_balance_wei"])),
        ("maximum_deposit_amount", str(pool["maximum_deposit_amount_wei"]), _eth(pool["maximum_deposit_amount_wei"])),
        ("express_queue_length", str(pool["express_queue_length"]), ""),
        ("standard_queue_length", str(pool["standard_queue_length"]), ""),
        ("deposit_enabled", str(settings["deposit_enabled"]).lower(), ""),
        ("minimum_deposit", str(settings["minimum_deposit_wei"]), _eth(settings["minimum_deposit_wei"])),
        ("maximum_deposit_pool_size", str(settings["maximum_deposit_pool_size_wei"]), _eth(settings["maximum_deposit_pool_size_wei"])),
        ("deposit_fee", str(settings["deposit_fee_wei"]), _eth(settings["deposit_fee_wei"])),
        ("reth_exchange_rate", str(reth["exchange_rate_wei"]), _eth(reth["exchange_rate_wei"])),
        ("reth_total_collateral", str(reth["total_collateral_wei"]), _eth(reth["total_collateral_wei"])),
        ("reth_collateral_rate", str(reth["collateral_rate_wei"]), _eth(reth["collateral_rate_wei"])),
        ("reth_total_supply", str(reth["total_supply_wei"]), _eth(reth["total_supply_wei"])),
        ("eth_value_of_1_reth", str(reth["eth_value_of_1_reth_wei"]), _eth(reth["eth_value_of_1_reth_wei"])),
        ("reth_value_of_1_eth", str(reth["reth_value_of_1_eth_wei"]), _eth(reth["reth_value_of_1_eth_wei"])),
        ("reth_contract_eth_balance", str(reth["contract_eth_balance_wei"]), _eth(reth["contract_eth_balance_wei"])),
        ("network_total_eth_balance", str(balances["total_eth_balance_wei"]), _eth(balances["total_eth_balance_wei"])),
        ("network_total_reth_supply", str(balances["total_reth_supply_wei"]), _eth(balances["total_reth_supply_wei"])),
        ("network_balances_block", str(balances["balances_block"]), ""),
        ("network_balances_timestamp", str(balances["balances_timestamp"]), ""),
        ("eth_utilisation_rate", str(balances["eth_utilisation_rate_wei"]), _eth(balances["eth_utilisation_rate_wei"])),
        ("redemption_capacity_eth", str(derived["redemption_capacity_eth_wei"]), _eth(derived["redemption_capacity_eth_wei"])),
        ("max_redeemable_reth", str(derived["max_redeemable_reth_wei"]), _eth(derived["max_redeemable_reth_wei"])),
        ("deposit_pool_headroom", str(derived["deposit_pool_headroom_wei"]), _eth(derived["deposit_pool_headroom_wei"])),
        ("collateral_share_of_supply_pct", derived["collateral_share_of_supply_pct"], ""),
    ]


def render_csv(snapshot: dict) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["metric", "value_wei_or_raw", "value_eth"])
    writer.writerows(_rows(snapshot))
    return buffer.getvalue()


def render_markdown(snapshot: dict) -> str:
    pool = snapshot["deposit_pool"]
    reth = snapshot["reth"]
    derived = snapshot["derived"]
    lines = [
        "# rETH liquidity snapshot",
        "",
        f"- Network: {snapshot['network']} · Block: {snapshot['block']} · "
        f"Generated: {snapshot['generated_at']}",
        f"- Exchange rate: 1 rETH = {_eth(reth['exchange_rate_wei'])} ETH",
        f"- Deposit pool: {_eth(pool['balance_wei'])} ETH "
        f"(excess {_eth(pool['excess_balance_wei'])} ETH, headroom "
        f"{_eth(derived['deposit_pool_headroom_wei'])} ETH)",
        f"- Redemption collateral: {_eth(reth['total_collateral_wei'])} ETH "
        f"(burn capacity {_eth(derived['max_redeemable_reth_wei'])} rETH)",
        f"- Queues: express {pool['express_queue_length']} · "
        f"standard {pool['standard_queue_length']}",
        "",
        "## Findings",
        "",
    ]
    for finding in snapshot["findings"]:
        lines.append(f"- [{finding['level']}] {finding['text']}")
    lines += ["", "## What these numbers mean", ""]
    for key, text in snapshot["explanations"].items():
        lines.append(f"- **{key}**: {text}")
    lines += [
        "",
        "This snapshot reports dated on-chain conditions only. It does "
        "not mint, redeem, or recommend a trade.",
        "",
    ]
    return "\n".join(lines)


def render_html(snapshot: dict) -> str:
    rows = "\n".join(
        f"<tr><td>{html.escape(metric)}</td><td>{html.escape(raw)}</td>"
        f"<td>{html.escape(eth)}</td></tr>"
        for metric, raw, eth in _rows(snapshot))
    findings = "\n".join(
        f"<li>[{html.escape(f['level'])}] {html.escape(f['text'])}</li>"
        for f in snapshot["findings"])
    explanations = "\n".join(
        f"<dt>{html.escape(key)}</dt><dd>{html.escape(text)}</dd>"
        for key, text in snapshot["explanations"].items())
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>rETH liquidity snapshot — block {snapshot['block']}</title>
<style>
body {{ font-family: system-ui, sans-serif; margin: 2rem auto; max-width: 52rem; padding: 0 1rem; }}
table {{ border-collapse: collapse; width: 100%; }}
td, th {{ border: 1px solid #ccc; padding: 0.3rem 0.5rem; text-align: left; font-size: 0.9rem; }}
</style>
</head>
<body>
<h1>rETH liquidity snapshot</h1>
<p>Network: {html.escape(snapshot['network'])} · Block: {snapshot['block']} ·
Generated: {html.escape(snapshot['generated_at'])}</p>
<h2>Findings</h2>
<ul>
{findings}
</ul>
<h2>Metrics</h2>
<table>
<tr><th>Metric</th><th>Value (wei/raw)</th><th>Value (ETH)</th></tr>
{rows}
</table>
<h2>What these numbers mean</h2>
<dl>
{explanations}
</dl>
<p>This snapshot reports dated on-chain conditions only. It does not mint,
redeem, or recommend a trade.</p>
</body>
</html>
"""
