"""Minimal Ethereum ABI encode/decode for the types rp-saturncheck reads.

Supported: address, bool, uint8/32/64/256 (and signed int256), bytes32,
bytes, string, address[], and flat tuples of static words (used for the
megapool ValidatorInfo struct). Encoding follows the Solidity ABI spec:
https://docs.soliditylang.org/en/latest/abi-spec.html
"""

from .keccak import selector

WORD = 32


def _is_dynamic(type_name: str) -> bool:
    return type_name in ("bytes", "string") or type_name.endswith("[]")


def encode_value(type_name: str, value) -> bytes:
    if type_name == "address":
        raw = bytes.fromhex(value[2:] if value.startswith("0x") else value)
        if len(raw) != 20:
            raise ValueError(f"bad address: {value}")
        return b"\x00" * 12 + raw
    if type_name == "bool":
        return (1 if value else 0).to_bytes(WORD, "big")
    if type_name.startswith("uint") or type_name.startswith("int"):
        return int(value).to_bytes(WORD, "big", signed=type_name.startswith("int"))
    if type_name == "bytes32":
        raw = value if isinstance(value, bytes) else bytes.fromhex(
            value[2:] if value.startswith("0x") else value)
        if len(raw) != 32:
            raise ValueError("bytes32 must be 32 bytes")
        return raw
    if type_name == "bytes":
        raw = value if isinstance(value, bytes) else bytes.fromhex(
            value[2:] if value.startswith("0x") else value)
        pad = (-len(raw)) % WORD
        return len(raw).to_bytes(WORD, "big") + raw + b"\x00" * pad
    if type_name == "string":
        return encode_value("bytes", value.encode("utf-8"))
    if type_name.endswith("[]"):
        inner = type_name[:-2]
        body = b"".join(encode_value(inner, item) for item in value)
        return len(value).to_bytes(WORD, "big") + body
    raise ValueError(f"unsupported ABI type: {type_name}")


def encode_call(signature: str, arg_types: list, args: list) -> bytes:
    """Encode a function call: selector + head/tail encoded arguments."""
    if len(arg_types) != len(args):
        raise ValueError("arg count mismatch")
    heads, tails = [], []
    offset = WORD * len(arg_types)
    for type_name, value in zip(arg_types, args):
        encoded = encode_value(type_name, value)
        if _is_dynamic(type_name):
            heads.append(offset.to_bytes(WORD, "big"))
            tails.append(encoded)
            offset += len(encoded)
        else:
            heads.append(encoded)
    return selector(signature) + b"".join(heads) + b"".join(tails)


def _decode_static(type_name: str, word: bytes):
    if type_name == "address":
        return "0x" + word[-20:].hex()
    if type_name == "bool":
        return int.from_bytes(word, "big") != 0
    if type_name.startswith("uint"):
        return int.from_bytes(word, "big")
    if type_name.startswith("int"):
        return int.from_bytes(word, "big", signed=True)
    if type_name == "bytes32":
        return "0x" + word.hex()
    raise ValueError(f"unsupported static ABI type: {type_name}")


def decode_value(type_name: str, data: bytes, offset: int = 0):
    """Decode one value at ``offset``; returns (value, bytes_consumed)."""
    if type_name == "bytes":
        length = int.from_bytes(data[offset:offset + WORD], "big")
        start = offset + WORD
        return data[start:start + length], WORD + ((length + WORD - 1) // WORD) * WORD
    if type_name == "string":
        raw, consumed = decode_value("bytes", data, offset)
        return raw.decode("utf-8"), consumed
    if type_name.endswith("[]"):
        inner = type_name[:-2]
        length = int.from_bytes(data[offset:offset + WORD], "big")
        items, cursor = [], offset + WORD
        for _ in range(length):
            item, consumed = decode_value(inner, data, cursor)
            items.append(item)
            cursor += consumed
        return items, cursor - offset
    if type_name.startswith("(") and type_name.endswith(")"):
        fields = [f.strip() for f in type_name[1:-1].split(",")]
        values, cursor = [], offset
        for field in fields:
            value, consumed = decode_value(field, data, cursor)
            values.append(value)
            cursor += consumed
        return values, cursor - offset
    return _decode_static(type_name, data[offset:offset + WORD]), WORD


def decode_values(type_names: list, data: bytes) -> list:
    """Decode a function's return data given its output types."""
    values = []
    for i, type_name in enumerate(type_names):
        head = data[i * WORD:(i + 1) * WORD]
        if _is_dynamic(type_name):
            offset = int.from_bytes(head, "big")
            value, _ = decode_value(type_name, data, offset)
        else:
            value, _ = decode_value(type_name, data, i * WORD)
        values.append(value)
    return values
