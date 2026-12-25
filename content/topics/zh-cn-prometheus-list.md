+++
title = "集群范围报告的指标列表"
description = "每个指标都包含标识计算该指标的服务器的标签，以及标识生成该指标的服务器的标签。"
+++

每个指标都包含一个标签，用于标识计算该指标的服务器。
每个指标也都包含一个标签，用于标识生成该指标的服务器。

每次采集只需从任意一台 OpenStor 服务器获取这些指标即可。

| 名称                                         | 描述                                                                                                                |
|:---------------------------------------------|:--------------------------------------------------------------------------------------------------------------------|
| `openstor_bucket_objects_size_distribution`     | 存储桶中对象大小的分布，包含存储桶名称标签。                                                                        |
| `openstor_bucket_replication_failed_bytes`      | 至少复制失败一次的总字节数。                                                                                        |
| `openstor_bucket_replication_pending_bytes`     | 等待复制的总字节数。                                                                                                |
| `openstor_bucket_replication_received_bytes`    | 从其他源存储桶复制到此存储桶的总字节数。                                                                            |
| `openstor_bucket_replication_sent_bytes`        | 复制到目标存储桶的总字节数。                                                                                        |
| `openstor_bucket_replication_pending_count`     | 此存储桶待处理的复制操作总数。                                                                                      |
| `openstor_bucket_replication_failed_count`      | 此存储桶复制失败的操作总数。                                                                                        |
| `openstor_bucket_usage_object_total`            | 对象总数。                                                                                                          |
| `openstor_bucket_usage_total_bytes`             | 存储桶总大小（字节）。                                                                                              |
| `openstor_cache_hits_total`                     | 磁盘缓存命中总次数。                                                                                                |
| `openstor_cache_missed_total`                   | 磁盘缓存未命中总次数。                                                                                              |
| `openstor_cache_sent_bytes`                     | 从缓存提供服务的总字节数。                                                                                          |
| `openstor_cache_total_bytes`                    | 缓存磁盘总大小（字节）。                                                                                            |
| `openstor_cache_usage_info`                     | 缓存总使用率状态，值为 1 表示高，0 表示低，同时会设置 level 标签。                                                  |
| `openstor_cache_used_bytes`                     | 当前缓存已使用字节数。                                                                                              |
| `openstor_cluster_capacity_raw_free_bytes`      | 集群中在线的原始可用总容量（字节）。                                                                                |
| `openstor_cluster_capacity_raw_total_bytes`     | 集群中在线的原始总容量（字节）。                                                                                    |
| `openstor_cluster_capacity_usable_free_bytes`   | 集群中在线的可用有效总容量（字节）。                                                                                |
| `openstor_cluster_capacity_usable_total_bytes`  | 集群中在线的有效总容量（字节）。                                                                                    |
| `openstor_cluster_nodes_offline_total`          | 处于离线状态的 OpenStor 节点总数。                                                                                  |
| `openstor_cluster_nodes_online_total`           | 处于在线状态的 OpenStor 节点总数。                                                                                  |
| `openstor_heal_objects_error_total`             | 当前自愈运行中修复失败的对象数。                                                                                    |
| `openstor_heal_objects_heal_total`              | 当前自愈运行中已修复的对象数。                                                                                      |
| `openstor_heal_objects_total`                   | 当前自愈运行中已扫描的对象数。                                                                                      |
| `openstor_heal_time_last_activity_nano_seconds` | 距离上次自愈活动经过的时间（纳秒）。在首次自愈活动发生之前，该值为 -1。                                             |
| `openstor_inter_node_traffic_received_bytes`    | 从其他对等节点接收的总字节数。                                                                                      |
| `openstor_inter_node_traffic_sent_bytes`        | 发送到其他对等节点的总字节数。                                                                                      |
| `openstor_node_disk_free_bytes`                 | 磁盘上的可用存储空间总量（字节）。                                                                                  |
| `openstor_node_disk_total_bytes`                | 磁盘上的总存储空间（字节）。                                                                                        |
| `openstor_node_disk_used_bytes`                 | 磁盘上已使用的存储空间总量（字节）。                                                                                |
| `openstor_node_file_descriptor_limit_total`     | OpenStor 服务器进程允许打开的文件描述符总数上限。                                                                   |
| `openstor_node_file_descriptor_open_total`      | OpenStor 服务器进程当前已打开的文件描述符总数。                                                                     |
| `openstor_node_io_rchar_bytes`                  | 进程从底层存储系统（含缓存）读取的总字节数，对应 `/proc/[pid]/io` 的 `rchar`。                                      |
| `openstor_node_io_read_bytes`                   | 进程从底层存储系统读取的总字节数，对应 `/proc/[pid]/io` 的 `read_bytes`。                                           |
| `openstor_node_io_wchar_bytes`                  | 进程写入底层存储系统（含页缓存）的总字节数，对应 `/proc/[pid]/io` 的 `wchar`。                                      |
| `openstor_node_io_write_bytes`                  | 进程写入底层存储系统的总字节数，对应 `/proc/[pid]/io` 的 `write_bytes`。                                            |
| `openstor_node_process_starttime_seconds`       | 每个节点上 OpenStor 进程的启动时间，为自 Unix 纪元以来的秒数。                                                      |
| `openstor_node_process_uptime_seconds`          | 每个节点上 OpenStor 进程的运行时长（秒）。                                                                          |
| `openstor_node_syscall_read_total`              | 向内核发起的读系统调用总数，对应 `/proc/[pid]/io` 的 `syscr`。                                                      |
| `openstor_node_syscall_write_total`             | 向内核发起的写系统调用总数，对应 `/proc/[pid]/io` 的 `syscw`。                                                      |
| `openstor_s3_requests_error_total`              | 发生错误的 S3 请求总数。                                                                                            |
| `openstor_s3_requests_inflight_total`           | 当前正在处理中的 S3 请求总数。                                                                                      |
| `openstor_s3_requests_total`                    | S3 请求总数。                                                                                                       |
| `openstor_s3_time_ttbf_seconds_distribution`    | 各 API 调用的首字节响应时间（TTFB）分布。                                                                           |
| `openstor_s3_traffic_received_bytes`            | 接收到的 S3 流量总字节数。                                                                                          |
| `openstor_s3_traffic_sent_bytes`                | 发送的 S3 流量总字节数。                                                                                            |
| `openstor_software_commit_info`                 | OpenStor 发布版本对应的 Git 提交哈希。                                                                              |
| `openstor_software_version_info`                | 服务器的 OpenStor 发布版本标签。                                                                                    |
