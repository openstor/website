+++
title = "Object Lock and Immutability Guide"
description = "Configure OpenStor Object Lock: fixed GOVERNANCE/COMPLIANCE retention, legal hold, dynamic event-hold retention, bucket defaults, deletion enforcement, IAM conditions, and replication behavior."
+++

OpenStor Object Lock provides WORM (write once, read many) protection for object
versions. A bucket can be created with Object Lock enabled (which also enables
versioning), and each version can carry fixed retention, legal hold, and event
hold. Object Lock enforcement applies to deletes and overwrites across ordinary,
bulk, and lifecycle paths; storage support is limited to erasure-coded
deployments.

## Fixed retention and legal hold

A bucket Object Lock configuration can set a default retention mode
(`GOVERNANCE` or `COMPLIANCE`) and a default fixed retention duration, an event
hold default, or both. The bucket must have Object Lock enabled at creation.
Objects inherit bucket defaults when the request carries no Object Lock headers;
**any Object Lock request header suppresses inheritance of the entire bucket
default**.

Set a governance default retention of one day:

```sh
openstor-cli retention set local/mybucket --default --mode governance --duration 1d
```

Set fixed retention or legal hold on an object version:

```sh
openstor-cli retention set local/mybucket/object --mode governance --duration 30d
openstor-cli retention set local/mybucket/object --legal-hold on
```

S3 requests use `x-amz-object-lock-mode` with
`x-amz-object-lock-retain-until-date`, and `x-amz-object-lock-legal-hold` for
legal hold. Legal hold is independent of retention and blocks deletion until it
is explicitly removed. `GOVERNANCE` retention may be shortened or bypassed only
with `s3:BypassGovernanceRetention`; it may be extended or upgraded to
`COMPLIANCE` with the required permissions. `COMPLIANCE` retention cannot be
shortened, bypassed, or deleted until the retain-until date expires.
`OPENSTOR_NTP_SERVER` can supply a remote time source when system time is not
desired.

## Event hold (variable event-based retention)

Event hold adds dynamic retention that can be extended as events occur. It is
separate from, and layers on top of, fixed retention and legal hold.

### Configuration and headers

Bucket `<DefaultRetention>` may contain `Mode` plus fixed `Days`/`Years`, or
`Mode` plus `<DefaultEventHold><Days|Years>...</Days|Years></DefaultEventHold>`,
or both. Object `<Retention>` gains `EventHold` and `EventHoldDuration`. Request
headers are:

- `x-amz-object-lock-event-hold: ON|OFF`
- `x-amz-object-lock-event-hold-duration-days`
- `x-amz-object-lock-event-hold-duration-years`

Validation rules:

- `ON` requires a retention mode (`GOVERNANCE` or `COMPLIANCE`) and exactly one
  positive duration: 1–36,500 days or 1–100 years. Supplying both units, a zero
  value, or a value above those bounds fails. With an explicit retain-until
  date, the date must not precede the computed floor.
- `OFF` accepts no new duration. It either releases an active ON hold or sets
  an explicit fixed retain-until date with a mode. An `OFF` request without a
  release target or fixed date fails.
- Any Object Lock request header suppresses bucket-default inheritance; defaults
  are never merged field by field. An event-only bucket default is valid without
  fixed days/years.
- Years convert to days for policy and floor calculations as 1 year = 365 days
  (no leap-year count).

Put an object under an event hold with a fixed governance floor:

```sh
openstor-cli cp ./event.dat local/mybucket/event.dat \
  --retention-mode governance --retention-duration 30d \
  --event-hold on --event-hold-duration 7d
```

Set or combine bucket defaults (fixed and/or event hold):

```sh
openstor-cli retention set local/mybucket --default \
  --mode governance --duration 30d --event-hold-duration 7d
openstor-cli retention info local/mybucket --default
```

Release an event hold (or set fixed retention plus event hold) on a version:

```sh
openstor-cli retention set local/mybucket/event.dat --event-hold off --version-id <version-id>
openstor-cli retention info local/mybucket/event.dat --version-id <version-id>
```

### Dynamic state machine

The authoritative state is persisted as versioned JSON metadata in
`X-OpenStor-Internal-s3-event-hold-v1` (mode, ON/OFF state, duration, optional
explicit minimum date, release time, and a high-water retain-until date). The
internal key is never emitted directly by responses; GET/HEAD and retention
reads compute effective output only after `s3:GetObjectRetention` authorization.

- While `ON`, the effective retain-until date is
  `max(explicit minimum, previous high-water, now + duration)`. Shortening the
  duration cannot move the date backwards; extending it advances the high-water
  date. Reads are side-effect-free.
- An `ON -> ON` update is atomic under the per-version retention lock: it first
  evaluates the old configuration to persist its effective high-water date, then
  applies the new duration.
- `ON -> OFF` computes the final fixed date as
  `max(explicit minimum, previous high-water, release time + stored duration)`
  and stores `OFF` with the release time. `OFF` never accepts a new duration.
- `OFF -> ON` clears stale released high-water state, carries the prior
  fixed/final date as the explicit minimum, and requires mode and duration.
- Bucket default event hold is inherited only when no Object Lock headers are
  supplied. Explicit headers or self-copy preservation use the authoritative
  state instead of re-inheriting a different default.

### Enforcement, policy, and replication

All deletion and overwrite paths enforce active event hold and legal hold,
including single/bulk delete, overwrite protection, multipart completion, and
lifecycle expiry. Fixed `GOVERNANCE` rules allow authorized bypass; `COMPLIANCE`
cannot be bypassed. Delete markers behave like fixed retention rules.

IAM policy condition keys are `s3:object-lock-event-hold` (`ON` or `OFF`) and
`s3:object-lock-event-hold-duration-days`. Values come from authoritative request
headers/XML or, when defaults are inherited, the applied default values; years
convert as 1 year = 365 days. `s3:PutObjectRetention` and
`s3:BypassGovernanceRetention` still govern retention changes, and deletion paths
still require their delete permissions.

Replication carries event-hold state only through authenticated
`X-OpenStor-Source-*` replication fields, requires Object Lock on the destination,
and does not expose internal metadata as HTTP headers. A source release
replicates through the dedicated authenticated retention update; the destination
computes its own final date from destination time, stored duration, and existing
floors rather than copying stale source timestamps. Metadata-only replication
compares event-hold state explicitly. SSE-C background replication remains
unsupported.

## Related

- [S3 API compatibility](/topics/s3-api-compatibility/)
- [Bucket versioning](/topics/versioning/)
- [Bucket replication](/topics/replication/)
- [IAM and bucket policies](/topics/multi-user/)
- [CLI and SDK](/topics/cli-sdk/)
- [OpenStor CLI README](https://github.com/openstor/openstor-cli#readme)
- Sources: [event-hold model](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/pkg/bucket/object/lock/event_hold.go)
  and [Object Lock metadata](https://github.com/openstor/openstor/blob/d435b92230d65a65942202e1be2671ec27e9dd9b/pkg/bucket/object/lock/lock.go).
