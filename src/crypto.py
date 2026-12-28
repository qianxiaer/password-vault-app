"""
安全密码学核心模块
采用工业级 cryptography 库：
- 密钥派生：PBKDF2-HMAC-SHA256 (100,000 次高强度迭代)
- 对称加密：AES-256-GCM (带完整性校验、防篡改认证)
"""

import os
import json
import base64
from typing import Tuple, Dict, Any, Optional
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.exceptions import InvalidTag

VERIFIER_MAGIC = "VAULT_VERIFIER_SIGNATURE_OK_2026"
PBKDF2_ITERATIONS = 120000


class CryptoManager:
    @staticmethod
    def generate_salt(length: int = 16) -> str:
        """生成指定长度的安全随机盐值，以 Base64 返回"""
        return base64.b64encode(os.urandom(length)).decode('utf-8')

    @staticmethod
    def derive_key(master_password: str, salt_b64: str) -> bytes:
        """通过 PBKDF2-HMAC-SHA256 从主密码和盐值派生 256 位 (32 字节) 对称加密密钥"""
        salt = base64.b64decode(salt_b64.encode('utf-8'))
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=PBKDF2_ITERATIONS,
        )
        return kdf.derive(master_password.encode('utf-8'))

    @staticmethod
    def create_verifier(key: bytes) -> Tuple[str, str]:
        """
        生成用于验证主密码正确性的校验密文
        返回 (ciphertext_b64, iv_b64)
        """
        aesgcm = AESGCM(key)
        iv = os.urandom(12)  # AES-GCM 标准 96 位 IV
        ciphertext = aesgcm.encrypt(iv, VERIFIER_MAGIC.encode('utf-8'), None)
        return (
            base64.b64encode(ciphertext).decode('utf-8'),
            base64.b64encode(iv).decode('utf-8')
        )

    @staticmethod
    def verify_master_password(key: bytes, verifier_b64: str, iv_b64: str) -> bool:
        """
        校验主密码派生出的 key 是否能成功解密验证签名
        """
        try:
            aesgcm = AESGCM(key)
            iv = base64.b64decode(iv_b64.encode('utf-8'))
            ciphertext = base64.b64decode(verifier_b64.encode('utf-8'))
            decrypted = aesgcm.decrypt(iv, ciphertext, None)
            return decrypted.decode('utf-8') == VERIFIER_MAGIC
        except (InvalidTag, Exception):
            return False

    @staticmethod
    def encrypt_payload(key: bytes, data_dict: Dict[str, Any]) -> Tuple[str, str]:
        """
        对字典数据（包含 username, password, notes 等）进行 AES-256-GCM 加密
        返回 (ciphertext_b64, iv_b64)
        """
        json_str = json.dumps(data_dict, ensure_ascii=False)
        plaintext = json_str.encode('utf-8')
        iv = os.urandom(12)
        aesgcm = AESGCM(key)
        ciphertext = aesgcm.encrypt(iv, plaintext, None)
        return (
            base64.b64encode(ciphertext).decode('utf-8'),
            base64.b64encode(iv).decode('utf-8')
        )

    @staticmethod
    def decrypt_payload(key: bytes, ciphertext_b64: str, iv_b64: str) -> Optional[Dict[str, Any]]:
        """
        解密 AES-256-GCM 密文并恢复字典数据
        """
        try:
            aesgcm = AESGCM(key)
            iv = base64.b64decode(iv_b64.encode('utf-8'))
            ciphertext = base64.b64decode(ciphertext_b64.encode('utf-8'))
            decrypted_bytes = aesgcm.decrypt(iv, ciphertext, None)
            return json.loads(decrypted_bytes.decode('utf-8'))
        except (InvalidTag, Exception):
            return None
