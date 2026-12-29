//! 加密核心：与旧 PyQt6 版（src/crypto.py）逐字节兼容。
//! - PBKDF2-HMAC-SHA256，120000 次，派生 32 字节密钥
//! - AES-256-GCM，12 字节随机 nonce，密文为 ciphertext||tag，Base64 存储
//! - 校验密文为固定魔数串加密结果；条目 payload 为 JSON
//!   {"account": ..., "password": ..., "notes": ...}
//! 因此新版可直接打开旧 vault.db，无需迁移。

use aes_gcm::aead::{Aead, KeyInit};
use aes_gcm::{Aes256Gcm, Nonce};
use base64::{engine::general_purpose::STANDARD as B64, Engine};
use rand::RngCore;
use serde::{Deserialize, Serialize};
use sha2::Sha256;
use zeroize::Zeroizing;

pub const VERIFIER_MAGIC: &str = "VAULT_VERIFIER_SIGNATURE_OK_2026";
pub const PBKDF2_ITERATIONS: u32 = 120_000;

pub type MasterKey = Zeroizing<[u8; 32]>;

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct Payload {
    #[serde(default)]
    pub account: String,
    #[serde(default)]
    pub password: String,
    #[serde(default)]
    pub notes: String,
}

pub fn generate_salt_b64() -> String {
    let mut salt = [0u8; 16];
    rand::rngs::OsRng.fill_bytes(&mut salt);
    B64.encode(salt)
}

pub fn derive_key(master_password: &str, salt_b64: &str) -> Result<MasterKey, String> {
    let salt = B64
        .decode(salt_b64.trim())
        .map_err(|_| "主盐格式无效".to_string())?;
    let mut key = Zeroizing::new([0u8; 32]);
    pbkdf2::pbkdf2_hmac::<Sha256>(
        master_password.as_bytes(),
        &salt,
        PBKDF2_ITERATIONS,
        key.as_mut(),
    );
    Ok(key)
}

fn encrypt_bytes(key: &[u8; 32], plaintext: &[u8]) -> Result<(String, String), String> {
    let cipher = Aes256Gcm::new(key.into());
    let mut nonce = [0u8; 12];
    rand::rngs::OsRng.fill_bytes(&mut nonce);
    let ciphertext = cipher
        .encrypt(Nonce::from_slice(&nonce), plaintext)
        .map_err(|_| "加密失败".to_string())?;
    Ok((B64.encode(ciphertext), B64.encode(nonce)))
}

fn decrypt_bytes(key: &[u8; 32], ciphertext_b64: &str, iv_b64: &str) -> Result<Vec<u8>, String> {
    let cipher = Aes256Gcm::new(key.into());
    let iv = B64.decode(iv_b64.trim()).map_err(|_| "IV 格式无效".to_string())?;
    if iv.len() != 12 {
        return Err("IV 长度无效".to_string());
    }
    let ciphertext = B64
        .decode(ciphertext_b64.trim())
        .map_err(|_| "密文格式无效".to_string())?;
    cipher
        .decrypt(Nonce::from_slice(&iv), ciphertext.as_ref())
        .map_err(|_| "解密失败（主密码错误或数据已损坏）".to_string())
}

/// 返回 (verifier_ciphertext_b64, verifier_iv_b64)，与旧版 create_verifier 一致。
pub fn create_verifier(key: &[u8; 32]) -> Result<(String, String), String> {
    encrypt_bytes(key, VERIFIER_MAGIC.as_bytes())
}

pub fn verify_master_password(key: &[u8; 32], verifier_b64: &str, iv_b64: &str) -> bool {
    match decrypt_bytes(key, verifier_b64, iv_b64) {
        Ok(bytes) => bytes == VERIFIER_MAGIC.as_bytes(),
        Err(_) => false,
    }
}

/// 返回 (ciphertext_b64, iv_b64)，与旧版 encrypt_payload 一致。
pub fn encrypt_payload(key: &[u8; 32], payload: &Payload) -> Result<(String, String), String> {
    let json = serde_json::to_string(payload).map_err(|e| format!("序列化失败: {e}"))?;
    encrypt_bytes(key, json.as_bytes())
}

pub fn decrypt_payload(
    key: &[u8; 32],
    ciphertext_b64: &str,
    iv_b64: &str,
) -> Result<Payload, String> {
    let bytes = decrypt_bytes(key, ciphertext_b64, iv_b64)?;
    serde_json::from_slice(&bytes).map_err(|_| "条目数据格式无效".to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn roundtrip_and_wrong_password() {
        let salt = generate_salt_b64();
        let key = derive_key("correct horse battery staple", &salt).unwrap();
        let (vc, vi) = create_verifier(&key).unwrap();
        assert!(verify_master_password(&key, &vc, &vi));

        let payload = Payload {
            account: "alice@example.com".into(),
            password: "s3cret!".into(),
            notes: "备注".into(),
        };
        let (ct, iv) = encrypt_payload(&key, &payload).unwrap();
        let back = decrypt_payload(&key, &ct, &iv).unwrap();
        assert_eq!(back.account, payload.account);
        assert_eq!(back.password, payload.password);
        assert_eq!(back.notes, payload.notes);

        let wrong = derive_key("wrong password", &salt).unwrap();
        assert!(!verify_master_password(&wrong, &vc, &vi));
        assert!(decrypt_payload(&wrong, &ct, &iv).is_err());
    }

    #[test]
    fn tampered_ciphertext_rejected() {
        let salt = generate_salt_b64();
        let key = derive_key("pw", &salt).unwrap();
        let (ct, iv) = encrypt_payload(&key, &Payload::default()).unwrap();
        let mut raw = B64.decode(&ct).unwrap();
        raw[0] ^= 1;
        assert!(decrypt_payload(&key, &B64.encode(raw), &iv).is_err());
    }
}
