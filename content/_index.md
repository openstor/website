+++
title = "OpenStor"
template = "index.html"
[extra]
body_class = "homepage"
sectionid = "homepage"

[extra.hero]
headings = ["S3-COMPATIBLE.", "OPEN SOURCE, FOREVER."]
subtitle = "OpenStor is an open source (Apache-2.0) S3-compatible object storage server written in Go. It supports single-node FS and multi-node distributed Erasure with multiple server pools, local encryption, IAM and OIDC, bucket versioning, lifecycle, replication, and persistent Webhook notifications."
button_text = "GET STARTED"
button_url = "/topics/"
secondary_button_text = "KUBERNETES & HELM"
secondary_button_url = "/topics/charts/"

[extra.release]
title = "OpenStor RELEASE.2026-12-15T19-14-38Z"
date = "December 15, 2026"
url = "https://github.com/openstor/openstor/releases"
highlights = [
  "FS and static-endpoint distributed Erasure with multiple server pools.",
  "IAM, OIDC, STS, service accounts, bucket versioning, object lock, lifecycle, replication, and Webhook notifications.",
  "Local master-key SSE-S3 and SSE-C encryption, plus a namespaced Helm chart for Kubernetes.",
  "Standalone OpenStor Migrator converts supported MinIO Erasure XL deployments to OSXL 1.0.",
]

[[extra.sidebar]]
title = "Documentation"
[[extra.sidebar.links]]
title = "Documentation by topic"
url = "/topics/"
[[extra.sidebar.links]]
title = "Kubernetes & Helm"
url = "/topics/charts/"
[[extra.sidebar.links]]
title = "Migration from MinIO"
url = "/topics/migrator/"
[[extra.sidebar.links]]
title = "Distributed Erasure"
url = "/topics/distributed/"
[[extra.sidebar.links]]
title = "CLI & SDK"
url = "/topics/cli-sdk/"
[extra.sidebar.more]
title = "All documentation"
url = "/topics/"

[[extra.sidebar]]
title = "Project repositories"
[[extra.sidebar.links]]
title = "openstor/openstor"
url = "https://github.com/openstor/openstor"
[[extra.sidebar.links]]
title = "openstor/charts"
url = "https://github.com/openstor/charts"
[[extra.sidebar.links]]
title = "openstor/migrator"
url = "https://github.com/openstor/migrator"
[[extra.sidebar.links]]
title = "openstor/openstor-cli"
url = "https://github.com/openstor/openstor-cli"
[[extra.sidebar.links]]
title = "openstor/openstor-sdk"
url = "https://github.com/openstor/openstor-sdk"
[extra.sidebar.more]
title = "All repos in the OpenStor GitHub organization"
url = "https://github.com/openstor"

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
+++

## Learn more

OpenStor can run as a **single-node FS** server or as a **multi-node distributed Erasure** cluster with **multiple server pools**. Erasure sets contain **4 to 16 drives**; objects are protected by parity shards and checksums and are grouped by erasure set rather than replicated to every node. Every node uses the same saved root credentials and the complete ordered endpoint list.

OpenStor supports **S3 API** clients, **AWS SigV4**, **versioning**, **Object Lock**, basic **lifecycle**, **RestoreObject**, **Native IAM and OIDC**, service accounts, **replication**, **ILM remote tiers**, local master-key **SSE-S3** and **SSE-C**, **Webhook bucket notifications**, and the **Admin** and **Console** management surfaces. High availability depends on how each node's drives are distributed across every erasure set.
