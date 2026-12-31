# Experimental Android network security and pin rotation (Phase 24)

No real backend hostname or certificate pins are supplied in this repository. Do not use test/example pins for a real deployment. Android permits HTTPS only and trusts system CAs; the Hilt-provided `ApiNetwork` OkHttp client also enforces hostname verification and **two distinct SHA-256 SubjectPublicKeyInfo (SPKI) pins** for one configured DNS host. Both a primary and an independent backup pin are required. Requests to a different host/port or non-HTTPS target are rejected; automatic redirects are disabled, even to the same host. There is no insecure debug fallback. These constraints apply only to requests made with this client: future network integrations must use it and avoid unpinned libraries, WebViews or alternate clients. Server-side authorization, certificate validation and an attested official client remain separate concerns.

## Configuration

Release pre-build validation requires the following **public**, non-secret Gradle properties. They are embedded in the APK and can be extracted by anyone:

- `firangiApiBaseUrl`: HTTPS origin only, lowercase DNS hostname, optional port 443, no credentials, path other than `/`, query or fragment.
- `firangiApiPinPrimary`: `sha256/` followed by base64-encoded 32-byte SPKI SHA-256 digest.
- `firangiApiPinBackup`: the same format, for a distinct independently controlled backup key.

A dev debug shell can build without these values, but requesting the backend client with absent/invalid config fails closed. Both `devRelease` and `prodRelease` pre-build tasks require them, plus the signer/DEX/official URL properties described in [INTEGRITY_SIGNALS.md](INTEGRITY_SIGNALS.md). On a properly configured machine, supply **verified public** values from a controlled configuration source, e.g.:

```sh
./gradlew :app:assembleProdRelease \
  -PfirangiApiBaseUrl="$FIRANGI_API_BASE_URL" \
  -PfirangiApiPinPrimary="$FIRANGI_API_PIN_PRIMARY" \
  -PfirangiApiPinBackup="$FIRANGI_API_PIN_BACKUP" \
  -PfirangiSignerSha256="$FIRANGI_SIGNER_SHA256" \
  -PfirangiDexSha256="$FIRANGI_DEX_SHA256" \
  -PfirangiOfficialApkUrl="$FIRANGI_OFFICIAL_APK_URL"
```

These inputs are not secrets; Gradle properties can appear in process listings and logs. Never use this mechanism for passwords, signing keys or bearer tokens. Validate the actual host, TLS chain, pin derivation and ownership out of band with trusted tooling. Do not trust a pin taken solely from an unverified connection. Ensure the backup key is accessible for an emergency and protected as a private key separately; never package private keys in the app. If a TLS proxy/CDN terminates the connection, pins must correspond to the real, managed deployment chain.

## Rotation and failure

1. Inventory currently deployed app versions, certificate chains, expiry dates and all endpoints. Independently verify the new backup SPKI and custody before release.
2. Ship a signed app version containing the active pin plus the future key's pin, and test both against a controlled endpoint. Allow enough adoption time; retain a supported recovery/update channel.
3. Rotate the server to the new key only after clients contain its pin, monitor errors and preserve rollback capability. Prepare a new independent backup pin and ship another app update before the next rotation.
4. Test expired/changed certificates, wrong host, wrong pin, backup-only chain, TLS interception, redirect and outage behavior on supported devices. A pin mismatch must fail without sending secrets or falling back to an unpinned client. If all deployed pins are lost or compromised, a signed app update/out-of-band recovery may be needed; there is no pin expiry or remote override here.

Hosted debug workflow [52885376407](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52885376407) passed JVM tests and API 35 emulator tests, including a loopback TLS endpoint with a synthetic test CA for session-response handling. The test-only client injection is rejected in non-debug builds; the production constructor still uses `ApiNetwork`. This is not a test of a real backend, production pins, pin rotation, proxy, redirect policy or physical devices. Those and independent security review remain required before real accounts.


## Synthetic proxy, pin and mutation checks

Hosted manual [run 52890380706](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/52890380706) used an API 35 emulator, a local HTTPS CONNECT proxy and a synthetic CA. The production network factory accepted a matching backup pin, rejected a trusted wrong-host certificate and mismatched pins, refused disallowed direct targets, did not send the bearer in CONNECT, and did not follow a cross-host redirect. It does not prove production origin or pin custody, proxy configuration, real certificate rotation or physical-device behavior. Earlier runs 52889415261 and 52889670664 failed because a test asserted the CONNECT target via a parsed path instead of its request line; that assertion was corrected.

The factory disables connection-failure recovery and redirects. `SessionClient` marks its POST bodies one-shot to prevent OkHttp 4.12.0's `503 Retry-After: 0` follow-up from replaying a potentially committed request. Emulator tests exercise this for public and protected logout requests. This is not an idempotency or outcome-reconciliation protocol; a timeout, cancellation or error may still follow a committed server write. Other clients or future libraries must enforce their own replay safety.
