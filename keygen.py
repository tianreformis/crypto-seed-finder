import hashlib
import secrets

import base58
from ecdsa import SECP256k1, SigningKey
from nacl import bindings as nacl_bindings

from web3 import Web3


def generate_private_key() -> bytes:
    return secrets.token_bytes(32)


def bytes_to_hex(key_bytes: bytes) -> str:
    return key_bytes.hex()


def derive_btc_address(private_key_bytes: bytes) -> str:
    sk = SigningKey.from_string(private_key_bytes, curve=SECP256k1)
    vk = sk.verifying_key
    pubkey_uncompressed = b"\x04" + vk.to_string()

    sha = hashlib.sha256(pubkey_uncompressed).digest()
    ripe = hashlib.new("ripemd160", sha).digest()

    payload = b"\x00" + ripe
    checksum = hashlib.sha256(hashlib.sha256(payload).digest()).digest()[:4]
    return base58.b58encode(payload + checksum).decode()


def derive_eth_address(private_key_bytes: bytes) -> str:
    sk = SigningKey.from_string(private_key_bytes, curve=SECP256k1)
    vk = sk.verifying_key
    pubkey_bytes = vk.to_string()

    keccak = Web3.keccak(pubkey_bytes)
    return "0x" + keccak[-20:].hex()


def derive_sol_address(private_key_bytes: bytes) -> str:
    seed = hashlib.sha256(private_key_bytes).digest()
    pubkey, _ = nacl_bindings.crypto_sign_seed_keypair(seed)
    return base58.b58encode(pubkey).decode()
