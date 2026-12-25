+++
title = "OpenStor 日志快速入门指南"
description = "本文档说明如何配置 OpenStor 服务器将日志输出到不同的日志目标。"
+++

本文档说明如何配置 OpenStor 服务器将日志输出到不同的日志目标。

## 日志目标
OpenStor 当前支持两种目标类型：

- console
- http

### 控制台目标
控制台目标始终开启，且无法禁用。

### HTTP 目标
HTTP 目标会以 JSON 格式将日志发送到通用 HTTP 端点，默认处于关闭状态。要启用 HTTP 目标日志，需要使用 `openstor-cli admin config set` 命令更新 OpenStor 服务器配置。

假设 `openstor-cli` 已完成[配置](https://github.com/openstor/openstor-cli#readme)：
```
openstor-cli admin config get myopenstor/ logger_webhook
logger_webhook:name1 auth_token="" endpoint=""
```

```
openstor-cli admin config set myopenstor logger_webhook:name1 auth_token="" endpoint="http://endpoint:port/path"
openstor-cli admin service restart myopenstor
```

注意：`http://endpoint:port/path` 是用于示意 URL 格式的占位符，请根据你的实际配置进行修改。

OpenStor 也支持通过环境变量配置 HTTP 目标日志，如下所示；此设置会覆盖 OpenStor 服务器配置中的端点设置。
```
export OPENSTOR_LOGGER_WEBHOOK_ENABLE_target1="on"
export OPENSTOR_LOGGER_WEBHOOK_AUTH_TOKEN_target1="token"
export OPENSTOR_LOGGER_WEBHOOK_ENDPOINT_target1=http://localhost:8080/openstor/logs
openstor server /mnt/data
```

## 审计日志目标
假设 `openstor-cli` 已完成[配置](https://github.com/openstor/openstor-cli#readme)：
```
openstor-cli admin config get myopenstor/ audit_webhook
audit_webhook:name1 enable=off endpoint= auth_token= client_cert= client_key=
```

```
openstor-cli admin config set myopenstor audit_webhook:name1 auth_token="" endpoint="http://endpoint:port/path"
openstor-cli admin service restart myopenstor
```

注意：`http://endpoint:port/path` 是用于示意 URL 格式的占位符，请根据你的实际配置进行修改。

OpenStor 也支持通过环境变量配置 HTTP 目标审计日志，如下所示；此设置会覆盖 OpenStor 服务器配置中的端点设置。
```
export OPENSTOR_AUDIT_WEBHOOK_ENABLE_target1="on"
export OPENSTOR_AUDIT_WEBHOOK_AUTH_TOKEN_target1="token"
export OPENSTOR_AUDIT_WEBHOOK_ENDPOINT_target1=http://localhost:8080/openstor/logs
export OPENSTOR_AUDIT_WEBHOOK_CLIENT_CERT="/tmp/cert.pem"
export OPENSTOR_AUDIT_WEBHOOK_CLIENT_KEY=="/tmp/key.pem"
openstor server /mnt/data
```

设置上述环境变量会自动启用向 HTTP 目标发送审计日志。审计日志采用如下所示的 JSON 格式。

注意：
- `timeToFirstByte` 和 `timeToResponse` 以纳秒（Nanoseconds）表示。
- 此外，在纠删码部署中，`tags.objectErasureMap` 会提供单个对象级别的详细信息：
   - 执行对象操作的存储池（Pool）编号。
   - 执行对象操作的纠删集（Set）编号。
   - 属于该纠删集并参与此次操作的磁盘列表。

```json
{
  "version": "1",
  "deploymentid": "bc0e4d1e-bacc-42eb-91ad-2d7f3eacfa8d",
  "time": "2019-08-12T21:34:37.187817748Z",
  "api": {
    "name": "PutObject",
    "bucket": "testbucket",
    "object": "hosts",
    "status": "OK",
    "statusCode": 200,
    "timeToFirstByte": "366333ns",
    "timeToResponse": "16438202ns"
  },
  "remotehost": "127.0.0.1",
  "requestID": "15BA4A72C0C70AFC",
  "userAgent": "OpenStor (linux; amd64) openstor-go/v6.0.32 openstor-cli/2019-08-12T18:27:13Z",
  "requestHeader": {
    "Authorization": "AWS4-HMAC-SHA256 Credential=openstor/20190812/us-east-1/s3/aws4_request,SignedHeaders=host;x-amz-content-sha256;x-amz-date;x-amz-decoded-content-length,Signature=d3f02a6aeddeb29b06e1773b6a8422112890981269f2463a26f307b60423177c",
    "Content-Length": "686",
    "Content-Type": "application/octet-stream",
    "User-Agent": "OpenStor (linux; amd64) openstor-go/v6.0.32 openstor-cli/2019-08-12T18:27:13Z",
    "X-Amz-Content-Sha256": "STREAMING-AWS4-HMAC-SHA256-PAYLOAD",
    "X-Amz-Date": "20190812T213437Z",
    "X-Amz-Decoded-Content-Length": "512"
  },
  "responseHeader": {
    "Accept-Ranges": "bytes",
    "Content-Length": "0",
    "Content-Security-Policy": "block-all-mixed-content",
    "ETag": "a414c889dc276457bd7175f974332cb0-1",
    "Server": "OpenStor/DEVELOPMENT.2019-08-12T21-28-07Z",
    "Vary": "Origin",
    "X-Amz-Request-Id": "15BA4A72C0C70AFC",
    "X-Xss-Protection": "1; mode=block"
  },
  "tags": {
    "objectErasureMap": {
      "object": {
        "poolId": 1,
        "setId": 10,
        "disks": [
          "http://server01/mnt/pool1/disk01",
          "http://server02/mnt/pool1/disk02",
          "http://server03/mnt/pool1/disk03",
          "http://server04/mnt/pool1/disk04"
        ]
     }
  }
}
```

## 延伸阅读
* [OpenStor 快速入门指南](https://github.com/openstor/openstor#quick-start)
* [为 OpenStor 服务器配置 TLS](/topics/zh-cn-tls/)
