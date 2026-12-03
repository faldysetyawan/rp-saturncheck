"""Liquidity snapshot tests against a stub RPC (offline, deterministic)."""

import unittest

from rp_saturncheck.abi import encode_value
from rp_saturncheck.keccak import selector
from rp_saturncheck.liquidity import (
    build_snapshot, render_csv, render_html, render_markdown)
from rp_saturncheck.resolver import NETWORKS, contract_key

WEI = 10 ** 18
RATE = 12 * WEI // 10  # 1.2 ETH per rETH in the stub world

ADDRESSES = {
    "rocketDepositPool": "0x00000000000000000000000000000000000000d1",
    "rocketTokenRETH": "0x00000000000000000000000000000000000000e1",
    "rocketDAOProtocolSettingsDeposit": "0x0000000000000000000000000000000000000051",
    "rocketNetworkBalances": "0x00000000000000000000000000000000000000b1",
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
    ("rocketNetworkBalances", "getBalancesBlock()"): 26_000_000,
    ("rocketNetworkBalances", "getBalancesTimestamp()"): 1_700_000_000,
    ("rocketNetworkBalances", "getETHUtilizationRate()"): 97 * WEI // 100,
}


class StubRpc:
    def __init__(self, collateral=120 * WEI, user_balance=400 * WEI):
        self.storage = NETWORKS["mainnet"]["rocket_storage"].lower()
        self.by_key = {contract_key(name): addr
                       for name, addr in ADDRESSES.items()}
        self.by_selector = {}
        for (contract, signature), value in UINTS.items():
            self.by_selector[(ADDRESSES[contract], selector(signature))] = value
        self.by_selector[(ADDRESSES["rocketTokenRETH"],
                          selector("getTotalCollateral()"))] = collateral
        self.collateral = collateral
        self.user_balance = user_balance

    def block_number(self):
        return 26_500_000

    def get_balance(self, address, block):
        assert address == ADDRESSES["rocketTokenRETH"]
        return 70 * WEI

    def eth_call(self, to, data, block):
        to = to.lower()
        sel, args = data[:4], data[4:]
        if to == self.storage:
            return encode_value("address", self.by_key[args[:32]])
        if sel == selector("getDepositEnabled()"):
            return encode_value("bool", True)
        if sel == selector("getUserBalance()"):
            # Official interface returns int256 (can be negative).
            return encode_value("int256", self.user_balance)
        if sel == selector("getEthValue(uint256)"):
            amount = int.from_bytes(args[:32], "big")
            return encode_value("uint256", amount * RATE // WEI)
        if sel == selector("getRethValue(uint256)"):
            amount = int.from_bytes(args[:32], "big")
            return encode_value("uint256", amount * WEI // RATE)
        return encode_value("uint256", self.by_selector[(to, sel)])


class LiquiditySnapshotTest(unittest.TestCase):
    def setUp(self):
        self.snapshot = build_snapshot(StubRpc(), "mainnet")

    def test_core_values(self):
        snap = self.snapshot
        self.assertEqual(snap["block"], 26_500_000)
        self.assertEqual(snap["deposit_pool"]["balance_wei"], 500 * WEI)
        self.assertEqual(snap["deposit_pool"]["excess_balance_wei"], 50 * WEI)
        self.assertEqual(snap["reth"]["exchange_rate_wei"], RATE)
        self.assertEqual(snap["reth"]["eth_value_of_1_reth_wei"], RATE)
        self.assertEqual(snap["reth"]["contract_eth_balance_wei"], 70 * WEI)
        self.assertTrue(snap["deposit_settings"]["deposit_enabled"])

    def test_derived_values(self):
        derived = self.snapshot["derived"]
        self.assertEqual(derived["redemption_capacity_eth_wei"], 120 * WEI)
        self.assertEqual(derived["max_redeemable_reth_wei"], 100 * WEI)
        # Headroom is the protocol's maximum single deposit, read
        # directly from getMaximumDepositAmount().
        self.assertEqual(derived["deposit_pool_headroom_wei"], 10_000 * WEI)
        self.assertEqual(derived["collateral_share_of_supply_pct"], "0.0300")

    def test_findings_mention_collateral_and_queues(self):
        texts = " ".join(f["text"] for f in self.snapshot["findings"])
        self.assertIn("120.000000 ETH", texts)
        self.assertIn("10 validator(s)", texts)
        self.assertIn("Deposits are enabled", texts)

    def test_zero_collateral_finding(self):
        snap = build_snapshot(StubRpc(collateral=0), "mainnet")
        self.assertEqual(snap["derived"]["max_redeemable_reth_wei"], 0)
        texts = " ".join(f["text"] for f in snap["findings"])
        self.assertIn("cannot be burned", texts)

    def test_negative_user_balance(self):
        # Live mainnet state (Dec 2026): queued node bonds exceed user
        # deposits, so getUserBalance() returns a negative int256.
        snap = build_snapshot(StubRpc(user_balance=-2687 * WEI), "mainnet")
        self.assertEqual(snap["deposit_pool"]["user_balance_wei"],
                         -2687 * WEI)
        texts = " ".join(f["text"] for f in snap["findings"])
        self.assertIn("User balance is negative", texts)
        self.assertIn("-2687.000000 ETH", texts)

    def test_dust_collateral_finding(self):
        snap = build_snapshot(StubRpc(collateral=WEI // 1000), "mainnet")
        attention = [f for f in snap["findings"]
                     if f["level"] == "attention"]
        self.assertTrue(any("effectively zero" in f["text"]
                            for f in attention))

    def test_csv_rows(self):
        rows = render_csv(self.snapshot).strip().splitlines()
        self.assertEqual(rows[0], "metric,value_wei_or_raw,value_eth")
        self.assertIn(f"reth_exchange_rate,{RATE},1.200000", rows)
        self.assertIn("express_queue_length,3,", rows)

    def test_html_and_markdown_render(self):
        page = render_html(self.snapshot)
        self.assertIn("<title>rETH liquidity snapshot", page)
        self.assertIn("deposit_pool_balance", page)
        self.assertIn("does not mint", page)
        md = render_markdown(self.snapshot)
        self.assertIn("# rETH liquidity snapshot", md)
        self.assertIn("1 rETH = 1.200000 ETH", md)


if __name__ == "__main__":
    unittest.main()
