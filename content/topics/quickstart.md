+++
title = "OpenStor + Dashboard Docker Compose Quickstart"
description = "Start the OpenStor server and OpenStor Dashboard locally with one Docker Compose command, a self-signed development CA, and a dedicated dashboard IAM user."
+++

This local-development quickstart runs the OpenStor server and [OpenStor Dashboard](/topics/dashboard/) together with Docker Compose. It creates a local development CA, serves HTTPS S3 and Admin endpoints, provisions a dedicated dashboard IAM user, and publishes all ports on `127.0.0.1` only.

> This example uses self-signed certificates and broad local-development IAM permissions. Do not use it for production. For production deployments, use trusted TLS certificates and restricted per-user IAM policies. The canonical example files live in [`deploy/`](https://github.com/openstor/dashboard/tree/main/deploy); the downloads below are byte-identical copies.

## Download the example files

The stack uses these files together. Save them in one directory, keeping the `scripts/` subdirectory:

- [compose.full.yaml](/docs-assets/quickstart/dashboard/compose.full.yaml)
- [.env.example](/docs-assets/quickstart/dashboard/env.example) (served as `env.example`; save it as `.env.example`)
- [scripts/certs-init.sh](/docs-assets/quickstart/dashboard/scripts/certs-init.sh)
- [scripts/iam-init.sh](/docs-assets/quickstart/dashboard/scripts/iam-init.sh)
- [scripts/dashboard-policy.json](/docs-assets/quickstart/dashboard/scripts/dashboard-policy.json)

```sh
mkdir -p openstor-quickstart/scripts
cd openstor-quickstart
curl -fsSLo compose.full.yaml https://openstor.dev/docs-assets/quickstart/dashboard/compose.full.yaml
curl -fsSLo .env.example https://openstor.dev/docs-assets/quickstart/dashboard/env.example
curl -fsSLo scripts/certs-init.sh https://openstor.dev/docs-assets/quickstart/dashboard/scripts/certs-init.sh
curl -fsSLo scripts/iam-init.sh https://openstor.dev/docs-assets/quickstart/dashboard/scripts/iam-init.sh
curl -fsSLo scripts/dashboard-policy.json https://openstor.dev/docs-assets/quickstart/dashboard/scripts/dashboard-policy.json
chmod +x scripts/*.sh
```

## 1. Copy and edit the environment file

Replace both password placeholders with strong secrets. The initialization script rejects placeholders, short secrets, default credentials, and using the root user as the dashboard user.

```sh
cp .env.example .env
openssl rand -hex 32
# Edit .env with OPENSTOR_ROOT_USER, OPENSTOR_ROOT_PASSWORD,
# DASHBOARD_IAM_USER, and DASHBOARD_IAM_SECRET.
```

`OPENSTOR_ROOT_USER` and `OPENSTOR_ROOT_PASSWORD` are used only by the one-shot `iam-init` container to create the IAM policy and user over HTTPS. Browser login uses `DASHBOARD_IAM_USER` and `DASHBOARD_IAM_SECRET`, never root credentials.

## 2. Start the full stack with one command

```sh
docker compose -f compose.full.yaml up -d
```

Compose runs these services:

- `certs-init`: one-shot Alpine/OpenSSL container that generates the local development CA and server/dashboard certificates in the persistent `certs` volume. Certificates include `DNS:localhost`, `IP:127.0.0.1`, `DNS:openstor`, and `DNS:dashboard` subject alternative names. Re-running it keeps existing valid certificates.
- `openstor`: `ghcr.io/openstor/openstor:latest server` with HTTPS S3 on `https://localhost:9444`, HTTPS Admin on `https://localhost:9445`, `--address ":9444"`, `--admin-address ":9445"`, `--certs-dir /certs/server`, persistent data, and root credentials from `.env`.
- `iam-init`: `ghcr.io/openstor/openstor-cli:latest` waiting for the HTTPS server, then upserting the `DASHBOARD_IAM_POLICY` policy (`admin:*` plus `s3:*`, default `dashboard-full-access`), converging `DASHBOARD_IAM_USER` from `.env`, and attaching the policy idempotently.
- `dashboard`: `ghcr.io/openstor/dashboard:latest --auth-mode native` with `--s3-url https://openstor:9444`, `--admin-url https://openstor:9445`, `--s3-ca /certs/ca.crt`, `--admin-ca /certs/ca.crt`, `--public-url https://localhost:9443`, browser listener `0.0.0.0:9443` published as `127.0.0.1:9443`, `--tls-cert /certs/dashboard/tls.crt`, `--tls-key /certs/dashboard/tls.key`, and `--data-dir /data`.

`compose.full.yaml` enables the full feature set with `--allow-writes`, `--allow-sharing`, and `--share-url https://localhost:9444`. To run the Dashboard read-only, remove those three flags from the `dashboard` command before starting; the Dashboard is read-only by default and sharing requires an explicit `--share-url`.

Wait for `iam-init` and `certs-init` to finish and for the server and dashboard to become ready:

```sh
docker compose -f compose.full.yaml ps
```

## 3. Trust the local CA and open the Dashboard

Export the development CA from the `certs` volume:

```sh
docker compose -f compose.full.yaml cp certs-init:/certs/ca.crt ./openstor-local-ca.crt
```

Import `openstor-local-ca.crt` as a trusted root certificate in your browser or OS certificate store (macOS Keychain, Windows certificate store, or your Linux browser/NSS store). Trust it only for local development and remove it when finished.

Open <https://localhost:9443> and sign in with the `DASHBOARD_IAM_USER` and `DASHBOARD_IAM_SECRET` values from `.env`. Use the S3 endpoint at <https://localhost:9444> for S3 clients and the Admin endpoint at <https://localhost:9445> for administrative APIs; recipients of sharing links must also trust the development CA.

Stop the stack with `docker compose -f compose.full.yaml down`. Add `-v` to delete the named volumes, including server data, dashboard settings, and generated certificates. See the [OpenStor Dashboard guide](/topics/dashboard/) for all dashboard flags and authentication profiles.
