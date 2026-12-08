# Day 1 - TLS Survey Observations

## Website: www.cloudflare.com

1. TLS Versions:
   - TLS 1.2 and TLS 1.3 are supported.
   - TLS 1.0 and TLS 1.1 are rejected.

2. Certificate Information:
   - EC key: 256 bits.
   - RSA key: 2048 bits.
   - Scan output reports SHA256.

3. Post-Quantum Cryptography:
   - Hybrid key exchange group: X25519MLKEM768.
   - This combines classical X25519 with post-quantum ML-KEM.

## Main Observation
Cloudflare supports a hybrid post-quantum key exchange.
This is relevant to protection against harvest-now-decrypt-later risks.

---

## Website: www.google.com

### 1. TLS Versions
- TLS 1.0, TLS 1.1, TLS 1.2 and TLS 1.3 were accepted.
- TLS 1.0 and TLS 1.1 are older protocols.

### 2. Certificate Information
- EC public key: 256 bits.
- RSA public key: 2048 bits.
- Scan output reports SHA256.
- Certificate expiry: 2027-01-26.

### 3. Post-Quantum Cryptography
- Hybrid key exchange: X25519MLKEM768.
- MLKEM1024 was also supported.

### 4. Main Observation
Google supports hybrid post-quantum key exchange.
However, its scan also accepted TLS 1.0 and TLS 1.1.
SSLyze marked the server as non-compliant with the TLSRef intermediate profile.
