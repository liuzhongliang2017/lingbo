"""AES-256-GCM 加密 / 解密（用于平台账号 token 等敏感凭据）。

密钥来源：`settings.ENCRYPTION_KEY`，生产环境强烈建议接 KMS。
支持 Fernet key（44 字节 base64）和 raw 32 字节 base64。
"""
from __future__ import annotations

import base64
import os
from typing import Final

from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.config import settings
from app.core.exceptions import ConfigurationError

# 密文结构：AES-GCM 输出的 nonce(12) + ciphertext+tag(16)
_NONCE_SIZE: Final = 12
_KEY_SIZE: Final = 32


def _load_key() -> bytes:
    """从配置加载 32 字节 AES key。

    支持：
    - Fernet key（44 字节 URL-safe base64，含版本/时间戳/签名）
    - 32 字节 raw key 的 base64
    """
    key = settings.ENCRYPTION_KEY
    if not key:
        raise ConfigurationError("ENCRYPTION_KEY 未配置，无法加解密敏感凭据")

    try:
        decoded = base64.urlsafe_b64decode(key.encode())
    except Exception as e:
        raise ConfigurationError(f"ENCRYPTION_KEY 格式错误：{e}") from e

    # Fernet key = 32 字节 key + 16 字节签名
    if len(decoded) == 32:
        return decoded
    if len(decoded) > 32:
        # 视为 Fernet key，用 SHA-256 派生 32 字节
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF

        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=_KEY_SIZE,
            salt=None,
            info=b"lingbo-aes-256-gcm",
        )
        return hkdf.derive(decoded[:32])

    raise ConfigurationError(
        f"ENCRYPTION_KEY 长度错误：期望 32 字节 base64，实际 {len(decoded)} 字节"
    )


# 全局单例
_KEY: bytes = b""
_FERNET: Fernet | None = None


def _get_key() -> bytes:
    global _KEY
    if not _KEY:
        _KEY = _load_key()
    return _KEY


def _get_fernet() -> Fernet:
    global _FERNET
    if _FERNET is None:
        # 给 Fernet 派生一个 32 字节 url-safe base64 key
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF

        raw = _get_key()
        hkdf = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=None,
            info=b"lingbo-fernet",
        )
        derived = hkdf.derive(raw)
        _FERNET = Fernet(base64.urlsafe_b64encode(derived))
    return _FERNET


# ============================================
# AES-256-GCM 接口（推荐用于新代码）
# ============================================
def encrypt_value(plaintext: str, *, associated_data: bytes | None = None) -> bytes:
    """AES-256-GCM 加密。

    Args:
        plaintext: 明文字符串
        associated_data: 可选 AAD（如账号 ID 绑定）

    Returns:
        bytes: nonce(12) + ciphertext+tag
    """
    if plaintext is None:
        return b""
    key = _get_key()
    aesgcm = AESGCM(key)
    nonce = os.urandom(_NONCE_SIZE)
    ct = aesgcm.encrypt(nonce, plaintext.encode("utf-8"), associated_data)
    return nonce + ct


def decrypt_value(blob: bytes, *, associated_data: bytes | None = None) -> str:
    """AES-256-GCM 解密。"""
    if not blob:
        return ""
    if len(blob) < _NONCE_SIZE + 16:
        raise ValueError("密文长度不足")
    key = _get_key()
    aesgcm = AESGCM(key)
    nonce = blob[:_NONCE_SIZE]
    ct = blob[_NONCE_SIZE:]
    pt = aesgcm.decrypt(nonce, ct, associated_data)
    return pt.decode("utf-8")


def encrypt_to_b64(plaintext: str, *, associated_data: bytes | None = None) -> str:
    """加密并返回 base64 字符串（便于 JSON 序列化）。"""
    return base64.b64encode(encrypt_value(plaintext, associated_data=associated_data)).decode()


def decrypt_from_b64(ciphertext_b64: str, *, associated_data: bytes | None = None) -> str:
    """从 base64 解密。"""
    blob = base64.b64decode(ciphertext_b64.encode())
    return decrypt_value(blob, associated_data=associated_data)


# ============================================
# Fernet 接口（用于 cookies 等结构化数据）
# ============================================
def encrypt_dict(data: dict) -> str:
    """加密字典为 Fernet token。"""
    import json

    plaintext = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_dict(token: str) -> dict:
    """解密 Fernet token 为字典。"""
    import json

    try:
        plaintext = _get_fernet().decrypt(token.encode("utf-8"))
    except InvalidToken as e:
        raise ValueError(f"无效的加密 token: {e}") from e
    return json.loads(plaintext.decode("utf-8"))


# ============================================
# 密钥生成工具
# ============================================
def generate_fernet_key() -> str:
    """生成新的 Fernet key（用于初始化 .env）。"""
    return Fernet.generate_key().decode("utf-8")
