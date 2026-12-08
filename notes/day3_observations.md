
## Google TLS 1.0 and TLS 1.1 verification

Date: 2026-12-08
Tool: SSLyze 7.0.1
Target: www.google.com

TLS 1.0:
- is_tls_version_supported: true
- Accepted cipher suites: 7

TLS 1.1:
- is_tls_version_supported: true
- Accepted cipher suites: 7

Independent OpenSSL test:
- OpenSSL 4.1.0 returned 'no protocols available'
- Result: inconclusive; client-side limitation
- Not evidence of server rejection

Conclusion:
SSLyze reported TLS 1.0 and TLS 1.1 support.
Independent confirmation remains pending.

