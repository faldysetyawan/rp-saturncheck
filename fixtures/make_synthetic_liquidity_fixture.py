"""Generate a SYNTHETIC liquidity fixture for offline tests/samples.

Values are invented but ABI-real, encoded with the package's own ABI
encoder, so the full liquidity pipeline (resolver -> readers -> derived
values -> findings -> JSON/HTML/CSV) runs offline.

This fixture is NOT chain data. Record a real mainnet sample with:

    python -m rp_saturncheck liquidity --record fixtures/liquidity_mainnet_sample.json

Contract addresses match the live RocketStorage resolution observed on
mainnet at block 26544988 (2026-12-03) for the deposit pool and rETH;
settings/network-balances addresses are synthetic placeholders.
"""

import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from rp_saturncheck.abi import encode_value  # noqa: E402
from rp_saturncheck.keccak import selector  # noqa: E402
from rp_saturncheck.liquidity import build_snapshot  # noqa: E402
from rp_saturncheck.resolver import NETWORKS, contract_key  # noqa: E402
from rp_saturncheck.rpc import _fingerprint  # noqa: E402

BLOCK = 26000000
WEI = 10 ** 18
RATE = 12 * WEI // 10

ADDRESSES = {
    "rocketDepositPool": "0xce15294273cfb9d9b628f4d61636623decdf4fdc",
    "rocketTokenRETH": "0xae78736cd615f374d3085123a210448e74fc6393",
    "rocketDAOProtocolSettingsDeposit": "0x6666666666666666666666666666666666666666",
    "rocketNetworkBalances": "0x7777777777777777777777777777777777777777",
}

UINTS = {
    ("rocketDepositPool", "getBalance()"): 500 * WEI,
    ("rocketDepositPool", "getNodeBalance()"): 100 * WEI,
    ("rocketDepositPool", "getUserBalance()"): 400 * WEI,
    ("rocketDepositPool", "getExcessBalance()"): 50 * WEI,
    ("rocketDepositPool", "getMaximumDepositAmount()"): 10_000 * WEI,
    ("rocketDepositPool", "getExpressQueueLength()"): 3,
    ("rocketDepositPool", "getStandardQueueLength()"): 7,
    ("rocketDAOProtocolSettingsDeposit", "getMinimumDeposit()"): WEI // 100,
    ("rocketDAOProtocolSettingsDeposit", "getMaximumDepositPoolSize()"): 6_000_000 * WEI,
    ("rocketDAOProtocolSettingsDeposit", "getDepositFee()"): 5 * WEI // 10_000,
    ("rocketTokenRETH", "getExchangeRate()"): RATE,
    ("rocketTokenRETH", "getTotalCollateral()"): 120 * WEI,
    ("rocketTokenRETH", "getCollateralRate()"): 3 * WEI // 100,
    ("rocketTokenRETH", "totalSupply()"): 400_000 * WEI,
    ("rocketNetworkBalances", "getTotalETHBalance()"): 480_000 * WEI,
    ("rocketNetworkBalances", "getTotalRETHSupply()"): 400_000 * WEI,
    ("rocketNetworkBalances", "getBalancesBlock()"): BLOCK - 100,
    ("rocketNetworkBalances", "getBalancesTimestamp()"): 1_700_000_000,
    ("rocketNetworkBalances", "getETHUtilizationRate()"): 97 * WEI // 100,
}


class RecordingStub:
    def __init__(self):
        self.storage = NETWORKS["mainnet"]["rocket_storage"].lower()
        self.by_key = {contract_key(name): addr
                       for name, addr in ADDRESSES.items()}
        self.by_selector = {
            (ADDRESSES[contract], selector(sig)): value
            for (contract, sig), value in UINTS.items()}
        self.calls = {}

    def block_number(self):
        return BLOCK

    def _record(self, method, params, result):
        self.calls[_fingerprint(method, params)] = {
            "method": method, "params": params, "result": result}

    def get_balance(self, address, block):
        self._record("eth_getBalance", [address, hex(block)], hex(70 * WEI))
        return 70 * WEI

    def eth_call(self, to, data, block):
        original_to = to
        to = to.lower()
        sel, args = data[:4], data[4:]
        if to == self.storage:
            raw = encode_value("address", self.by_key[args[:32]])
        elif sel == selector("getDepositEnabled()"):
            raw = encode_value("bool", True)
        elif sel == selector("getEthValue(uint256)"):
            raw = encode_value(
                "uint256", int.from_bytes(args[:32], "big") * RATE // WEI)
        elif sel == selector("getRethValue(uint256)"):
            raw = encode_value(
                "uint256", int.from_bytes(args[:32], "big") * WEI // RATE)
        else:
            raw = encode_value("uint256", self.by_selector[(to, sel)])
        self._record("eth_call",
                     [{"to": original_to, "data": "0x" + data.hex()}, hex(block)],
                     "0x" + raw.hex())
        return raw


def main():
    stub = RecordingStub()
    build_snapshot(stub, "mainnet", block=BLOCK)
    fixture = {
        "block": BLOCK,
        "note": "SYNTHETIC liquidity fixture (not chain data); see "
                "make_synthetic_liquidity_fixture.py",
        "calls": stub.calls,
    }
    out = os.path.join(os.path.dirname(__file__), "liquidity_synthetic.json")
    with open(out, "w", encoding="utf-8") as handle:
        json.dump(fixture, handle, indent=2, sort_keys=True)
    print(f"wrote {out} with {len(stub.calls)} recorded calls")


if __name__ == "__main__":
    main()
