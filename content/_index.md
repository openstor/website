+++
title = "OpenStor"
template = "index.html"
[extra]
body_class = "homepage"
sectionid = "homepage"

[extra.hero]
eyebrow = "Open source S3-compatible object storage"
subtitle = "Erasure-coded object storage with IAM, OIDC, and multi-pool scale"
description = "OpenStor is an Apache-2.0 S3-compatible object storage server written in Go. Run a single-node FS server locally or a distributed Erasure cluster with 4–16 drive erasure sets, local encryption, IAM and OIDC, lifecycle, replication, and Webhook notifications."
primary_button_text = "Get Started"
primary_button_url = "/topics/quickstart/"
secondary_button_text = "Kubernetes & Helm"
secondary_button_url = "/topics/charts/"
tertiary_button_text = "View Docs"
tertiary_button_url = "/topics/"
badges = [
  "Apache-2.0",
  "S3 API + AWS SigV4",
  "4–16 drive erasure sets",
  "Local SSE-S3 / SSE-C",
  "Namespaced Helm chart",
  "MinIO migration path",
]

[extra.quickstart]
eyebrow = "Full-stack quickstart"
title = "Start OpenStor with the embedded Console using Docker Compose"
note = "Local development only: download compose.full.yaml, .env.example, and the init scripts from the quickstart, replace the secret placeholders, and trust the generated development CA. Published ports bind to 127.0.0.1 only."
command = '''cp .env.example .env  # set strong secrets in .env
docker compose -f compose.full.yaml up -d
docker compose -f compose.full.yaml cp certs-init:/certs/ca.crt ./openstor-local-ca.crt'''
endpoint_note = "Open https://localhost:9445/openstor/console/ after trusting the local CA · S3 https://localhost:9444 · Admin https://localhost:9445"
link_text = "Server + Console quickstart"
link_url = "/topics/quickstart/"
dashboard_link_text = "Console guide"
dashboard_link_url = "/topics/dashboard/"

[extra.release]
title = "Latest release"
heading = "What's new in this release"
description = "Erasure, security, Kubernetes, and migration release notes are published on GitHub."
link_text = "Explore releases"
link_url = "https://github.com/openstor/openstor/releases"

[[extra.release_cards]]
eyebrow = "Storage"
title = "Single-node FS and distributed Erasure"
description = "Static-endpoint distributed Erasure with multiple server pools. Objects are protected by parity shards and checksums inside 4–16 drive erasure sets."
link_text = "Distributed deployment"
link_url = "/topics/distributed/"

[[extra.release_cards]]
eyebrow = "Security & identity"
title = "IAM, OIDC, STS, and local encryption"
description = "Native IAM and OIDC, service accounts, temporary credentials, and local master-key SSE-S3 and SSE-C encryption."
link_text = "Encryption guide"
link_url = "/topics/security/"

[[extra.release_cards]]
eyebrow = "Kubernetes"
title = "Namespaced Helm chart"
description = "Deploys one StatefulSet, headless and client Services, and an optional PodDisruptionBudget. No CRDs, operator, or implicit bucket and user creation."
link_text = "Chart guide"
link_url = "/topics/charts/"

[extra.capabilities_intro]
eyebrow = "Capabilities"
title = "Core features for object storage workloads"
description = "From single-node FS to multi-pool Erasure, built for S3 operations."

[[extra.capabilities]]
eyebrow = "Erasure"
title = "Reed-Solomon object protection"
description = "Each object is written to one erasure set with data and parity shards plus HighwayHash checksums. Healing repairs missing or corrupt shards when enough healthy shards remain."
highlights = ["4–16 drives per set", "HighwayHash checksums"]
icon = "erasure"
link_text = "Read the erasure guide"
link_url = "/topics/erasure/"

[[extra.capabilities]]
eyebrow = "Interfaces"
title = "S3 API and native clients"
description = "Use any S3 client that supports AWS SigV4, including AWS CLI and SDKs and rclone, or the project CLI and Go SDK."
highlights = ["AWS SigV4", "openstor-cli + Go SDK"]
icon = "clients"
link_text = "CLI and SDK"
link_url = "/topics/cli-sdk/"

[[extra.capabilities]]
eyebrow = "Identity"
title = "IAM, OIDC, and STS"
description = "Native IAM and OIDC, service accounts, temporary credentials through STS, and multi-tenant isolation."
highlights = ["Native IAM + OIDC", "STS temporary credentials"]
icon = "identity"
link_text = "Identity guides"
link_url = "/topics/multi-user/"

[[extra.capabilities]]
eyebrow = "Operations"
title = "Metrics, health, and lifecycle"
description = "Prometheus metrics, liveness and cluster health probes, lifecycle and ILM, replication, Object Lock, quotas, and Webhook notifications."
highlights = ["Prometheus metrics", "Webhook notifications"]
icon = "operations"
link_text = "Operations guides"
link_url = "/topics/metrics/"

[extra.why_intro]
eyebrow = "Why OpenStor"
title = "Object storage with explicit failure domains"
description = "Open source control with predictable Erasure behavior and fail-closed configuration."

[[extra.why]]
title = "Apache-2.0 and written in Go"
description = "The server, CLI, and Go SDK are open source. Container images are built for Linux amd64 and arm64, and the server is available as a host binary."

[[extra.why]]
title = "Failure domains you can calculate"
description = "Reads need N−P healthy shards; writes normally need N−P, plus one when data and parity counts are equal. Plan redundancy per erasure set, not by deployment-wide node percentages."

[[extra.why]]
title = "Explicit, fail-closed configuration"
description = "Unknown configuration keys fail instead of being silently ignored. Topology comes from endpoint arguments, and the Helm chart rejects layouts the server cannot initialize."

[extra.kubernetes]
eyebrow = "Kubernetes"
title = "Namespaced Helm chart, not an operator"
description = "Deploy OpenStor on Kubernetes with a StatefulSet and static endpoint topology. The chart requires Kubernetes 1.27+, Helm 3+, and a StorageClass that provisions one PersistentVolume per drive."

[[extra.kubernetes_cards]]
title = "Topology"
description = "server.replicas, server.pools, and server.drivesPerNode render endpoint arguments; the chart fails closed on invalid erasure set layouts."

[[extra.kubernetes_cards]]
title = "Storage"
description = "Each drive gets a PersistentVolumeClaim. The StatefulSet sets persistentVolumeClaimRetentionPolicy using Kubernetes 1.27 or later."

[[extra.kubernetes_cards]]
title = "TLS and domain access"
description = "tls.enabled mounts certificates from a Secret and server.domain sets OPENSTOR_DOMAIN for virtual-host-style bucket access."

[[extra.kubernetes_cards]]
title = "Day-2 changes"
description = "StatefulSet updateStrategy is OnDelete. Restart pods deliberately as a maintenance operation after confirming quorum."

[extra.kubernetes_cta]
title = "Local, multi-pool, and production paths"
description = "Start with the chart guide for root credentials, persistence, TLS, domain access, upgrades, and expansion."
primary_text = "Read the chart guide"
primary_url = "/topics/charts/"
secondary_text = "Kubernetes overview"
secondary_url = "/topics/kubernetes/"

[extra.documentation]
eyebrow = "Documentation"
title = "Operational guides for developers and operators"
description = "Guides cover installation, deployment topology, security, bucket features, and day-2 operations."

[[extra.documentation_cards]]
title = "Documentation"
description = "Operational guides for Docker, Erasure, distributed deployments, IAM, encryption, lifecycle, replication, metrics, and more."
button_text = "Documentation by topic"
button_url = "/topics/"

[[extra.documentation_cards]]
title = "Kubernetes & Helm"
description = "Install the namespaced Helm chart, plan pools and drives, configure TLS and domain access, and expand capacity safely."
button_text = "Read the chart guide"
button_url = "/topics/charts/"

[[extra.documentation_cards]]
title = "Migration"
description = "Move supported MinIO Erasure XL deployments to OpenStor OSXL 1.0 with the standalone migrator and its fail-closed safety checks."
button_text = "Migration guide"
button_url = "/topics/migrator/"

[[extra.documentation_cards]]
title = "CLI & SDK"
description = "Manage buckets and objects with openstor-cli or the OpenStor Go SDK, and connect any S3-compatible client."
button_text = "CLI & SDK"
button_url = "/topics/cli-sdk/"

[[extra.documentation_cards]]
title = "OpenStor Console"
description = "Use the embedded browser Console served by the single OpenStor server management listener, with browser-direct STS, OIDC PKCE, exact-origin CORS, and bounded sessions."
button_text = "Console guide"
button_url = "/topics/dashboard/"

[extra.cta]
title = "Ready to run OpenStor?"
description = "Start locally with the server + embedded Console Docker Compose quickstart, then explore the documentation and source on GitHub."
primary_text = "Get Started"
primary_url = "/topics/quickstart/"
secondary_text = "View on GitHub"
secondary_url = "https://github.com/openstor/openstor"
+++
