import unittest

from rp_saturncheck.abi import decode_values, encode_call, encode_value
from rp_saturncheck.keccak import keccak256, selector


class KeccakTests(unittest.TestCase):
    def test_empty_digest(self):
        self.assertEqual(
            keccak256(b"").hex(),
            "c5d2460186f7233c927e7db2dcc703c0e500b653ca82273b7bfad8045d85a470")

    def test_known_selectors(self):
        self.assertEqual(selector("transfer(address,uint256)").hex(), "a9059cbb")
        self.assertEqual(selector("balanceOf(address)").hex(), "70a08231")
        self.assertEqual(selector("getAddress(bytes32)").hex(), "21f8a721")


class AbiTests(unittest.TestCase):
    def test_address_roundtrip(self):
        data = encode_call("getNodeExists(address)", ["address"],
                           ["0x1111111111111111111111111111111111111111"])
        self.assertEqual(len(data), 4 + 32)
        self.assertEqual(decode_values(["address"], data[4:]),
                         ["0x1111111111111111111111111111111111111111"])

    def test_string_return(self):
        raw = (32).to_bytes(32, "big") + encode_value("string", "Asia/Jakarta")
        self.assertEqual(decode_values(["string"], raw), ["Asia/Jakarta"])

    def test_address_array_return(self):
        items = ["0x2222222222222222222222222222222222222222",
                 "0x3333333333333333333333333333333333333333"]
        raw = (32).to_bytes(32, "big") + encode_value("address[]", items)
        self.assertEqual(decode_values(["address[]"], raw), [items])

    def test_tuple_return(self):
        types = ["uint32", "bool", "uint64"]
        raw = b"".join(encode_value(t, v) for t, v in zip(types, [7, True, 99]))
        (values,) = decode_values(["(uint32,bool,uint64)"], raw)
        self.assertEqual(values, [7, True, 99])

    def test_signed_int(self):
        raw = encode_value("int256", -5)
        self.assertEqual(decode_values(["int256"], raw), [-5])

    def test_bytes_return(self):
        raw = (32).to_bytes(32, "big") + encode_value("bytes", b"\xab" * 48)
        self.assertEqual(decode_values(["bytes"], raw), [b"\xab" * 48])


if __name__ == "__main__":
    unittest.main()
