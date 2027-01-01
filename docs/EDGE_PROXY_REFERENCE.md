# Reference HTTP edge: synthetic tests and limitations

`deploy/edge/nginx.conf` is an **internal-network reference**, not an
internet-facing deployment or a complete security boundary. It listens over
plaintext HTTP and has no TLS, certificates, ACME, managed load balancer,
authenticated proxy chain, WAF, monitoring or production orchestration. Do not
expose it or the backend directly to the internet. A real deployment needs an
independently reviewed TLS ingress, private origin and precise network policy;
production health, request paths, secrets, access control and proxy/CDN caching
must be tested on that actual platform. No hosting provider is selected here.

## Behavior and operational trade-offs

- It overwrites upstream `Cache-Control`/`Pragma`, drops `Expires` and common
  surrogate/CDN cache directives, and emits `no-store` and `no-cache` for
  proxied and NGINX-generated responses. This does not control a malicious or
  misconfigured CDN, existing caches, clients, browser history, logs or capture.
  TLS termination and every upstream/cache layer need independent verification.
- It uses per-socket-peer request and connection limits, bounded bodies and
  timeouts. The numeric thresholds are conservative **examples**, not tested
  capacity recommendations; they may block legitimate use or monitoring. If a
  load balancer is the peer, all clients can share one bucket. Never trust
  arbitrary forwarded headers to recover an IP; establish and test a private,
  trusted proxy chain and direct-origin bypass prevention before relying on it.
  The backend's default Uvicorn configuration does not trust proxy headers, so
  backend IP buckets can also collapse to the proxy peer. These controls do not
  solve distributed floods, credential stuffing or provider-wide abuse.
- It replaces `X-Forwarded-For`, `X-Real-IP`, `X-Forwarded-Proto` and Host with
  fixed/local-derived values and strips selected forwarding headers. This is not
  an exhaustive list for every future middleware or platform. New headers and
  consumers need review. Host and scheme are internal; applications requiring
  public absolute URLs need separately reviewed origin configuration.
- Access logs are disabled and NGINX error logs are discarded in this reference,
  trading diagnostics and security detection for minimal raw request exposure.
  A production operator must configure reviewed, sanitized observability and
  alerts at every layer without logging URLs, query strings, credentials, OTPs,
  authorization headers, IP addresses or message bodies. Container/platform,
  CDN, upstream, audit and provider logs remain outside this setting. There is
  no proof that privacy or monitoring requirements are satisfied.
- The config targets current small HTTP routes; 32 KiB body limit, connection
  caps, timeouts and lack of WebSocket support must be revisited before adding
  uploads, long streams, new endpoints or other use. No security or availability
  guarantee is implied by running the reference configuration.

## CI

Manual container CI uses pinned NGINX image digest and a disposable private
Docker network with loopback-published ports and synthetic data. The fake
upstream deliberately emits cacheable headers; tests check 200/404, generated
413/429/502 plus 502-or-504 for a stopped upstream, selected spoofed forwarding headers, a bounded single-peer burst
and absence of a synthetic query marker in NGINX container logs. A second
scenario routes the actual disposable API through the proxy and checks healthy
and Mongo-unavailable responses. No real credentials, provider, TLS endpoint,
public proxy/CDN, production logs, multi-user load or distributed attack are
involved. Hosted manual run [#53100374343](https://github.com/Yashdeepsharma2/Hye---Firangi/actions/runs/53100374343) passed these scenarios; see `panding.md` for scope and earlier failed attempts.
