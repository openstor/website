+++
title = "OpenStor Server and Embedded Console Docker Compose Quickstart"
description = "Start the single OpenStor server with the embedded OpenStor Console locally using one Docker Compose command, a self-signed development CA, and a dedicated Console IAM user."
+++

This local-development quickstart runs one `ghcr.io/openstor/openstor` server container with the embedded [OpenStor Console](/topics/dashboard/) using Docker Compose. The same server process serves S3/STS on `https://localhost:9444` and the native management listener (Admin API, embedded Console, OIDC routes, and runtime bootstrap) on `https://localhost:9445`. It creates a local development CA, provisions a dedicated Console IAM user, and publishes all ports on `127.0.0.1` only. There is no separate dashboard service, binary, or image.

> This example uses self-signed certificates and broad local-development IAM permissions. Do not use it for production. For production deployments, use trusted TLS certificates and restricted per-user IAM policies.

## Download the example files

The stack uses these files together. Save them in one directory, keeping the `scripts/` subdirectory:

- [compose.full.yaml](/docs-assets/quickstart/console/compose.full.yaml)
- [.env.example](/docs-assets/quickstart/console/env.example) (served as `env.example`; save it as `.env.example`)
- [scripts/certs-init.sh](/docs-assets/quickstart/console/scripts/certs-init.sh)
- [scripts/iam-init.sh](/docs-assets/quickstart/console/scripts/iam-init.sh)
- [scripts/console-policy.json](/docs-assets/quickstart/console/scripts/console-policy.json)

```sh
mkdir -p openstor-quickstart/scripts
cd openstor-quickstart
curl -fsSLo compose.full.yaml https://openstor.dev/docs-assets/quickstart/console/compose.full.yaml
curl -fsSLo .env.example https://openstor.dev/docs-assets/quickstart/console/env.example
curl -fsSLo scripts/certs-init.sh https://openstor.dev/docs-assets/quickstart/console/scripts/certs-init.sh
curl -fsSLo scripts/iam-init.sh https://openstor.dev/docs-assets/quickstart/console/scripts/iam-init.sh
curl -fsSLo scripts/console-policy.json https://openstor.dev/docs-assets/quickstart/console/scripts/console-policy.json
chmod +x scripts/*.sh
```

## 1. Copy and edit the environment file

Replace both password placeholders with strong secrets. The initialization script rejects placeholders, short secrets, default credentials, and using the root user as the Console IAM user.

```sh
cp .env.example .env
openssl rand -hex 32
# Edit .env with OPENSTOR_ROOT_USER, OPENSTOR_ROOT_PASSWORD,
# CONSOLE_IAM_USER, and CONSOLE_IAM_SECRET.
```

`OPENSTOR_ROOT_USER` and `OPENSTOR_ROOT_PASSWORD` configure the server root credentials and are also used by the one-shot `iam-init` container to create the IAM policy and user over HTTPS. Browser login uses `CONSOLE_IAM_USER` and `CONSOLE_IAM_SECRET`, never root credentials.

## 2. Start the server and embedded Console with one command

```sh
docker compose -f compose.full.yaml up -d
```

Compose runs these services:

- `certs-init`: one-shot Alpine/OpenSSL container that generates the local development CA and server certificate in the persistent `certs` volume. Certificates include `DNS:localhost`, `IP:127.0.0.1`, and `DNS:openstor` subject alternative names. Re-running it keeps existing valid certificates.
- `openstor`: `ghcr.io/openstor/openstor:latest server` with HTTPS S3/STS on `https://localhost:9444`, the native management listener on `https://localhost:9445`, `--address ":9444"`, `--console-address ":9445"`, `--certs-dir /certs/server`, `OPENSTOR_CONSOLE_PUBLIC_URL=https://localhost:9445`, `OPENSTOR_CONSOLE_S3_PUBLIC_URL=https://localhost:9444`, persistent data, and root credentials from `.env`.
- `iam-init`: `ghcr.io/openstor/openstor-cli:latest` waiting for the HTTPS server, then upserting the `CONSOLE_IAM_POLICY` policy (`admin:*` plus `s3:*`, default `console-full-access`), converging `CONSOLE_IAM_USER` from `.env`, and attaching the policy idempotently.

Wait for `iam-init` and `certs-init` to finish and for the server to become ready:

```sh
docker compose -f compose.full.yaml ps
```

## 3. Trust the local CA and open the embedded Console

Export the development CA from the `certs` volume:

```sh
docker compose -f compose.full.yaml cp certs-init:/certs/ca.crt ./openstor-local-ca.crt
```

Import `openstor-local-ca.crt` as a trusted root certificate in your browser or OS certificate store (macOS Keychain, Windows certificate store, or your Linux browser/NSS store). Trust it only for local development and remove it when finished.

Open <https://localhost:9445/openstor/console/> and sign in with the `CONSOLE_IAM_USER` and `CONSOLE_IAM_SECRET` values from `.env`. Use the S3/STS endpoint at <https://localhost:9444> for S3 clients and the Admin API on <https://localhost:9445> for administrative automation; recipients of sharing links must also trust the development CA.

Stop the stack with `docker compose -f compose.full.yaml down`. Add `-v` to delete the named volumes, including server data and generated certificates. See the [OpenStor Console guide](/topics/dashboard/) for listener flags, authentication, session lifetime, CORS, and removed-feature documentation.
