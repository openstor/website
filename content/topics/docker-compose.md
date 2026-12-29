+++
title = "Deploy OpenStor on Docker Compose"
description = "Docker Compose allows defining and running single host, multi-container Docker applications."
+++

Docker Compose allows defining and running single host, multi-container Docker applications.

For a local-development full-stack server plus [OpenStor Dashboard](/topics/dashboard/) stack with HTTPS S3/Admin endpoints, a generated development CA, and dashboard IAM provisioning, use the [Docker Compose full-stack quickstart](/topics/quickstart/). The distributed example below starts only OpenStor server instances behind Nginx.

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

The example exposes the S3 endpoint at `http://127.0.0.1:9000`, with four OpenStor server instances behind Nginx. Verify access with [OpenStor CLI](https://github.com/openstor/openstor-cli#readme). Browser access uses the standalone [OpenStor Dashboard](/topics/dashboard/) over HTTPS, not this S3 port; the server has no embedded web UI. If your deployment separates Admin traffic with `--admin-address` (and optional `--admin-certs-dir`), preserve its proxy mapping and configure OpenStor CLI's actual S3/Admin URLs and independent CA settings. The Admin listener is not a browser UI.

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
