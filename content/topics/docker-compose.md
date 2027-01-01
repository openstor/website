+++
title = "Deploy OpenStor on Docker Compose"
description = "Docker Compose allows defining and running single host, multi-container Docker applications."
+++

Docker Compose allows defining and running single host, multi-container Docker applications.

For a local-development OpenStor server with the embedded [OpenStor Console](/topics/dashboard/), HTTPS S3/STS and management endpoints, a generated development CA, and Console IAM provisioning, use the [Docker Compose quickstart](/topics/quickstart/). The distributed example below starts OpenStor server instances behind Nginx.

With Compose, you use a Compose file to configure OpenStor services. Then, using a single command, you can create and launch all the Distributed OpenStor instances from your configuration. Distributed OpenStor instances will be deployed in multiple containers on the same host. This is a great way to set up development, testing, and staging environments, based on Distributed OpenStor.

Set `OPENSTOR_ROOT_USER` and `OPENSTOR_ROOT_PASSWORD` explicitly before rendering
or deploying the example. Use your own credentials and pin a reviewed image tag
or digest for persistent deployments. The secrets-based Swarm example reads
`/run/secrets/access_key` and `/run/secrets/secret_key` through the `_FILE` variables.
These are example topologies; validate quorum and networking for your deployment.

## 1. Prerequisites

* Familiarity with [Docker Compose](https://docs.docker.com/compose/overview/).
* Docker installed on your machine. Download the relevant installer from [here](https://www.docker.com/community-edition#/download).

## 2. Run Distributed OpenStor on Docker Compose

To deploy Distributed OpenStor on Docker Compose, please download [docker-compose.yaml](/docs-assets/orchestration/docker-compose/docker-compose.yaml) and [nginx.conf](/docs-assets/orchestration/docker-compose/nginx.conf) to your current working directory. Note that Docker Compose pulls the OpenStor Docker image, so there is no need to explicitly download OpenStor binary. Then run one of the below commands

### GNU/Linux and macOS

```sh
docker-compose pull
docker-compose up
```

### Windows

```sh
docker-compose.exe pull
docker-compose.exe up
```

The example publishes Nginx port `9000` on all host interfaces by default (`"9000:9000"`, reachable locally at `http://127.0.0.1:9000`), load-balancing S3 across four OpenStor server instances, and enables `--console-address ":9001"` on every server so the embedded [OpenStor Console](/topics/dashboard/) is available by default at `http://127.0.0.1:9001/openstor/console/`. Only `openstor1` publishes the management listener to host loopback (`127.0.0.1:9001:9001`), giving browser sessions, OIDC transactions, and Admin API calls one fixed management endpoint while S3 traffic keeps the Nginx load-balanced topology. Change the Nginx port mapping to `"127.0.0.1:9000:9000"` if you want S3 bound to host loopback only. The default `OPENSTOR_CONSOLE_PUBLIC_URL` and `OPENSTOR_CONSOLE_S3_PUBLIC_URL` are the matching literal loopback origins; override both with HTTPS origins and configure trusted proxies or direct TLS when exposing the Console beyond local loopback. Verify access with [OpenStor CLI](https://github.com/openstor/openstor-cli#readme); configure its actual S3/Admin URLs and independent CA settings when ports, TLS, or proxies differ.

### Notes

* By default the Docker Compose file uses the Docker image for latest OpenStor server release. You can change the image tag to pull a specific [OpenStor Docker image](https://github.com/orgs/openstor/packages/container/package/openstor).

* There are 4 openstor distributed instances created by default. You can add more OpenStor services (up to total 16) to your OpenStor Compose deployment. To add a service
  * Replicate a service definition and change the name of the new service appropriately.
  * Update the command section in each service.
  * Add a new OpenStor server instance to the upstream directive in the Nginx configuration file.

  Read more about distributed OpenStor [here](/topics/distributed/).

### Explore Further
- [Overview of Docker Compose](https://docs.docker.com/compose/overview/)
- [OpenStor Docker Quickstart Guide](https://github.com/openstor/openstor#docker)
- [Deploy OpenStor on Docker Swarm](/topics/docker-swarm/)
- [OpenStor Erasure Code QuickStart Guide](/topics/erasure/)
