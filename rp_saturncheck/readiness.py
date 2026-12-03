"""Node readiness report: read-only protocol reads + plain-language findings.

Every value is read at one pinned block number so the report can be
reproduced and checked against any block explorer. Function signatures
are taken from the official interfaces in
github.com/rocket-pool/rocketpool (contracts/interface/...):

- RocketNodeManagerInterface.sol      registration, smoothing pool,
                                       express tickets, megapool address
- RocketMinipoolManagerInterface.sol  per-node minipool counts/lists
- RocketMinipoolInterface.sol         per-minipool status and balances
- RocketMegapoolDelegateInterface.sol megapool validators, bond, debt
- RocketMegapoolProxyInterface.sol    delegate expiry
- RocketNodeStakingInterface.sol      RPL stake, bonded/borrowed ETH
- RocketNodeDepositInterface.sol      bond requirement, deposit credit
- RocketDepositPoolInterface.sol      queue lengths, excess balance
- RocketTokenRETHInterface.sol        exchange rate, collateral

ValidatorInfo field order follows RocketMegapoolStorageLayout.sol.
MinipoolStatus follows contracts/types/MinipoolStatus.sol.
"""

from datetime import datetime, timezone

from .abi import decode_values, encode_call
from .resolver import Resolver

WEI = 10 ** 18
MAX_MINIPOOLS = 64
MAX_VALIDATORS = 128

MINIPOOL_STATUS = ["Initialised", "Prelaunch", "Staking", "Withdrawable", "Dissolved"]

VALIDATOR_INFO_TYPE = (
    "(uint32,uint32,uint32,uint32,bool,bool,bool,bool,bool,bool,bool,bool,"
    "uint64,uint64)"
)
VALIDATOR_INFO_FIELDS = [
    "lastAssignmentTime", "lastRequestedValue", "lastRequestedBond",
    "depositValue", "staked", "exited", "inQueue", "inPrestake",
    "expressUsed", "dissolved", "exiting", "locked",
    "exitBalance", "lockedTime",
]


def _call(rpc, to, signature, arg_types, args, out_types, block):
    data = encode_call(signature, arg_types, args)
    raw = rpc.eth_call(to, data, block)
    values = decode_values(out_types, raw)
    return values[0] if len(values) == 1 else values


def _eth(wei: int) -> str:
    return f"{wei / WEI:.6f}"


def build_report(rpc, network: str, node_address: str, block: int = None) -> dict:
    if block is None:
        block = rpc.block_number()
    node = node_address.lower()
    resolver = Resolver(rpc, network, block)
    contracts = resolver.resolve_all()

    def call(contract, signature, arg_types, args, out_types):
        return _call(rpc, contracts[contract], signature, arg_types, args,
                     out_types, block)

    exists = call("rocketNodeManager", "getNodeExists(address)",
                  ["address"], [node], ["bool"])
    report = {
        "tool": "rp-saturncheck",
        "version": "0.1.0",
        "network": network,
        "block": block,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "node": node,
        "registered": exists,
        "contracts": contracts,
        "findings": [],
    }
    if not exists:
        report["findings"].append({
            "level": "critical",
            "text": "Address is not a registered Rocket Pool node on this network.",
        })
        return report

    report["registration"] = {
        "registration_time": call(
            "rocketNodeManager", "getNodeRegistrationTime(address)",
            ["address"], [node], ["uint256"]),
        "timezone": call(
            "rocketNodeManager", "getNodeTimezoneLocation(address)",
            ["address"], [node], ["string"]),
        "withdrawal_address": call(
            "rocketNodeManager", "getNodeWithdrawalAddress(address)",
            ["address"], [node], ["address"]),
        "average_node_fee_wei": call(
            "rocketNodeManager", "getAverageNodeFee(address)",
            ["address"], [node], ["uint256"]),
        "smoothing_pool_opted_in": call(
            "rocketNodeManager", "getSmoothingPoolRegistrationState(address)",
            ["address"], [node], ["bool"]),
        "unclaimed_rewards_wei": call(
            "rocketNodeManager", "getUnclaimedRewards(address)",
            ["address"], [node], ["uint256"]),
    }
    report["express_queue"] = {
        "tickets": call(
            "rocketNodeManager", "getExpressTicketCount(address)",
            ["address"], [node], ["uint256"]),
        "tickets_provisioned": call(
            "rocketNodeManager", "getExpressTicketsProvisioned(address)",
            ["address"], [node], ["bool"]),
    }
    report["staking"] = {
        "rpl_staked_wei": call(
            "rocketNodeStaking", "getNodeStakedRPL(address)",
            ["address"], [node], ["uint256"]),
        "rpl_megapool_staked_wei": call(
            "rocketNodeStaking", "getNodeMegapoolStakedRPL(address)",
            ["address"], [node], ["uint256"]),
        "rpl_legacy_staked_wei": call(
            "rocketNodeStaking", "getNodeLegacyStakedRPL(address)",
            ["address"], [node], ["uint256"]),
        "rpl_unstaking_wei": call(
            "rocketNodeStaking", "getNodeUnstakingRPL(address)",
            ["address"], [node], ["uint256"]),
        "rpl_locked_wei": call(
            "rocketNodeStaking", "getNodeLockedRPL(address)",
            ["address"], [node], ["uint256"]),
        "eth_bonded_wei": call(
            "rocketNodeStaking", "getNodeETHBonded(address)",
            ["address"], [node], ["uint256"]),
        "eth_megapool_bonded_wei": call(
            "rocketNodeStaking", "getNodeMegapoolETHBonded(address)",
            ["address"], [node], ["uint256"]),
        "eth_minipool_bonded_wei": call(
            "rocketNodeStaking", "getNodeMinipoolETHBonded(address)",
            ["address"], [node], ["uint256"]),
        "eth_borrowed_wei": call(
            "rocketNodeStaking", "getNodeETHBorrowed(address)",
            ["address"], [node], ["uint256"]),
        "collateralisation_ratio_wei": call(
            "rocketNodeStaking", "getNodeETHCollateralisationRatio(address)",
            ["address"], [node], ["uint256"]),
        "minimum_legacy_rpl_stake_wei": call(
            "rocketNodeStaking", "getNodeMinimumLegacyRPLStake(address)",
            ["address"], [node], ["uint256"]),
    }
    report["deposit"] = {
        "bond_requirement_1_validator_wei": call(
            "rocketNodeDeposit", "getBondRequirement(uint256)",
            ["uint256"], [1], ["uint256"]),
        "deposit_credit_wei": call(
            "rocketNodeDeposit", "getNodeDepositCredit(address)",
            ["address"], [node], ["uint256"]),
        "usable_credit_and_balance_wei": call(
            "rocketNodeDeposit", "getNodeUsableCreditAndBalance(address)",
            ["address"], [node], ["uint256"]),
    }

    total_minipools = call(
        "rocketMinipoolManager", "getNodeMinipoolCount(address)",
        ["address"], [node], ["uint256"])
    minipools = []
    for index in range(min(total_minipools, MAX_MINIPOOLS)):
        address = call(
            "rocketMinipoolManager", "getNodeMinipoolAt(address,uint256)",
            ["address", "uint256"], [node, index], ["address"])

        def mp(signature, out_types):
            return _call(rpc, address, signature, [], [], out_types, block)

        status = mp("getStatus()", ["uint8"])
        minipools.append({
            "address": address,
            "status": MINIPOOL_STATUS[status] if status < len(MINIPOOL_STATUS)
                      else f"unknown({status})",
            "finalised": mp("getFinalised()", ["bool"]),
            "node_deposit_wei": mp("getNodeDepositBalance()", ["uint256"]),
            "user_deposit_wei": mp("getUserDepositBalance()", ["uint256"]),
            "node_fee_wei": mp("getNodeFee()", ["uint256"]),
            "vacant": mp("getVacant()", ["bool"]),
            "can_stake": mp("canStake()", ["bool"]),
        })
    report["minipools"] = {
        "total": total_minipools,
        "active": call(
            "rocketMinipoolManager", "getNodeActiveMinipoolCount(address)",
            ["address"], [node], ["uint256"]),
        "staking": call(
            "rocketMinipoolManager", "getNodeStakingMinipoolCount(address)",
            ["address"], [node], ["uint256"]),
        "finalised": call(
            "rocketMinipoolManager", "getNodeFinalisedMinipoolCount(address)",
            ["address"], [node], ["uint256"]),
        "listed": minipools,
        "truncated": total_minipools > MAX_MINIPOOLS,
    }

    megapool_address = call(
        "rocketNodeManager", "getMegapoolAddress(address)",
        ["address"], [node], ["address"])
    if int(megapool_address, 16) == 0:
        report["megapool"] = {"deployed": False}
    else:
        def mg(signature, arg_types, args, out_types):
            return _call(rpc, megapool_address, signature, arg_types, args,
                         out_types, block)

        validator_count = mg("getValidatorCount()", [], [], ["uint32"])
        validators = []
        for validator_id in range(min(validator_count, MAX_VALIDATORS)):
            info = mg("getValidatorInfo(uint32)", ["uint32"], [validator_id],
                      [VALIDATOR_INFO_TYPE])
            record = dict(zip(VALIDATOR_INFO_FIELDS, info))
            record["validator_id"] = validator_id
            record["pubkey"] = "0x" + mg(
                "getValidatorPubkey(uint32)", ["uint32"], [validator_id],
                ["bytes"]).hex()
            validators.append(record)
        report["megapool"] = {
            "deployed": True,
            "address": megapool_address,
            "validator_count": validator_count,
            "active_validators": mg("getActiveValidatorCount()", [], [], ["uint32"]),
            "exiting_validators": mg("getExitingValidatorCount()", [], [], ["uint32"]),
            "locked_validators": mg("getLockedValidatorCount()", [], [], ["uint32"]),
            "node_bond_wei": mg("getNodeBond()", [], [], ["uint256"]),
            "user_capital_wei": mg("getUserCapital()", [], [], ["uint256"]),
            "node_queued_bond_wei": mg("getNodeQueuedBond()", [], [], ["uint256"]),
            "user_queued_capital_wei": mg("getUserQueuedCapital()", [], [], ["uint256"]),
            "debt_wei": mg("getDebt()", [], [], ["uint256"]),
            "refund_value_wei": mg("getRefundValue()", [], [], ["uint256"]),
            "pending_rewards_wei": mg("getPendingRewards()", [], [], ["uint256"]),
            "new_validator_bond_requirement_wei": mg(
                "getNewValidatorBondRequirement()", [], [], ["uint256"]),
            "delegate_expired": mg("getDelegateExpired()", [], [], ["bool"]),
            "validators": validators,
            "validators_truncated": validator_count > MAX_VALIDATORS,
        }

    report["protocol_context"] = {
        "deposit_pool_excess_balance_wei": call(
            "rocketDepositPool", "getExcessBalance()", [], [], ["uint256"]),
        "express_queue_length": call(
            "rocketDepositPool", "getExpressQueueLength()", [], [], ["uint256"]),
        "standard_queue_length": call(
            "rocketDepositPool", "getStandardQueueLength()", [], [], ["uint256"]),
        "reth_exchange_rate_wei": call(
            "rocketTokenRETH", "getExchangeRate()", [], [], ["uint256"]),
        "reth_total_collateral_wei": call(
            "rocketTokenRETH", "getTotalCollateral()", [], [], ["uint256"]),
        "reth_collateral_rate_wei": call(
            "rocketTokenRETH", "getCollateralRate()", [], [], ["uint256"]),
    }

    report["findings"] = _findings(report)
    return report


def _findings(report: dict) -> list:
    findings = []
    staking = report["staking"]
    minipools = report["minipools"]
    megapool = report["megapool"]

    if megapool.get("deployed") and megapool.get("delegate_expired"):
        findings.append({
            "level": "attention",
            "text": "Megapool delegate is expired; upgrade the delegate before "
                    "relying on megapool operations.",
        })
    if megapool.get("locked_validators", 0) > 0:
        findings.append({
            "level": "attention",
            "text": f"{megapool['locked_validators']} megapool validator(s) are "
                    "locked (exit challenged); review exit status promptly.",
        })
    if megapool.get("debt_wei", 0) > 0:
        findings.append({
            "level": "attention",
            "text": f"Megapool carries debt of {_eth(megapool['debt_wei'])} ETH; "
                    "rewards will service it before distribution.",
        })
    if (staking["eth_minipool_bonded_wei"] > 0
            and staking["rpl_legacy_staked_wei"]
            < staking["minimum_legacy_rpl_stake_wei"]):
        findings.append({
            "level": "attention",
            "text": "Legacy RPL stake is below the minimum for the bonded "
                    "minipool ETH; legacy rewards may be reduced.",
        })
    prelaunch = [m for m in minipools["listed"] if m["status"] == "Prelaunch"]
    if prelaunch:
        findings.append({
            "level": "info",
            "text": f"{len(prelaunch)} minipool(s) in Prelaunch are waiting "
                    "to be staked by the operator.",
        })
    dissolved = [m for m in minipools["listed"] if m["status"] == "Dissolved"]
    if dissolved:
        findings.append({
            "level": "info",
            "text": f"{len(dissolved)} minipool(s) are Dissolved; user ETH was "
                    "returned to the deposit pool.",
        })
    if minipools["total"] > 0 and not megapool.get("deployed"):
        findings.append({
            "level": "info",
            "text": "Node runs legacy minipools only; no megapool deployed yet. "
                    "New validators in the Saturn era use megapools (4 ETH bond).",
        })
    if (minipools["total"] > 0
            and report["express_queue"]["tickets"] == 0
            and report["express_queue"]["tickets_provisioned"]):
        findings.append({
            "level": "info",
            "text": "No express-queue tickets remain; new megapool validators "
                    "will use the standard queue.",
        })
    if report["registration"]["unclaimed_rewards_wei"] > 0:
        findings.append({
            "level": "info",
            "text": "Unclaimed rewards of "
                    f"{_eth(report['registration']['unclaimed_rewards_wei'])} ETH "
                    "are waiting in the node manager.",
        })
    if not findings:
        findings.append({
            "level": "ok",
            "text": "No readiness issues detected at this block.",
        })
    return findings


def render_markdown(report: dict) -> str:
    lines = [
        "# Rocket Pool node readiness report",
        "",
        f"- Node: `{report['node']}`",
        f"- Network: {report['network']}",
        f"- Block: {report['block']}",
        f"- Generated: {report['generated_at']}",
        f"- Registered: {'yes' if report['registered'] else 'no'}",
        "",
        "## Findings",
        "",
    ]
    for finding in report["findings"]:
        lines.append(f"- **{finding['level']}** — {finding['text']}")
    if not report["registered"]:
        lines += ["", "_Values are read-only eth_call results at the block above._"]
        return "\n".join(lines) + "\n"

    reg = report["registration"]
    staking = report["staking"]
    lines += [
        "",
        "## Registration",
        "",
        f"- Registered at (unix): {reg['registration_time']}",
        f"- Timezone: {reg['timezone']}",
        f"- Withdrawal address: `{reg['withdrawal_address']}`",
        f"- Average node fee: {reg['average_node_fee_wei'] / WEI:.4f} (fraction of rewards)",
        f"- Smoothing pool opted in: {'yes' if reg['smoothing_pool_opted_in'] else 'no'}",
        f"- Unclaimed rewards: {_eth(reg['unclaimed_rewards_wei'])} ETH",
        "",
        "## Bond, stake and queue",
        "",
        f"- ETH bonded: {_eth(staking['eth_bonded_wei'])} "
        f"(megapool {_eth(staking['eth_megapool_bonded_wei'])}, "
        f"minipool {_eth(staking['eth_minipool_bonded_wei'])})",
        f"- ETH borrowed: {_eth(staking['eth_borrowed_wei'])}",
        f"- RPL staked: {_eth(staking['rpl_staked_wei'])} "
        f"(megapool {_eth(staking['rpl_megapool_staked_wei'])}, "
        f"legacy {_eth(staking['rpl_legacy_staked_wei'])})",
        f"- RPL unstaking / locked: {_eth(staking['rpl_unstaking_wei'])} / "
        f"{_eth(staking['rpl_locked_wei'])}",
        f"- Collateralisation ratio: {staking['collateralisation_ratio_wei'] / WEI:.4f}",
        f"- Bond requirement (1 validator): "
        f"{_eth(report['deposit']['bond_requirement_1_validator_wei'])} ETH",
        f"- Deposit credit: {_eth(report['deposit']['deposit_credit_wei'])} ETH; "
        f"usable credit+balance: "
        f"{_eth(report['deposit']['usable_credit_and_balance_wei'])} ETH",
        f"- Express tickets: {report['express_queue']['tickets']} "
        f"(provisioned: {'yes' if report['express_queue']['tickets_provisioned'] else 'no'})",
        "",
        "## Minipools (legacy)",
        "",
        f"- Total {report['minipools']['total']} · active "
        f"{report['minipools']['active']} · staking "
        f"{report['minipools']['staking']} · finalised "
        f"{report['minipools']['finalised']}",
        "",
        "| Minipool | Status | Node bond (ETH) | User ETH | Finalised |",
        "|---|---|---:|---:|---|",
    ]
    for mp in report["minipools"]["listed"]:
        lines.append(
            f"| `{mp['address']}` | {mp['status']} | "
            f"{_eth(mp['node_deposit_wei'])} | {_eth(mp['user_deposit_wei'])} | "
            f"{'yes' if mp['finalised'] else 'no'} |")
    if report["minipools"]["truncated"]:
        lines.append(f"\n_List truncated at {MAX_MINIPOOLS} of "
                     f"{report['minipools']['total']} minipools._")

    lines += ["", "## Megapool (Saturn)", ""]
    megapool = report["megapool"]
    if not megapool.get("deployed"):
        lines.append("No megapool deployed for this node yet.")
    else:
        lines += [
            f"- Megapool: `{megapool['address']}`",
            f"- Validators: {megapool['validator_count']} total · "
            f"{megapool['active_validators']} active · "
            f"{megapool['exiting_validators']} exiting · "
            f"{megapool['locked_validators']} locked",
            f"- Node bond: {_eth(megapool['node_bond_wei'])} ETH · user capital: "
            f"{_eth(megapool['user_capital_wei'])} ETH",
            f"- Queued bond/capital: {_eth(megapool['node_queued_bond_wei'])} / "
            f"{_eth(megapool['user_queued_capital_wei'])} ETH",
            f"- Debt: {_eth(megapool['debt_wei'])} ETH · refund value: "
            f"{_eth(megapool['refund_value_wei'])} ETH · pending rewards: "
            f"{_eth(megapool['pending_rewards_wei'])} ETH",
            f"- New validator bond requirement: "
            f"{_eth(megapool['new_validator_bond_requirement_wei'])} ETH",
            f"- Delegate expired: {'yes' if megapool['delegate_expired'] else 'no'}",
            "",
            "| ID | Pubkey | Staked | In queue | Exiting | Locked | Dissolved |",
            "|---:|---|---|---|---|---|---|",
        ]
        for v in megapool["validators"]:
            lines.append(
                f"| {v['validator_id']} | `{v['pubkey'][:18]}…` | "
                f"{'yes' if v['staked'] else 'no'} | "
                f"{'yes' if v['inQueue'] else 'no'} | "
                f"{'yes' if v['exiting'] else 'no'} | "
                f"{'yes' if v['locked'] else 'no'} | "
                f"{'yes' if v['dissolved'] else 'no'} |")

    ctx = report["protocol_context"]
    lines += [
        "",
        "## Protocol context",
        "",
        f"- Deposit pool excess balance: {_eth(ctx['deposit_pool_excess_balance_wei'])} ETH",
        f"- Queue lengths: express {ctx['express_queue_length']} · "
        f"standard {ctx['standard_queue_length']}",
        f"- rETH exchange rate: {ctx['reth_exchange_rate_wei'] / WEI:.6f} ETH per rETH",
        f"- rETH total collateral: {_eth(ctx['reth_total_collateral_wei'])} ETH · "
        f"collateral rate: {ctx['reth_collateral_rate_wei'] / WEI:.4f}",
        "",
        "## What these numbers mean",
        "",
        "- **Bond and borrowed ETH**: the operator's own ETH locked per "
        "validator (4 ETH per megapool validator in the Saturn era, "
        "8/16 ETH for legacy minipools) and the user ETH matched "
        "against it. Docs: https://docs.rocketpool.net/guides/node",
        "- **RPL stake**: RPL collateral backing the bonded ETH; the "
        "collateralisation ratio compares RPL value to borrowed ETH "
        "and gates legacy reward share. Docs: "
        "https://docs.rocketpool.net/guides/node/rewards",
        "- **Express tickets**: one-time priority passes that let new "
        "megapool validators skip the standard capital queue. Docs: "
        "https://docs.rocketpool.net/guides/node/megapools",
        "- **Megapool debt and locked validators**: debt is repaid from "
        "rewards before distribution; a locked validator had its exit "
        "challenged and needs operator attention. Docs: "
        "https://docs.rocketpool.net/guides/node/megapools",
        "- **Deposit credit**: ETH the node can reuse for new validators "
        "without a fresh deposit. Docs: "
        "https://docs.rocketpool.net/guides/node",
        "- **Protocol context**: deposit-pool excess and queue lengths "
        "show whether new capital is waiting for validators or "
        "validators are waiting for capital; the rETH exchange rate "
        "is the ETH value of 1 rETH. Docs: "
        "https://docs.rocketpool.net/guides/staking/reth",
        "",
        "## Contracts resolved via RocketStorage",
        "",
    ]
    for name, address in sorted(report["contracts"].items()):
        lines.append(f"- {name}: `{address}`")
    lines += [
        "",
        "_Read-only report: every value is an eth_call result at the block "
        "above. Re-run with `--block` to reproduce. Official docs: "
        "https://docs.rocketpool.net/_",
    ]
    return "\n".join(lines) + "\n"
