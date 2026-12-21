"""PyPy-only JSON-lines demonstration worker; never prints secret key material."""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from pathlib import Path

from lms_crypto.hybrid_record import HybridRecord
from lms_crypto.hybrid_service import DemoPacket, HybridReceiver, new_sender
from lms_crypto.rsa_keygen import generate_key_pair

MAX_DEMO = 16 * 1024


def b64(value: bytes) -> str:
    return base64.b64encode(value).decode("ascii")


def unb64(value: str, *, maximum: int) -> bytes:
    if not isinstance(value, str) or len(value) > ((maximum + 2) // 3) * 4 + 4:
        raise ValueError("Panjang input tidak sah")
    try:
        result = base64.b64decode(value, validate=True)
    except (ValueError, base64.binascii.Error) as exc:
        raise ValueError("Base64 tidak sah") from exc
    if len(result) > maximum:
        raise ValueError("Panjang input tidak sah")
    return result


def verify_backend(config_path: str) -> str:
    if sys.implementation.name != "pypy":
        raise RuntimeError("Backend PyPy wajib digunakan")
    config = json.loads(Path(config_path).read_text(encoding="utf-8"))
    root = Path(__file__).resolve().parents[2]
    for entry in config["source"]:
        source = root / entry["path"]
        if hashlib.sha256(source.read_bytes()).hexdigest() != entry["sha256"]:
            raise RuntimeError("Checksum source kriptografi berbeda dari baseline D07")
    return "PyPy Full Manual / algebraic AES S-Box"


class Session:
    def __init__(self, config_path: str):
        self.backend = verify_backend(config_path)
        self.private = None
        self.sender = None
        self.mode = None

    def handle(self, request: dict) -> dict:
        action = request.get("action")
        if action == "status":
            return {"backend": self.backend, "runtime": sys.implementation.name,
                    "session_active": self.sender is not None}
        if action == "encrypt":
            authenticated = request.get("authenticated")
            if type(authenticated) is not bool:
                raise ValueError("Mode HMAC harus eksplisit")
            plaintext = unb64(request.get("plaintext", ""), maximum=MAX_DEMO)
            if not plaintext:
                raise ValueError("Plaintext kosong")
            if self.sender is not None and self.mode != authenticated:
                raise ValueError("Perubahan mode memerlukan sesi baru")
            if self.sender is None:
                public, self.private = generate_key_pair()
                self.sender = new_sender(public, authenticated=authenticated)
                self.mode = authenticated
            packet = self.sender.encrypt(plaintext)
            return {"ciphertext": b64(packet.ciphertext), "iv": b64(packet.iv),
                    "encapsulated_key": b64(packet.encapsulated_key),
                    "tag": b64(packet.tag), "authenticated": authenticated,
                    "backend": self.backend}
        if action == "decrypt":
            if self.private is None or self.sender is None:
                raise ValueError("Sesi penerima belum tersedia; enkripsi dahulu")
            authenticated = request.get("authenticated")
            if type(authenticated) is not bool or authenticated != self.mode:
                raise ValueError("Mode penerima tidak cocok dengan sesi")
            iv = unb64(request.get("iv", ""), maximum=16)
            encapsulated = unb64(request.get("encapsulated_key", ""), maximum=256)
            ciphertext = unb64(request.get("ciphertext", ""), maximum=MAX_DEMO)
            tag = unb64(request.get("tag", ""), maximum=32)
            if len(iv) != 16 or len(encapsulated) != 256 or (authenticated and len(tag) != 32) or (not authenticated and tag):
                raise ValueError("Panjang IV, encapsulated key, atau tag tidak sah")
            packet = (HybridRecord(iv, encapsulated, ciphertext, tag) if authenticated
                      else DemoPacket(iv, encapsulated, ciphertext))
            calls = [0]
            with HybridReceiver(self.private, self.sender.encapsulated_key,
                                authenticated=authenticated,
                                _before_decrypt=lambda: calls.__setitem__(0, calls[0] + 1)) as receiver:
                try:
                    plaintext = receiver.decrypt(packet)
                except Exception as exc:
                    # Do not reveal details of authentication failure or key material.
                    return {"accepted": False, "error": "Autentikasi atau parameter gagal",
                            "aes_decrypt_calls": calls[0]}
            return {"accepted": True, "plaintext": b64(plaintext),
                    "aes_decrypt_calls": calls[0],
                    "authentication": "HMAC valid" if authenticated else "Tanpa HMAC (baseline demo)"}
        raise ValueError("Perintah tidak dikenal")


def main() -> int:
    if len(sys.argv) != 2:
        return 2
    try:
        session = Session(sys.argv[1])
    except Exception:
        return 2
    for line in sys.stdin:
        try:
            request = json.loads(line)
            response = session.handle(request)
            response["ok"] = True
        except Exception:
            response = {"ok": False, "error": "Input atau operasi tidak sah"}
        sys.stdout.write(json.dumps(response, separators=(",", ":")) + "\n")
        sys.stdout.flush()
    if session.sender is not None:
        session.sender.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
