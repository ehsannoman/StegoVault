# crypto_utils.py
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.fernet import Fernet
import base64, os




def derive_key(password: str, salt: bytes=None) -> (bytes, bytes):
    if salt is None:
        salt = os.urandom(16)
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=390000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key, salt




def encrypt_bytes(data: bytes, password: str) -> bytes:
    key, salt = derive_key(password)
    f = Fernet(key)
    token = f.encrypt(data)
    return salt + token




def decrypt_bytes(payload: bytes, password: str) -> bytes:
    salt = payload[:16]
    token = payload[16:]
    key, _ = derive_key(password, salt)
    f = Fernet(key)
    return f.decrypt(token)