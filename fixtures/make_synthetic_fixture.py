"""Generate a SYNTHETIC fixture for offline tests.

The values below are invented but ABI-real: every response is encoded
with the package's own ABI encoder, so the full report pipeline
(resolver -> readers -> findings -> Markdown) is exercised offline.

This fixture is NOT chain data. Replace it with a recorded fixture
before publishing sample reports:

    python -m rp_saturncheck readiness <node> --record fixtures/mainnet_sample.json

Contract addresses match the live RocketStorage resolution observed on
mainnet at block 26544988 (2026-12-03); all other values are synthetic.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rp_saturncheck.abi import encode_call, encode_value  # noqa: E402
from rp_saturncheck.keccak import selector  # noqa: E402
from rp_saturncheck.readiness import build_report  # noqa: E402
from rp_saturncheck.resolver import contract_key  # noqa: E402
from rp_saturncheck.rpc import _fingerprint  # noqa: E402

BLOCK = 26000000
ETH = 10 ** 18
NODE = "0x1111111111111111111111111111111111111111"
STORAGE = "0x1d8f8f00cfa6758d7bE78336684788Fb0ee0Fa46"

CONTRACTS = {
    "rocketNodeManager": "0xcf2d76a7499d3acb5a22ce83c027651e8d76e250",
    "rocketMinipoolManager": "0xe54b8c641fd96de5d6747f47c19964c6b824d62c",
    "rocketMegapoolManager": "0xf2ccd522ba5ffeda28fe0389963845d61f342034",
    "rocketNodeStaking": "0xedfc7dcae43ff954577a2875a9d805874490ee3e",
    "rocketNodeDeposit": "0x6b13698c306a297fee1383cdc2c65d63781d2d47",
    "rocketDepositPool": "0xce15294273cfb9d9b628f4d61636623decdf4fdc",
    "rocketTokenRETH": "0xae78736cd615f374d3085123a210448e74fc6393",
    "rocketTokenRPL": "0xd33526068d116ce69f19a9ee46f0bd304f21a51f",
}
MINIPOOL_A = "0x2222222222222222222222222222222222222222"
MINIPOOL_B = "0x3333333333333333333333333333333333333333"
MEGAPOOL = "0x4444444444444444444444444444444444444444"
WITHDRAWAL = "0x5555555555555555555555555555555555555555"


def _ret(type_name, value):
    if type_name in ("string", "bytes") or type_name.endswith("[]"):
        return (32).to_bytes(32, "big") + encode_value(type_name, value)
    return encode_value(type_name, value)


def _validator_info(**overrides):
    fields = {
        "lastAssignmentTime": 1735689600, "lastRequestedValue": 32000,
        "lastRequestedBond": 4000, "depositValue": 32000000000,
        "staked": True, "exited": False, "inQueue": False,
        "inPrestake": False, "expressUsed": False, "dissolved": False,
        "exiting": False, "locked": False, "exitBalance": 0, "lockedTime": 0,
    }
    fields.update(overrides)
    order = ["lastAssignmentTime", "lastRequestedValue", "lastRequestedBond",
             "depositValue", "staked", "exited", "inQueue", "inPrestake",
             "expressUsed", "dissolved", "exiting", "locked",
             "exitBalance", "lockedTime"]
    types = ["uint32"] * 4 + ["bool"] * 8 + ["uint64"] * 2
    return b"".join(encode_value(t, fields[name]) for t, name in zip(types, order))


class ScriptedRpc:
    """Answers eth_call from a scripted state table; records every call."""

    def __init__(self):
        self.calls = {}
        self.handlers = {}
        self._register()

    def _on(self, to, signature, fn):
        self.handlers[(to.lower(), selector(signature))] = fn

    def _register(self):
        for name, address in CONTRACTS.items():
            key = contract_key(name)
            self.handlers[(STORAGE.lower(), selector("getAddress(bytes32)"))] = None
            self._storage = getattr(self, "_storage", {})
            self._storage[key] = address

        nm = CONTRACTS["rocketNodeManager"]
        self._on(nm, "getNodeExists(address)", lambda: _ret("bool", True))
        self._on(nm, "getNodeRegistrationTime(address)", lambda: _ret("uint256", 1704067200))
        self._on(nm, "getNodeTimezoneLocation(address)", lambda: _ret("string", "Asia/Jakarta"))
        self._on(nm, "getNodeWithdrawalAddress(address)", lambda: _ret("address", WITHDRAWAL))
        self._on(nm, "getAverageNodeFee(address)", lambda: _ret("uint256", 14 * 10 ** 16))
        self._on(nm, "getSmoothingPoolRegistrationState(address)", lambda: _ret("bool", True))
        self._on(nm, "getUnclaimedRewards(address)", lambda: _ret("uint256", 0))
        self._on(nm, "getExpressTicketCount(address)", lambda: _ret("uint256", 2))
        self._on(nm, "getExpressTicketsProvisioned(address)", lambda: _ret("bool", True))
        self._on(nm, "getMegapoolAddress(address)", lambda: _ret("address", MEGAPOOL))

        ns = CONTRACTS["rocketNodeStaking"]
        self._on(ns, "getNodeStakedRPL(address)", lambda: _ret("uint256", 500 * ETH))
        self._on(ns, "getNodeMegapoolStakedRPL(address)", lambda: _ret("uint256", 300 * ETH))
        self._on(ns, "getNodeLegacyStakedRPL(address)", lambda: _ret("uint256", 200 * ETH))
        self._on(ns, "getNodeUnstakingRPL(address)", lambda: _ret("uint256", 0))
        self._on(ns, "getNodeLockedRPL(address)", lambda: _ret("uint256", 0))
        self._on(ns, "getNodeETHBonded(address)", lambda: _ret("uint256", 28 * ETH))
        self._on(ns, "getNodeMegapoolETHBonded(address)", lambda: _ret("uint256", 12 * ETH))
        self._on(ns, "getNodeMinipoolETHBonded(address)", lambda: _ret("uint256", 16 * ETH))
        self._on(ns, "getNodeETHBorrowed(address)", lambda: _ret("uint256", 132 * ETH))
        self._on(ns, "getNodeETHCollateralisationRatio(address)",
                 lambda: _ret("uint256", 5714285714285714285))
        self._on(ns, "getNodeMinimumLegacyRPLStake(address)", lambda: _ret("uint256", 150 * ETH))

        nd = CONTRACTS["rocketNodeDeposit"]
        self._on(nd, "getBondRequirement(uint256)", lambda: _ret("uint256", 4 * ETH))
        self._on(nd, "getNodeDepositCredit(address)", lambda: _ret("uint256", 1 * ETH))
        self._on(nd, "getNodeUsableCreditAndBalance(address)", lambda: _ret("uint256", 5 * ETH))

        mm = CONTRACTS["rocketMinipoolManager"]
        self._on(mm, "getNodeMinipoolCount(address)", lambda: _ret("uint256", 2))
        self._on(mm, "getNodeActiveMinipoolCount(address)", lambda: _ret("uint256", 2))
        self._on(mm, "getNodeStakingMinipoolCount(address)", lambda: _ret("uint256", 1))
        self._on(mm, "getNodeFinalisedMinipoolCount(address)", lambda: _ret("uint256", 0))

        for address, status, can_stake in ((MINIPOOL_A, 2, False), (MINIPOOL_B, 1, True)):
            self._on(address, "getStatus()", lambda s=status: _ret("uint8", s))
            self._on(address, "getFinalised()", lambda: _ret("bool", False))
            self._on(address, "getNodeDepositBalance()", lambda: _ret("uint256", 8 * ETH))
            self._on(address, "getUserDepositBalance()", lambda: _ret("uint256", 24 * ETH))
            self._on(address, "getNodeFee()", lambda: _ret("uint256", 14 * 10 ** 16))
            self._on(address, "getVacant()", lambda: _ret("bool", False))
            self._on(address, "canStake()", lambda c=can_stake: _ret("bool", c))

        self._on(MEGAPOOL, "getValidatorCount()", lambda: _ret("uint32", 3))
        self._on(MEGAPOOL, "getActiveValidatorCount()", lambda: _ret("uint32", 2))
        self._on(MEGAPOOL, "getExitingValidatorCount()", lambda: _ret("uint32", 0))
        self._on(MEGAPOOL, "getLockedValidatorCount()", lambda: _ret("uint32", 0))
        self._on(MEGAPOOL, "getNodeBond()", lambda: _ret("uint256", 12 * ETH))
        self._on(MEGAPOOL, "getUserCapital()", lambda: _ret("uint256", 84 * ETH))
        self._on(MEGAPOOL, "getNodeQueuedBond()", lambda: _ret("uint256", 4 * ETH))
        self._on(MEGAPOOL, "getUserQueuedCapital()", lambda: _ret("uint256", 28 * ETH))
        self._on(MEGAPOOL, "getDebt()", lambda: _ret("uint256", 0))
        self._on(MEGAPOOL, "getRefundValue()", lambda: _ret("uint256", 0))
        self._on(MEGAPOOL, "getPendingRewards()", lambda: _ret("uint256", 25 * 10 ** 16))
        self._on(MEGAPOOL, "getNewValidatorBondRequirement()", lambda: _ret("uint256", 4 * ETH))
        self._on(MEGAPOOL, "getDelegateExpired()", lambda: _ret("bool", False))

        dp = CONTRACTS["rocketDepositPool"]
        self._on(dp, "getExcessBalance()", lambda: _ret("uint256", 1500 * ETH))
        self._on(dp, "getExpressQueueLength()", lambda: _ret("uint256", 12))
        self._on(dp, "getStandardQueueLength()", lambda: _ret("uint256", 340))

        reth = CONTRACTS["rocketTokenRETH"]
        self._on(reth, "getExchangeRate()", lambda: _ret("uint256", 115 * 10 ** 16))
        self._on(reth, "getTotalCollateral()", lambda: _ret("uint256", 400000 * ETH))
        self._on(reth, "getCollateralRate()", lambda: _ret("uint256", 25 * 10 ** 16))

    def block_number(self):
        return BLOCK

    def eth_call(self, to, data, block):
        result = self._dispatch(to, data)
        params = [{"to": to, "data": "0x" + data.hex()}, hex(block)]
        key = _fingerprint("eth_call", params)
        self.calls[key] = {"method": "eth_call", "params": params,
                           "result": "0x" + result.hex()}
        return result

    def _dispatch(self, to, data):
        sel = data[:4]
        if to.lower() == STORAGE.lower():
            key = data[4:36]
            return _ret("address", self._storage[key])
        if sel == selector("getNodeMinipoolAt(address,uint256)"):
            index = int.from_bytes(data[36:68], "big")
            return _ret("address", [MINIPOOL_A, MINIPOOL_B][index])
        if sel == selector("getValidatorInfo(uint32)"):
            vid = int.from_bytes(data[4:36], "big")
            if vid == 2:
                return _validator_info(staked=False, inQueue=True, expressUsed=True,
                                       depositValue=0)
            return _validator_info()
        if sel == selector("getValidatorPubkey(uint32)"):
            vid = int.from_bytes(data[4:36], "big")
            return _ret("bytes", bytes([vid + 1]) * 48)
        handler = self.handlers.get((to.lower(), sel))
        if handler is None:
            raise KeyError(f"no scripted handler for {to} selector {sel.hex()}")
        return handler()


def main():
    rpc = ScriptedRpc()
    report = build_report(rpc, "mainnet", NODE, block=BLOCK)
    assert report["registered"], "synthetic node must read as registered"
    fixture = {
        "block": BLOCK,
        "note": "SYNTHETIC fixture generated offline by "
                "fixtures/make_synthetic_fixture.py — values are invented; "
                "replace with a recorded mainnet fixture before publishing "
                "sample reports.",
        "calls": rpc.calls,
    }
    out = os.path.join(os.path.dirname(__file__), "synthetic_mainnet.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(fixture, handle, indent=2, sort_keys=True)
    print(f"wrote {out} with {len(rpc.calls)} recorded calls")


if __name__ == "__main__":
    main()
