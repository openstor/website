+++
title = "OpenStor 管理多用户快速入门指南"
description = "IAM 用户可以通过策略获得管理权限。管理操作使用 admin: 命名空间，而 S3 访问使用独立的 s3: 操作。本指南演示如何创建一个可管理用户及其策略的账号。"
+++

IAM 用户可以通过策略获得管理权限。管理操作使用 `admin:` 命名空间；S3 访问使用独立的 `s3:` 操作。本指南演示如何创建一个能够管理用户及其策略的账号。

## 先决条件

安装 [OpenStor](https://github.com/openstor/openstor/blob/main/README.md) 及当前版本的 [OpenStor CLI](https://github.com/openstor/openstor-cli)。Admin API 操作要求启动 OpenStor 时启用原生管理监听器，因为 S3 监听器从不提供 `/openstor/admin/v3/*`。纯 HTTP 本地使用请将两个监听器绑定到显式回环地址（通配地址的非 TLS 监听在未显式配置回环公共源时会拒绝非回环访问）。导出 `OPENSTOR_ROOT_USER` 与 `OPENSTOR_ROOT_PASSWORD` 后运行：

```sh
openstor server --address "127.0.0.1:9000" --console-address "127.0.0.1:9001" /data
```

然后用 `--admin-url` 配置管理员别名：

```sh
openstor-cli alias set myopenstor http://localhost:9000 "$OPENSTOR_ROOT_USER" "$OPENSTOR_ROOT_PASSWORD" --admin-url http://localhost:9001 --api S3v4 --path on
```

位置参数 URL（`http://localhost:9000`）为 S3/STS 端点，`--admin-url http://localhost:9001` 指向 `--console-address` 管理监听器（请替换为实际部署地址）。管理 URL 为根 URL，不包含 `/openstor/` 或 `/openstor/admin/v3`。需要时请分别配置 S3 与 Admin 的 CA 信任：S3 使用 `--ca`/`caFile`（`OPENSTOR_CLI_CA`/`OPENSTOR_CLI_CA_<alias>`），Admin 使用 `--admin-ca`/`adminCAFile`（`OPENSTOR_CLI_ADMIN_CA`/`OPENSTOR_CLI_ADMIN_CA_<alias>`），其优先级与故障关闭行为见 [CLI 端点 TLS 指南](/topics/zh-cn-cli-sdk/#cli-endpoint-ca)。两个端点绝不隐式继承彼此的 CA 信任。管理监听器使用 `--console-address` 与可选的 `--console-certs-dir`，提供 Admin API 与位于 `/openstor/console/` 的内嵌 [OpenStor Console](/topics/zh-cn-dashboard/)。OpenStor CLI 使用 OpenStor 的 `/openstor/admin/v3` API。

## 创建管理策略和用户

创建 `adminManageUser.json`：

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

`CreatePolicy` 允许上传策略，`AttachUserOrGroupPolicy` 允许附加策略。下一节中的策略命令同时需要这两项权限。允许创建并附加任意策略的账号可以授予广泛权限，请仅将这些能力委派给受信任的管理员。此示例不授予 S3 对象访问权限。

使用根别名创建该策略和用户，然后附加策略：

```sh
openstor-cli admin policy add myopenstor userManager adminManageUser.json
export OPENSTOR_TEST_ADMIN_PASSWORD="$(openssl rand -hex 32)"
# Save this password in your secret store before creating the account.
openstor-cli admin user add myopenstor admin1 "$OPENSTOR_TEST_ADMIN_PASSWORD"
openstor-cli admin policy set myopenstor userManager user=admin1
```

在另一个 Shell 中使用时，请从已保存的密钥中恢复 `OPENSTOR_TEST_ADMIN_PASSWORD`。

## 使用新的管理员账号

创建第二个别名并添加一个用户：

```sh
openstor-cli alias set myopenstor-admin1 http://localhost:9000 admin1 "$OPENSTOR_TEST_ADMIN_PASSWORD" --admin-url http://localhost:9001 --api S3v4 --path on
export OPENSTOR_TEST_USER_PASSWORD="$(openssl rand -hex 32)"
# Save this password in your secret store before creating the account.
openstor-cli admin user add myopenstor-admin1 user1 "$OPENSTOR_TEST_USER_PASSWORD"
```

参照[多用户指南](/topics/zh-cn-multi-user/#create-a-user-with-a-policy)创建策略文件，然后上传并附加该策略。例如，使用该指南中的 `getonly.json` 文件：

```sh
openstor-cli admin policy add myopenstor-admin1 user1policy getonly.json
openstor-cli admin policy set myopenstor-admin1 user1policy user=user1
```

`admin1` 可以使用 `openstor-cli admin user remove myopenstor-admin1 user1` 删除该用户。列举用户、管理用户组以及修改服务端配置需要从下方列表中授予额外权限。

## 支持的管理权限

权威列表以 [admin-action.go](https://github.com/openstor/openstor/blob/main/pkg/iam/policy/admin-action.go) 中的 `supportedAdminActions` 映射为准。当前源码树中可在策略里使用以下操作。

### 配置

- `admin:ConfigUpdate`

### 用户与服务账号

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

### 用户组

- `admin:AddUserToGroup`
- `admin:RemoveUserFromGroup`
- `admin:GetGroup`
- `admin:ListGroups`
- `admin:EnableGroup`
- `admin:DisableGroup`

### 策略

- `admin:CreatePolicy`
- `admin:DeletePolicy`
- `admin:GetPolicy`
- `admin:AttachUserOrGroupPolicy`
- `admin:ListUserPolicies`

### 诊断、修复与服务控制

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

### 存储桶配额与远程目标

- `admin:SetBucketQuota`
- `admin:GetBucketQuota`
- `admin:SetBucketTarget`
- `admin:GetBucketTarget`

### 完整管理访问权限

`admin:*` 授予所有管理操作权限，但不会自动授予 S3 对象访问权限。内置的 `consoleAdmin` 策略同时包含 `admin:*` 以及所有存储桶和对象上的 `s3:*`。仅在确实需要同时授予这两类访问权限时再附加该策略。

## 外部身份提供商

也可以通过为外部身份提供商签发的 STS（安全令牌服务）凭据所选定的策略来授予管理权限。在分配管理操作之前，请参阅 [STS 指南](/topics/zh-cn-sts/)以及对应提供商的具体配置。

## 延伸阅读

- [OpenStor 多用户指南](/topics/zh-cn-multi-user/)
- [OpenStor CLI 管理指南](https://github.com/openstor/openstor-cli/blob/main/docs/administration.md)
- [OpenStor 配置指南](/topics/zh-cn-config/)
