+++
title = "OpenStor Console"
description = "Use the embedded OpenStor Console served by the single OpenStor server binary through one native management listener, with browser-direct STS authentication, OIDC PKCE and back-channel logout, exact-origin CORS, and bounded sessions."
+++

OpenStor Console is the embedded browser management frontend for OpenStor. It is a pure Next.js/React static frontend served by the OpenStor server itself under `/openstor/console/`. There is no separate Console backend, generic S3 proxy, standalone `dashboard` binary, standalone Dashboard image, or separate Dashboard service release. The old Dashboard routes, cookies, session implementation, and repository/image deployment flow are removed.

## Single server and one management listener

OpenStor ships one application, one server binary, and one server image:

- `--address` (default `:9000`) serves S3, STS, internode RPC, health, and metrics only. It never serves Admin API or Console routes.
- `--console-address` is optional. When set, it starts one native management listener that serves `/openstor/admin/v3/*`, embedded Console static assets and SPA routes under `/openstor/console/`, OIDC browser routes under `/openstor/console/api/oidc/*` (`authorize/{provider}`, `callback`, and `backchannel-logout/{provider}`), management health behavior where required, and the public runtime bootstrap document at `GET /openstor/console/runtime-config.json`. On that listener, `GET /` and `HEAD /` redirect to `/openstor/console/`; other unknown paths return not found.
- `--console-certs-dir` optionally supplies a dedicated TLS keypair directory for the management listener. It requires `--console-address`; when omitted, management TLS uses `--certs-dir` or the listener's configured TLS behavior.
- The management listener port must differ from `--address`. When `--console-address` is absent, there is no management listener, no Admin API, and no embedded Console. There is no single-port Admin fallback.
- The legacy Admin listener flags are not accepted, and there are no compatibility routes or aliases.

`GET /openstor/console/runtime-config.json` is unauthenticated and returns `Cache-Control: no-store`. It contains only validated Admin/S3/STS public origins, the requested session duration, deployment identity, version/release data, and non-secret capability data. It contains no credentials and is not a proxy. The frontend must await this document before constructing STS/S3/Admin clients or presigners. Only a missing, malformed, non-integer, or out-of-range session duration falls back to 3600 seconds (never 43200). Missing or invalid Admin/S3/STS public endpoint origins reject the bootstrap with an error rather than substituting the management origin for S3/STS, and a failed bootstrap is not cached so a later attempt retries cleanly.

Everything else on the management listener returns not found. The management listener has no S3 CORS middleware, no `/crossdomain.xml`, no storage handlers, no internal peer routes, and no arbitrary Console JSON proxy.

## Enable the Console

Example direct-TLS single-node server:

```sh
openstor server --address ":9000" \
  --console-address ":9001" \
  --certs-dir /etc/openstor/certs/s3 \
  --console-certs-dir /etc/openstor/certs/console \
  /data
```

With `OPENSTOR_CONSOLE_PUBLIC_URL=https://console.example.com` and `OPENSTOR_CONSOLE_S3_PUBLIC_URL=https://s3.example.com`, the browser Console is available at `https://console.example.com/openstor/console/`, Admin API calls use the same management origin, and S3/STS requests go directly to the S3/STS origin. The public URLs are plain origins without paths, queries, fragments, or userinfo.

For local loopback evaluation, follow the [Docker Compose quickstart](/topics/quickstart/). All published ports bind to `127.0.0.1`, and the embedded Console is served through the same server container at `https://localhost:9445/openstor/console/`.

## Configuration and fail-closed transport

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `OPENSTOR_CONSOLE_PUBLIC_URL` | derived management origin | Fixed public Admin/Console origin used by the browser, OIDC redirects, and S3/STS CORS |
| `OPENSTOR_CONSOLE_S3_PUBLIC_URL` | derived S3 listener origin | Explicit browser-reachable S3/STS origin for direct frontend requests and presigned links |
| `OPENSTOR_CONSOLE_SESSION_DURATION` | `3600` | Default requested temporary-session lifetime in seconds; allowed range `900`–`43200` |
| `OPENSTOR_CONSOLE_TRUSTED_PROXIES` | unset | Optional comma-separated literal IPv4/IPv6 addresses or CIDRs of trusted reverse proxies |
| `OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT` | `64` | Maximum active, unexpired STS credentials per parent; allowed range `1`–`1024` |

Only these `OPENSTOR_CONSOLE_*` and IAM session-limit settings are used for the Console. No legacy Dashboard, CLI-alias, or RustFS-prefixed environment variables are read. Removed legacy Dashboard configuration and cookies are not accepted or migrated.

Transport and credential guards are fail closed:

- Default root credentials are allowed only when both listeners bind literal loopback IPs.
- A non-loopback Console requires direct TLS or an explicit trusted-proxy configuration with exactly one `X-Forwarded-Proto: https` and a fixed public host match.
- `OPENSTOR_CONSOLE_TRUSTED_PROXIES` accepts only literal IP addresses and CIDR prefixes; malformed, empty, or empty-segment entries are rejected. There is no trust-all boolean mode. Requests from untrusted peers, missing/`http`/multiple `X-Forwarded-Proto` values, and mismatched or multiple `X-Forwarded-Host` values are rejected.
- Forwarded headers are never used to derive the public origin, OIDC callback, or CORS allowlist.
- HTTP is allowed only when both Console and S3/STS public endpoints are validated literal-loopback URLs with their exact configured ports. Non-loopback deployments require HTTPS.

## Native login and browser-direct STS

The broker never proxies S3 or Admin traffic. Browser code talks directly to the real S3/STS and Admin endpoints with short-lived STS credentials and SigV4:

1. The user enters a long-term root or IAM credential on the native login page.
2. The browser uses that credential once to sign STS `AssumeRole` against the S3/STS endpoint. The long-term secret exists only in login memory and is never stored.
3. The server issues a bounded temporary credential set (`AccessKeyId`, `SecretAccessKey`, `SessionToken`, `Expiration`). The long-term secret is not sent on later Console calls.
4. The browser uses the temporary credential set directly against S3/STS and the same-origin Admin API with SigV4. There is no Console credential proxy, SDK self-client, or second Console Cookie session.

Root-derived temporary credentials preserve owner authority only through an explicit typed root branch. Owner capability is intersected with any inline session policy using explicit Deny and positive-allow semantics across S3, Admin, and service-account operations. Root is never inserted into the IAM user map, and external or OIDC claims cannot create a root marker. Temporary and service-account credentials cannot mint further temporary credentials.

### Session storage and cleanup

- Native root owner temporary credentials are memory-only and are cleared on full document reload, restart, or session restore. A reload or restart requires signing in again.
- Native IAM and OIDC temporary credentials use `sessionStorage` only. Browser session restore may recover an unexpired non-root session.
- No SecretAccessKey or SessionToken is ever stored in persistent `localStorage` or `IndexedDB`. Persistent browser storage may contain only non-secret endpoint and UI preferences.
- Session keys are scoped by Console route and API/S3/STS endpoint. Long-term root secrets are never accepted from persisted storage.
- Browser state clears on exact logout, current-session `ExpiredToken` or `InvalidAccessKeyId`, timer expiry, malformed records, and deployment change.
- Expiry is checked before requests and on a timer, including when an idle tab becomes visible. A stale tab or response compares the full session identity before clearing or revoking so it cannot invalidate a newer login.
- Interactive logout snapshots the current credential, performs best-effort exact-self revocation over a signed request, and clears browser state in a `finally` block. A failed or offline revocation is reported honestly; expiry remains the final authorization bound.

### One lifetime rule

Native `AssumeRole` and direct `AssumeRoleWithWebIdentity` share one lifetime contract:

- Default is `3600` seconds.
- Accepted range is `900`–`43200` seconds.
- Out-of-range values are rejected with a typed error. There is no hidden clamp and no generic seven-day exception.
- An omitted WebIdentity duration means `3600` seconds, not the ID token's remaining lifetime. A direct modified client cannot exceed the same server-enforced bound.
- `OPENSTOR_CONSOLE_SESSION_DURATION` defaults to `3600` and accepts the same `900`–`43200` range. It is delivered to the frontend through the runtime bootstrap document.
- OIDC callback always supplies a bounded duration. The final expiry is the earlier of the configured duration and the validated ID-token expiry.
- Expired sessions require a new login; there is no silent long-term-key refresh.

### Active-session cap

`OPENSTOR_IAM_MAX_SESSIONS_PER_PARENT` defaults to `64` and is bounded to `1`–`1024`. It caps active, unexpired temporary credentials per parent across root, each native IAM parent, and each OIDC virtual parent, and applies equally to Console and generic STS API callers. Issuance counts authoritative active records while holding the parent mutation lock, purges expired entries before admission, and rejects issuance at the cap with a typed retryable limit error. It never evicts the oldest session or silently revokes unrelated clients. Exact and parent revocation free capacity immediately.

### Versioned identity, revocation, and distributed consistency

There is one versioned temporary-credential registry in the existing IAM identity and mapped-policy records; there is no Console session table or second credential store. Each identity records its credential kind, `ParentKind` (`root`, `iam`, `oidc`), `ParentEpoch`, a cryptographically random per-issuance `SessionGeneration` distinct from `SessionToken`, and OIDC provider ID/`ProviderRevision`/optional `sid`/issuance time where applicable. Missing required kind, epoch, or generation fields fail closed.

- All issuance, parent secret/status changes, parent deletion, and parent-wide revocation use parent-scoped distributed locks under the metadata namespace with a hashed parent key. Authorization of ordinary S3 requests does not take a distributed lock.
- Under the parent lock, the server re-reads the authoritative parent, revalidates the authenticated secret/current status, counts active children, persists the new child with the current epoch and a new generation, and rechecks before returning success.
- Root has one small epoch metadata record in the IAM configuration namespace, not another session registry. Secret rotation, disable, delete/recreate, and explicit incident revocation rotate the applicable epoch. OIDC provider configuration changes rotate `ProviderRevision`.
- Exact-self revocation uses `POST /openstor/admin/v3/revoke-tokens/self`. The target is derived from the authenticated STS credential and full session token, never a user-supplied access key. A non-admin session may revoke only itself.
- Parent/provider-wide revocation uses `POST /openstor/admin/v3/revoke-tokens/{provider}` with explicit scope. Cross-user scope requires broader Admin authorization: root scope, `iam` scope with a parent query or parent access key, or `oidc` scope with `providerId`.
- The revocation primitive deletes the exact identity and mapped policy, compensates partial writes, and invalidates both maps. Exact delete/compensation matches access key plus `SessionGeneration`, so delayed old messages cannot remove a successor even after access-key reuse under the same epoch.
- A dedicated peer-invalidation notification carries the access key, `SessionGeneration`, and applicable parent epoch/provider revision. Every peer purges that generation even if the durable object is already absent; regular users and service accounts are never removed by this path.
- Peer errors are aggregated with bounded timeout and retry, and local cleanup still succeeds when the durable record is absent. A cluster-complete revocation is reported only after peer acknowledgement; partial or failed revocation is never reported as cluster-wide success.
- On healthy synchronized peers, revocation and parent/provider changes invalidate matching sessions immediately. A partitioned peer that cannot obtain fresh authoritative IAM state may continue accepting an already cached, unexpired session until it reconnects and reconciles or the session expires. This is a bounded stale-acceptance window, not immediate global revocation. If a required authoritative lookup is attempted and its lock/read/quorum fails, authorization fails closed.
- Authentication rejects expired credentials immediately, independent of cleanup. Lazy and periodic cleanup delete expired identity and mapped-policy records from disk and both maps with logged, observable failures and retries. Startup never loads expired identities even if physical deletion failed. Physical reclamation is best-effort and observable; expiry is the hard security boundary.

## OIDC browser login

The management listener provides one native OIDC browser flow using the existing `identity_openid` provider configuration:

- Authorization Code with PKCE S256, random `state`, OIDC `nonce`, exact redirect matching, and a single-use expiring transaction bound to `OPENSTOR_CONSOLE_PUBLIC_URL`.
- The server performs the code exchange and validates the ID token signature, issuer, audience, `azp`, nonce, and time before calling the existing STS WebIdentity implementation. Direct `AssumeRoleWithWebIdentity` uses the same issuer/audience validation; a valid signature from a shared JWKS is not sufficient.
- The callback returns the temporary credential set once through a URL fragment that the browser immediately consumes and removes with `history.replaceState`. Raw ID tokens, refresh tokens, and client secrets never reach browser storage.
- External parent claims are ignored for owner or revocation authority. OIDC identities use a typed OIDC virtual parent derived from a collision-resistant issuer/client/subject namespace plus provider ID and `ProviderRevision`; a raw subject or `parent=root` cannot create owner authority or collide with a native parent.
- The OIDC callback redirect URL is `<OPENSTOR_CONSOLE_PUBLIC_URL>/openstor/console/api/oidc/callback`.
- Interactive logout performs signed exact-self revocation (`POST /openstor/admin/v3/revoke-tokens/self`) and local session cleanup only. RP-initiated logout is not implemented; IdP-initiated revocation is handled by Back-Channel Logout below.

### OIDC Back-Channel Logout 1.0

The implementation supports complete relying-party Back-Channel Logout 1.0:

- `POST /openstor/console/api/oidc/backchannel-logout/{provider}` accepts only `application/x-www-form-urlencoded` with a bounded body containing exactly one `logout_token`. It is public to the identity provider and authenticated by the Logout Token rather than a browser cookie or Admin signature, with strict rate and body limits.
- The Logout Token is validated as an ID-token-like JWT using the provider's trusted algorithms and JWKS: exact configured `iss`, `aud` containing the OpenStor client ID, valid `iat` and short-lived `exp`, required `jti`, an `events` JSON object containing `http://schemas.openid.net/event/backchannel-logout` whose value is also a JSON object, and no `nonce`. Unrecognized claims and event members remain allowed. `typ=logout+jwt` is accepted when present but not required. Null, scalar, array, or otherwise non-object event-member values are rejected before any revocation or replay commit.
- The token must contain `sub`, `sid`, or both. With `sub`, the server derives the same issuer/client/subject virtual parent used at issuance. With both, the values must match consistently. Unknown or already-revoked sessions are an idempotent success.
- Matching records are selected from the existing OIDC identity registry by validated provider plus the `sub`-derived virtual parent and/or `sid`, then filtered by the `iat` issuance-time predicate. Each selected record receives only the exact access-key plus `SessionGeneration` purge and peer-invalidation primitive. Back-Channel Logout never invokes parent/provider-wide revocation and never rotates `ParentEpoch` or `ProviderRevision`. A delayed logout cannot revoke a newer login, another subject, or a nonmatching `sid`.
- A bounded, expiring local `jti` replay cache reserves a logout in flight and commits only after peer invalidation succeeds; on partial failure the reservation is released so retries run. Cross-node replays remain idempotent through exact generation-matched purge. It is replay metadata, not another credential or session registry.
- The endpoint returns `200 OK` with `partial: false` only after local purge, peer invalidation and the replay commit succeed (and with `duplicate: true, partial: false` for idempotent retries of an already-committed `jti`). It returns `400 Bad Request` for an invalid request or Logout Token validation failure, and `405 Method Not Allowed` (`Allow: POST`) for non-POST requests. It returns `503 Service Unavailable` with `Retry-After: 1` and `partial: true` when a duplicate logout is still in progress, when local session purge fails transiently, or when peer invalidation fails partially (the peer-failure body also includes `peerErrors`; reservations are released and the replay marker is not committed so retries run). When the per-IP rate limit is exceeded, the endpoint returns `429 Too Many Requests` with `Retry-After: 1`. Every response uses `Cache-Control: no-store`. An internal partial failure is never reported as a successful cluster-wide revocation.
- A correctly signed logout for a previously trusted provider is still accepted after that provider is disabled so offboarding can revoke old sessions. That path never issues new credentials. Every historical validation profile (provider ID, issuer, client ID/audience, allowed algorithms, and JWKS) is retained until no identity issued under that revision can remain unexpired, plus the accepted Logout Token expiry/clock-skew window—at least **43200 seconds plus the token window** after each disable or revision. Recency or capacity eviction cannot shorten this retention. Historical profiles authorize revocation only, never issuance or current `ProviderRevision` authorization.

## Browser storage and CORS

Browser storage follows the session rules above: root temporary credentials are memory-only; IAM and OIDC temporary credentials use `sessionStorage` only; persistent storage contains no secrets. Browser expiry is checked before requests and on a timer, including visibility changes, and clears stale or malformed sessions.

S3/STS cross-origin requests from the Console are enabled only for the exact serialized `OPENSTOR_CONSOLE_PUBLIC_URL` origin:

- Non-loopback deployments require HTTPS. HTTP is allowed only when both Console and S3/STS public endpoints are validated literal-loopback URLs with their exact configured ports.
- Origin matching is exact. There is no wildcard, suffix match, `null` acceptance, or arbitrary origin reflection.
- Only the required S3/STS methods and the complete SDK/SigV4 request-header allowlist are allowed, including `Authorization`, `X-Amz-Date`, `X-Amz-Security-Token`, `X-Amz-Content-Sha256`, and required content/checksum/metadata/range/copy headers. Preflight `OPTIONS` returns `403 Forbidden` when the origin is unconfigured or mismatched or when any requested method or header is disallowed, and returns `204 No Content` echoing concrete allowed header names (expanding `x-amz-meta-*`, `x-amz-bucket-object-lock-*`, and `x-openstor-*` prefixes rather than literal wildcards).
- Only response headers consumed by the UI are exposed, including ETag/version/request/Object Lock headers plus concrete `x-amz-meta-*` and `x-amz-checksum-*` headers dynamically appended to `Access-Control-Expose-Headers` on non-preflight responses. Responses set `Vary: Origin` correctly.
- Credentialed cookie CORS is not enabled; Authorization-header SigV4 does not require cookie credentials.
- Admin and Console are same-origin on the management listener. The management listener has no S3 CORS middleware and serves no `/crossdomain.xml`.

## Supported and removed frontend features

The Console is forked from `rustfs/console` `v0.1.52` at commit `dea797f2e4e38a1295a9612aef96d7b9d3dacda7` and is maintained as an OpenStor-branded pure Next.js/React static frontend in the independent `openstor/console` repository. OpenStor does not adopt RustFS runtime modules or dependencies. Attribution, `LICENSE`, `NOTICE`, `CREDITS`, copyright headers, and source provenance are preserved.

Retained features include:

- Native root/IAM/OIDC login, bounded session lifecycle, and logout.
- Bucket and object browsing, upload/download, multipart upload, copy/rename/delete, and version history.
- IAM users, groups, policies, bindings, and service accounts.
- Bucket policy, versioning, lifecycle (expiration and transitions to a configured ILM remote tier), and standard S3 Object Lock (Governance/Compliance retention and Legal Hold). To manage rules, select **Lifecycle** in the sidebar, then select a bucket. Object Lock is configured separately in the bucket settings.
- Bucket notifications (Webhook `QueueConfiguration`), remote targets (ILM and replication), replication rules, `RestoreObject` on archived objects, and event hold on objects. Remote targets and replication require an erasure backend, and both source and destination buckets must have versioning enabled.
- Presigned sharing, ZIP/download, settings, and diagnostics supported by the OpenStor APIs.

Removed features and surfaces include license/enterprise pages, external KMS/KES/SSE, site replication/federation, vectors/table catalog, RustFS-only pool operations, migration workflows, Admin V4/V5 runtime or capability calls, and unsupported response schemas. Replication, ILM, and OpenStor event hold remain managed through the OpenStor CLI, Admin API, or S3 APIs rather than a Console page. The Console surfaces server S3/Admin error responses directly.

The frontend capability model comes from actual OpenStor Admin/S3 responses, not a RustFS feature flag. Console uses `/openstor/admin/v3/*` only.

## Deployment topology

Deploy one OpenStor server StatefulSet or server instance and enable the optional management listener with `--console-address` (and optional `--console-certs-dir`). Do not deploy a separate Console/Dashboard workload, image, sidecar, or backend bootstrap. In Kubernetes, the OpenStor Helm chart remains the single StatefulSet deployment. When replicas multiplied by pools is greater than one, expose the management listener through a dedicated Service pinned to pod 0 so OIDC transactions and browser management requests consistently reach one management listener; do not load-balance the management listener across arbitrary pods. The S3 listener keeps its normal Service and load-balancing topology. The management listener is separate from the S3 Service port and does not inherit S3 CORS or storage routes.

Preserve the configured public origins and TLS/proxy host semantics through any ingress. The management listener must see the configured public host and, for trusted-proxy termination, exactly one `X-Forwarded-Proto: https` from a trusted peer. S3/STS must be browser-reachable at `OPENSTOR_CONSOLE_S3_PUBLIC_URL`; Admin/Console must be reachable at `OPENSTOR_CONSOLE_PUBLIC_URL`.

## Build, embedding, and release provenance

The Console frontend builds as a Next.js static export with `basePath=/openstor/console` and produces `openstor-console-<tag>.zip` containing `index.html`, `provenance.json`, `sbom.json`, `THIRD_PARTY_NOTICES.txt`, `LICENSE`, `NOTICE`, `CREDITS`, and bundled font OFL texts under `licenses/`. OpenStor builds consume a pinned version, URL, and SHA-256 record for that archive; there is no floating `latest` input. Fetching validates SHA-256, safe archive members, expected files, and `index.html`; any failure stops the build. Assets are extracted into the generated embedded static directory and compiled into the server binary with `//go:embed all:static`.

Every platform build uses the same Console asset identity. The OpenStor release manifest and evidence record the Console source commit, source tag, and asset SHA-256. OpenStor and `openstor-cli` retain their own application release flows; the Console static asset identity is additional evidence, not a third runtime application or image. The separate Dashboard image, service deployment, and triple-runtime release gate are removed.

See [release verification](/topics/releasing/) for release evidence requirements and the [Docker Compose quickstart](/topics/quickstart/) for a local server with the embedded Console.
