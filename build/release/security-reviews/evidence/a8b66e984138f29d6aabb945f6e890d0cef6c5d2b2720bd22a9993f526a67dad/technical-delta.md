# AMD64 technical addendum, December 17 UTC

Scope is the exact source and manifest in receipt.json. Original inspection and review files are retained byte-for-byte. This addendum supersedes the pending technical assessment for CODEQL-23. It does not change GitHub alert state or supply overall owner signoff.

## CODEQL-23

The [alert](https://github.com/endless1233214/plainnvr/security/code-scanning/23) accurately identifies InsecureSkipVerify at [protocol.go:97](https://github.com/endless1233214/plainnvr/blob/ccd4aa59ee73970b5b0bf36e6a2ea43d773759d6/build/tapoctl/protocol.go#L97). Standard verification alone would fail on these self-signed certificates. The security concern is accepting an unauthenticated peer. Go [permits custom verification](https://pkg.go.dev/crypto/tls#Config) with VerifyConnection on all handshakes. The callback is mandatory on this transport and requires a leaf matching the independently enrolled digest before the application can send credentials. Missing pins, mismatches, old TLS and redirects were covered by the retained helper tests. Both POST paths share this client. See review.md for the required enrollment, rotation and trusted-channel assumptions. The disabled default check remains visible to static analysis. No dismissal or exception was requested. Reopen if pin provenance fails, a device key is shared, the callback is bypassed, or a new client, proxy or redirect path appears.

## CVE-2026-152923

The [Debian advisory](https://security-tracker.debian.org/tracker/CVE-2026-152923) requires attacker SQL execution involving FTS5 ranking and auxiliary functions. The two occurrences of usr/lib/libsqlite3.so.3.54.1 in the verified OCI layers share SHA-256 2a0a9f55c43f4f1d1f6021a951ca02653690264352e7a0ff4d80fbe85da3ecca and contain ENABLE_FTS5 and fts5_source_id. The earlier SQLite package correction covers a different advisory. No library fix is claimed here.

AST inspection of the qualified app sources found 11 calls in cameras.py, 33 in persistence.py and 3 in server.py. Of 47 SQL execution sites, 46 use literal SQL. The remaining statement at persistence.py:149 comes from the static column migration list. The database is a local application file. No arbitrary SQL endpoint, FTS virtual table, extension loader or untrusted database import was found. Restrict database writes to trusted operators and the application. Reassess on any SQL construction change, FTS feature, file import, untrusted database or other caller of the library. This scope excludes arbitrary use of Python inside the image.
