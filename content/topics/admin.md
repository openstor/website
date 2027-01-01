+++
title = "OpenStor Admin Multi-user Quickstart Guide"
description = "An IAM user can receive administration permissions through a policy. Administration actions use the admin: namespace; S3 access uses separate s3: actions. This guide creates an..."
+++

An IAM user can receive administration permissions through a policy. Administration actions use the `admin:` namespace; S3 access uses separate `s3:` actions. This guide creates an account that can manage users and their policies.

## Prerequisites

Install [OpenStor](https://github.com/openstor/openstor/blob/main/README.md) and the current [OpenStor CLI](https://github.com/openstor/openstor-cli). Start OpenStor with the native management listener enabled, because the S3 listener on port 9000 never serves `/openstor/admin/v3/*`. For a local plain-HTTP setup, bind both listeners to explicit loopback addresses (wildcard HTTP listeners without explicit loopback public URLs fail closed on non-loopback interfaces). With `OPENSTOR_ROOT_USER` and `OPENSTOR_ROOT_PASSWORD` exported, run:

```sh
openstor server --address "127.0.0.1:9000" --console-address "127.0.0.1:9001" /data
```

Then configure an administrator alias with `--admin-url`:

```sh
openstor-cli alias set myopenstor http://localhost:9000 "$OPENSTOR_ROOT_USER" "$OPENSTOR_ROOT_PASSWORD" --admin-url http://localhost:9001 --api S3v4 --path on
```

The positional URL (`http://localhost:9000`) is the S3/STS endpoint, while `--admin-url http://localhost:9001` points to the `--console-address` management listener (using your actual deployment addresses). Management URLs are root URLs without `/openstor/` or `/openstor/admin/v3`. Configure S3 and Admin CA trust independently when needed: S3 uses `--ca`/`caFile` (`OPENSTOR_CLI_CA`/`OPENSTOR_CLI_CA_<alias>`), and Admin uses `--admin-ca`/`adminCAFile` (`OPENSTOR_CLI_ADMIN_CA`/`OPENSTOR_CLI_ADMIN_CA_<alias>`) with the precedence and fail-closed behavior described in the [CLI endpoint TLS guidance](/topics/cli-sdk/#cli-endpoint-ca). The two endpoints never implicitly inherit CA trust from each other. The management listener uses `--console-address` and optional `--console-certs-dir`; it serves the Admin API and the embedded [OpenStor Console](/topics/dashboard/) at `/openstor/console/`. OpenStor CLI uses the OpenStor `/openstor/admin/v3` API.

## Create the administration policy and user

Create `adminManageUser.json`:

```sh
cat > adminManageUser.json <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Action": [
        "admin:CreateUser",
        "admin:DeleteUser",
        "admin:CreatePolicy",
        "admin:AttachUserOrGroupPolicy"
      ],
      "Effect": "Allow"
    }
  ]
}
EOF
```

`CreatePolicy` permits uploading policies and `AttachUserOrGroupPolicy` permits attaching them. Both are required for the policy commands in the next section. An account allowed to create and attach arbitrary policies can grant broad permissions; only delegate these capabilities to trusted administrators. This example does not grant S3 object access.

Use the root alias to create the policy and user, then attach the policy:

```sh
openstor-cli admin policy add myopenstor userManager adminManageUser.json
export OPENSTOR_TEST_ADMIN_PASSWORD="$(openssl rand -hex 32)"
# Save this password in your secret store before creating the account.
openstor-cli admin user add myopenstor admin1 "$OPENSTOR_TEST_ADMIN_PASSWORD"
openstor-cli admin policy set myopenstor userManager user=admin1
```

Restore `OPENSTOR_TEST_ADMIN_PASSWORD` from the saved value when using another shell.

## Use the new administrator account

Create a second alias and a user:

```sh
openstor-cli alias set myopenstor-admin1 http://localhost:9000 admin1 "$OPENSTOR_TEST_ADMIN_PASSWORD" --admin-url http://localhost:9001 --api S3v4 --path on
export OPENSTOR_TEST_USER_PASSWORD="$(openssl rand -hex 32)"
# Save this password in your secret store before creating the account.
openstor-cli admin user add myopenstor-admin1 user1 "$OPENSTOR_TEST_USER_PASSWORD"
```

Create a policy file using the [multi-user guide](/topics/multi-user/#create-a-user-with-a-policy), then upload and attach it. For example, using the `getonly.json` file from that guide:

```sh
openstor-cli admin policy add myopenstor-admin1 user1policy getonly.json
openstor-cli admin policy set myopenstor-admin1 user1policy user=user1
```

`admin1` can delete this user with `openstor-cli admin user remove myopenstor-admin1 user1`. Listing users, managing groups and changing server configuration require additional permissions from the list below.

## Supported administration permissions

The authoritative list is the `supportedAdminActions` map in [admin-action.go](https://github.com/openstor/openstor/blob/main/pkg/iam/policy/admin-action.go). The following actions can be used in policies in the current source tree.

### Configuration

- `admin:ConfigUpdate`

### Users and service accounts

- `admin:CreateUser`
- `admin:DeleteUser`
- `admin:ListUsers`
- `admin:EnableUser`
- `admin:DisableUser`
- `admin:GetUser`
- `admin:CreateServiceAccount`
- `admin:UpdateServiceAccount`
- `admin:RemoveServiceAccount`
- `admin:ListServiceAccounts`

### Groups

- `admin:AddUserToGroup`
- `admin:RemoveUserFromGroup`
- `admin:GetGroup`
- `admin:ListGroups`
- `admin:EnableGroup`
- `admin:DisableGroup`

### Policies

- `admin:CreatePolicy`
- `admin:DeletePolicy`
- `admin:GetPolicy`
- `admin:AttachUserOrGroupPolicy`
- `admin:ListUserPolicies`

### Diagnostics, healing and service control

- `admin:ServerInfo`
- `admin:StorageInfo`
- `admin:DataUsageInfo`
- `admin:TopLocksInfo`
- `admin:OBDInfo`
- `admin:Profiling`
- `admin:ServerTrace`
- `admin:ConsoleLog`
- `admin:BandwidthMonitor`
- `admin:KMSKeyStatus`
- `admin:Heal`
- `admin:ServiceRestart`
- `admin:ServiceStop`

### Bucket quotas and remote targets

- `admin:SetBucketQuota`
- `admin:GetBucketQuota`
- `admin:SetBucketTarget`
- `admin:GetBucketTarget`

### Full administration access

`admin:*` grants all administration operations, without independently granting S3 object access. The built-in `consoleAdmin` policy combines `admin:*` with `s3:*` on all buckets and objects. Attach it only when both kinds of access are intended.

## External identity providers

Administration permissions can also be granted through policies selected for STS credentials issued by an external identity provider. See the [STS guide](/topics/sts/) and the provider-specific configuration before assigning administration actions.

## Explore Further

- [OpenStor multi-user guide](/topics/multi-user/)
- [OpenStor CLI administration guide](https://github.com/openstor/openstor-cli/blob/main/docs/administration.md)
- [OpenStor configuration guide](/topics/config/)
