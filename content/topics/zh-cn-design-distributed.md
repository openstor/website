+++
title = "分布式服务端设计指南"
description = "本文档阐述 OpenStor 分布式服务端的设计理念、架构原理与高级使用场景。"
+++

本文档阐述 OpenStor 分布式服务端的设计理念、架构原理与高级使用场景。

## 命令行
```
NAME:
  openstor server - start object storage server

USAGE:
  openstor server [FLAGS] DIR1 [DIR2..]
  openstor server [FLAGS] DIR{1...64}
  openstor server [FLAGS] DIR{1...64} DIR{65...128}

DIR:
  DIR points to a directory on a filesystem. When you want to combine
  multiple drives into a single large system, pass one directory per
  filesystem separated by space. You may also use a '...' convention
  to abbreviate the directory arguments. Remote directories in a
  distributed setup are encoded as HTTP(s) URIs.
```

## 常见用法

单机纠删码配置：4 个纠删码集合，每个集合包含 16 块磁盘。
```
openstor server dir{1...64}
```

分布式纠删码配置：64 个纠删码集合，每个集合包含 16 块磁盘。

```
openstor server http://host{1...16}/export{1...64}
```

## 架构

在 OpenStor 中，省略号范围语法的展开以及基于展开结果的纠删码集合选择均由服务端自动完成。以下是底层纠删码行为的核心细节。

- OpenStor 采用 [Reed-Solomon](https://github.com/klauspost/reedsolomon) 纠删码方案，该方案的总分片数上限为 256（即 128 个数据分片和 128 个奇偶校验分片）。OpenStor 通过务实的架构设计突破了这一限制。

- 纠删码集合是 OpenStor 部署中的单个纠删码单元，每个对象都会在单个纠删码集合内进行分片。纠删码集合大小根据磁盘数量自动计算。OpenStor 支持无限数量的磁盘，但每个纠删码集合最多包含 16 块磁盘、最少包含 4 块磁盘。

- 我们将单个纠删码集合的硬盘上限设为 16 块，因为超过 16 个分片会导致通信开销过大且不会带来性能收益。此外，16 盘纠删码集合默认最高可提供单对象 8 块磁盘的容错空间，足以满足各类实际场景。

- 纠删码集合大小会根据可用磁盘数量自动确定。例如，有 32 台服务器、每台 32 块磁盘，共计 1024 块磁盘，此时纠删码集合大小为 16。该值基于 *4 到 16* 可接受集合大小范围内的最大公约数（GCD）计算得出。

- *如果总磁盘数存在多个公约数，算法会为给定集合大小 N 选择数量最少的纠删码集合*。在 1024 块磁盘的示例中，4、8、16 都是公约数：按 16 盘计算可得 64 个集合，按 8 盘计算可得 128 个集合，按 4 盘计算可得 256 个集合。因此算法会自动选择 64 个集合，即总计 *16 * 64 = 1024* 块磁盘。

- *如果节点总数为奇数，GCD 算法会优先选择奇数大小的纠删码集合，以实现跨节点的均匀分布*。这样做是为了确保每个节点参与任意纠删码集合的磁盘数量一致。例如，若有 2 个节点共 180 块硬盘，虽然 15 是公约数，但会导致分布不均，其中一个节点参与的硬盘更多；为避免这种情况，算法会优先考虑节点分布均衡，转而选择次优公约数 12 以实现均匀分布。

- 在该算法中，我们还会确保磁盘被均匀分散部署。OpenStor 服务端会展开作为参数传入的省略号模式，以下展开示例展示了这一过程：

```
openstor server http://host{1...2}/export{1...8}
```

预期展开结果：
```
> http://host1/export1
> http://host2/export1
> http://host1/export2
> http://host2/export2
> http://host1/export3
> http://host2/export3
> http://host1/export4
> http://host2/export4
> http://host1/export5
> http://host2/export5
> http://host1/export6
> http://host2/export6
> http://host1/export7
> http://host2/export7
> http://host1/export8
> http://host2/export8
```

*这种展开方式的一个显著特点是优先轮换不同主机，从而为部署提供最大化的数据保护与可用性。*

- 对象归属的纠删码集合在 `PutObject()` 时确定，服务端通过以下伪代码对对象名称做哈希以定位对应的纠删码集合：
```go
// 对 key 进行哈希并返回一个整数索引。
func sipHashMod(key string, cardinality int, id [16]byte) int {
        if cardinality <= 0 {
                return -1
        }
        sip := siphash.New(id[:])
        sip.Write([]byte(key))
        return int(sip.Sum64() % uint64(cardinality))
}
```
输入的 key 为 `PutObject()` 中指定的对象名称，返回一个唯一索引，该索引即对象所在的纠删码集合。对于给定的对象名称，该函数是一致性哈希，即同一对象名称始终返回相同的索引。

- 读、写法定数量只需在对象所属的单个纠删码集合内满足即可。数据修复（healing）同样以单个对象为单位，在其所在的纠删码集合内执行。

- 与其他对象存储厂商不同，OpenStor 在对象级别而非卷级别执行纠删码。这使得应用程序可以通过为每次对象上传设置 `x-amz-storage-class=STANDARD/REDUCED_REDUNDANCY` 来选择不同的存储类别，从而更高效地利用集群容量。此外，也可以通过 IAM 策略强制要求客户端上传时携带正确的 HTTP 请求头。

- OpenStor 还支持通过服务器池扩展现有集群。每个服务器池都是一个独立自洽的实体，为每个对象提供与原始集群相同的 SLA（读/写法定数量）。OpenStor 利用已有命名空间执行查找校验，确保不会创建冲突对象；当不存在同名对象时，OpenStor 会按可用空间选择空闲度更高的服务器池放置新对象。

__可组合的服务器池数量没有上限__

```
openstor server http://host{1...32}/export{1...32} http://host{1...12}/export{1...12}
```

在以上示例中共有两个服务器池：

- pool1：32 * 32 = 1024 块硬盘
- pool2：12 * 12 = 144 块硬盘

> 请注意此处的共同 SLA 要求：原始集群拥有 1024 块硬盘，每个纠删码集合包含 16 块硬盘，默认奇偶校验数为 `4`；第二个服务器池的每个纠删码集合至少需要 8 块硬盘，才能匹配原始集群的 SLA（奇偶校验数为 `4`）。第二个服务器池中每个纠删码集合的 `12` 盘条带满足原始服务器池的奇偶校验数要求。

有关不同纠删码条带大小对应的默认奇偶校验数详情，请参见[此处](/topics/zh-cn-distributed-sizing/)的容量规划指南。

OpenStor 按各服务器池的可用空间比例放置新对象，以下伪代码演示了该行为：
```go
func getAvailablePoolIdx(ctx context.Context) int {
        serverPools := z.getServerPoolsAvailableSpace(ctx)
        total := serverPools.TotalAvailable()
        // 累加达到该阈值时选中对应服务器池
        choose := rand.Uint64() % total
        atTotal := uint64(0)
        for _, pool := range serverPools {
                atTotal += pool.Available
                if atTotal > choose && pool.Available > 0 {
                        return pool.Index
                }
        }
        // 正常情况下不应执行到此，仅在异常时打印各值。
        panic(fmt.Errorf("reached end of serverPools (total: %v, atTotal: %v, choose: %v)", total, atTotal, choose))
}
```

## 其他用法

### 含多个省略号的高级用例

单机纠删码配置：跨多个控制器分布 4 个纠删码集合，每集合 16 块磁盘。
```
openstor server /mnt/controller{1...4}/data{1...16}
```

单机纠删码配置：跨挂载点与控制器分布 16 个纠删码集合，每集合 16 块磁盘。
```
openstor server /mnt{1...4}/controller{1...4}/data{1...16}
```

分布式纠删码配置：跨主机分布 2 个纠删码集合，每集合 16 块磁盘。
```
openstor server http://host{1...32}/disk1
```

具备机架级冗余的分布式纠删码配置：共 32 个纠删码集合，每集合 16 块磁盘。
```
openstor server http://rack{1...4}-host{1...8}.example.net/export{1...16}
```
