"""RocketStorage-based contract resolution.

Rocket Pool keeps every protocol contract address in the RocketStorage
registry; logic contracts are upgraded over time, so addresses must be
resolved at runtime rather than hardcoded. The registry key for a
contract named ``X`` is ``keccak256("contract.address" + X)`` (packed
encoding), read via ``getAddress(bytes32)``.

Sources (official Rocket Pool):
- RocketStorageInterface: github.com/rocket-pool/rocketpool
  contracts/interface/RocketStorageInterface.sol
- Storage addresses: docs.rocketpool.net "Contracts & Integrations"
  (mainnet 0x1d8f8f00cfa6758d7bE78336684788Fb0ee0Fa46,
   Hoodi   0x594Fb75D3dc2DFa0150Ad03F99F97817747dd4E1)
"""

from .abi import decode_values, encode_call
from .keccak import keccak256

NETWORKS = {
    "mainnet": {
        "chain_id": 1,
        "rocket_storage": "0x1d8f8f00cfa6758d7bE78336684788Fb0ee0Fa46",
        "default_rpc": "https://ethereum-rpc.publicnode.com",
    },
    "hoodi": {
        "chain_id": 560048,
        "rocket_storage": "0x594Fb75D3dc2DFa0150Ad03F99F97817747dd4E1",
        "default_rpc": "https://rpc.hoodi.ethpandaops.io",
    },
}

# Contract names as registered in RocketStorage (camelCase keys used by
# RocketBase.getContractAddress in the official contracts).
CONTRACT_NAMES = [
    "rocketNodeManager",
    "rocketMinipoolManager",
    "rocketMegapoolManager",
    "rocketNodeStaking",
    "rocketNodeDeposit",
    "rocketDepositPool",
    "rocketTokenRETH",
    "rocketTokenRPL",
]


def contract_key(name: str) -> bytes:
    return keccak256(("contract.address" + name).encode("utf-8"))


class Resolver:
    def __init__(self, rpc, network: str, block: int):
        if network not in NETWORKS:
            raise ValueError(f"unknown network: {network}")
        self.rpc = rpc
        self.network = network
        self.block = block
        self.storage = NETWORKS[network]["rocket_storage"]
        self._cache = {}

    def address_of(self, name: str) -> str:
        if name not in self._cache:
            data = encode_call("getAddress(bytes32)", ["bytes32"], [contract_key(name)])
            raw = self.rpc.eth_call(self.storage, data, self.block)
            (address,) = decode_values(["address"], raw)
            if int(address, 16) == 0:
                raise LookupError(f"{name} not registered in RocketStorage")
            self._cache[name] = address
        return self._cache[name]

    def resolve_all(self, names=None) -> dict:
        return {name: self.address_of(name) for name in (names or CONTRACT_NAMES)}
