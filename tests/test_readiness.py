import os
import unittest

from rp_saturncheck.readiness import _findings, build_report, render_markdown
from rp_saturncheck.resolver import NETWORKS, Resolver, contract_key
from rp_saturncheck.rpc import FixtureRpcClient

FIXTURE = os.path.join(os.path.dirname(__file__), "..", "fixtures",
                       "synthetic_mainnet.json")
NODE = "0x1111111111111111111111111111111111111111"
ETH = 10 ** 18


class ResolverTests(unittest.TestCase):
    def test_networks_have_storage_addresses(self):
        self.assertEqual(NETWORKS["mainnet"]["rocket_storage"],
                         "0x1d8f8f00cfa6758d7bE78336684788Fb0ee0Fa46")
        self.assertEqual(NETWORKS["hoodi"]["rocket_storage"],
                         "0x594Fb75D3dc2DFa0150Ad03F99F97817747dd4E1")

    def test_contract_key_is_32_bytes_and_stable(self):
        key = contract_key("rocketNodeManager")
        self.assertEqual(len(key), 32)
        self.assertEqual(key, contract_key("rocketNodeManager"))
        self.assertNotEqual(key, contract_key("rocketDepositPool"))


class FixtureReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rpc = FixtureRpcClient(FIXTURE)
        cls.report = build_report(cls.rpc, "mainnet", NODE)

    def test_block_pinned(self):
        self.assertEqual(self.report["block"], 26000000)

    def test_registered_node(self):
        self.assertTrue(self.report["registered"])
        self.assertEqual(self.report["registration"]["timezone"], "Asia/Jakarta")
        self.assertTrue(self.report["registration"]["smoothing_pool_opted_in"])

    def test_contracts_resolved(self):
        self.assertEqual(self.report["contracts"]["rocketTokenRETH"],
                         "0xae78736cd615f374d3085123a210448e74fc6393")

    def test_minipools(self):
        statuses = [m["status"] for m in self.report["minipools"]["listed"]]
        self.assertEqual(statuses, ["Staking", "Prelaunch"])
        self.assertEqual(self.report["minipools"]["total"], 2)

    def test_megapool_validators(self):
        megapool = self.report["megapool"]
        self.assertTrue(megapool["deployed"])
        self.assertEqual(megapool["validator_count"], 3)
        queued = megapool["validators"][2]
        self.assertTrue(queued["inQueue"])
        self.assertTrue(queued["expressUsed"])
        self.assertFalse(queued["staked"])
        self.assertEqual(len(bytes.fromhex(queued["pubkey"][2:])), 48)

    def test_bond_and_stake(self):
        self.assertEqual(self.report["staking"]["eth_bonded_wei"], 28 * ETH)
        self.assertEqual(self.report["deposit"]["bond_requirement_1_validator_wei"],
                         4 * ETH)

    def test_findings_flag_prelaunch(self):
        levels = [(f["level"], f["text"]) for f in self.report["findings"]]
        self.assertTrue(any("Prelaunch" in text for _, text in levels))

    def test_markdown_renders(self):
        md = render_markdown(self.report)
        self.assertIn("# Rocket Pool node readiness report", md)
        self.assertIn("Block: 26000000", md)
        self.assertIn("## Megapool (Saturn)", md)
        self.assertIn("rETH exchange rate: 1.150000", md)


class FindingsTests(unittest.TestCase):
    def _base(self):
        return {
            "staking": {"eth_minipool_bonded_wei": 0,
                        "rpl_legacy_staked_wei": 0,
                        "minimum_legacy_rpl_stake_wei": 0},
            "minipools": {"total": 0, "listed": []},
            "megapool": {"deployed": False},
            "express_queue": {"tickets": 0, "tickets_provisioned": False},
            "registration": {"unclaimed_rewards_wei": 0},
        }

    def test_clean_report_is_ok(self):
        findings = _findings(self._base())
        self.assertEqual(findings[0]["level"], "ok")

    def test_expired_delegate_and_debt_flagged(self):
        report = self._base()
        report["megapool"] = {"deployed": True, "delegate_expired": True,
                              "locked_validators": 1, "debt_wei": ETH}
        levels = [f["level"] for f in _findings(report)]
        self.assertEqual(levels.count("attention"), 3)

    def test_low_legacy_stake_flagged(self):
        report = self._base()
        report["staking"].update({"eth_minipool_bonded_wei": 8 * ETH,
                                  "rpl_legacy_staked_wei": 10 * ETH,
                                  "minimum_legacy_rpl_stake_wei": 100 * ETH})
        texts = [f["text"] for f in _findings(report)]
        self.assertTrue(any("Legacy RPL stake" in t for t in texts))


if __name__ == "__main__":
    unittest.main()
