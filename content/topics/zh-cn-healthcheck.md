+++
title = "健康检查"
description = "OpenStor 服务器暴露了三个无需认证的健康检查端点，分别在 /openstor/health/live 和 /openstor/health/cluster 提供存活探针和集群健康探针。"
+++

## OpenStor 健康检查

OpenStor 服务器暴露了三个无需认证的健康检查端点，分别在 `/openstor/health/live` 和 `/openstor/health/cluster` 提供存活探针和集群健康探针。

### 存活探针

该探针始终返回 `200 OK`。当存活探针失败时，Kubernetes 等平台会重启该容器。

```
livenessProbe:
  httpGet:
    path: /openstor/health/live
    port: 9000
    scheme: HTTP
  initialDelaySeconds: 120
  periodSeconds: 15
  timeoutSeconds: 10
  successThreshold: 1
  failureThreshold: 3
```

### 集群健康探针
#### 集群可写探针
该探针在绝大多数场景下并不适用，仅供管理员检查指定集群是否满足写入法定数量。如果集群满足写入法定数量，返回 `200 OK`；否则返回 `503 Service Unavailable`。

```
curl http://openstor1:9001/openstor/health/cluster
HTTP/1.1 503 Service Unavailable
Accept-Ranges: bytes
Content-Length: 0
Content-Security-Policy: block-all-mixed-content
Server: OpenStor/GOGET.GOGET
Vary: Origin
X-Amz-Bucket-Region: us-east-1
X-OpenStor-Write-Quorum: 3
X-Amz-Request-Id: 16239D6AB80EBECF
X-Xss-Protection: 1; mode=block
Date: Tue, 21 Jul 2020 00:36:14 GMT
```

#### 集群可读探针
该探针在绝大多数场景下并不适用，仅供管理员检查指定集群是否满足读取法定数量。如果集群满足读取法定数量，返回 `200 OK`；否则返回 `503 Service Unavailable`。

```
curl http://openstor1:9001/openstor/health/cluster/read
HTTP/1.1 503 Service Unavailable
Accept-Ranges: bytes
Content-Length: 0
Content-Security-Policy: block-all-mixed-content
Server: OpenStor/GOGET.GOGET
Vary: Origin
X-Amz-Bucket-Region: us-east-1
X-OpenStor-Write-Quorum: 3
X-Amz-Request-Id: 16239D6AB80EBECF
X-Xss-Protection: 1; mode=block
Date: Tue, 21 Jul 2020 00:36:14 GMT
```

#### 维护前检查集群健康状态
你可以查询集群健康探针端点，检查接收到请求的节点是否可以下线维护。如果服务器返回 `412 Precondition Failed`，表示下线该节点将失去高可用性（HA）；返回 `200 OK` 则表示可以安全继续。

```
curl http://openstor1:9001/openstor/health/cluster?maintenance=true
HTTP/1.1 412 Precondition Failed
Accept-Ranges: bytes
Content-Length: 0
Content-Security-Policy: block-all-mixed-content
Server: OpenStor/GOGET.GOGET
Vary: Origin
X-Amz-Bucket-Region: us-east-1
X-Amz-Request-Id: 16239D63820C6E76
X-Xss-Protection: 1; mode=block
X-OpenStor-Write-Quorum: 3
Date: Tue, 21 Jul 2020 00:35:43 GMT
```
