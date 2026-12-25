+++
title = "结合 Veeam 使用 OpenStor"
description = "使用 Veeam Backup and Replication 时，可以将 OpenStor 等 S3 兼容对象存储作为备份的容量层（Capacity Tier），实现存储解耦并保留对数据的完全掌控。"
+++

使用 Veeam Backup and Replication 时，可以将 OpenStor 等 S3 兼容对象存储作为备份的容量层（Capacity Tier）。这种方式将 Veeam 基础设施的存储层解耦，并使您能够牢牢掌控自己的数据。凭借 OpenStor 简便的部署与管理体验，Veeam 备份管理员可以轻松搭建自有的容量层对象存储。

__前提条件__
- 安装支持 S3 兼容对象存储的 Veeam Backup and Replication（例如 9.5.4 及以上版本）和/或 Veeam Backup for Office365（VBO）
- 按照 https://github.com/openstor/openstor#quick-start 完成 OpenStor 对象存储部署
- Veeam 要求通过 TLS 连接到对象存储，相关配置可参见 /topics/zh-cn/
- S3 存储桶、Access Key 和 Secret Key 必须在 Veeam 外部提前创建
- 为 Veeam 所用的 OpenStor 端点配置 `openstor-cli` 客户端：https://github.com/openstor/openstor-cli#readme

## 为 Veeam Backup and Replication 配置 S3 兼容对象存储
### 创建用于 Veeam 备份的存储桶
为 Veeam 备份创建一个存储桶，例如：

```
openstor-cli mb myopenstor/veeambackup
```

> 注意：如需使用 Veeam 不可变备份（Backup with Immutability），请在创建存储桶时启用对象锁定，例如：

```
openstor-cli mb -l myopenstor/veeambackup
```

> 对象锁定要求 OpenStor 服务端启用纠删码。更多信息请参见 /topics/zh-cn/。

### 在 Veeam 中将 OpenStor 添加为对象存储
按照 Veeam 官方文档中的步骤将 OpenStor 添加为对象存储：https://helpcenter.veeam.com/docs/backup/vsphere/adding_s3c_object_storage.html?ver=100

如需使用 Veeam 不可变备份，请选择希望备份保持不可变状态的天数。


### 创建横向扩展备份存储库（Scale-out Backup Repository）

- 在 Backup Infrastructure 视图下，点击 Scale-out Repositories，然后点击功能区上的 Add Scale-out Repository 按钮。

- 按照屏幕向导进行操作。

- 在 Capacity Tier 界面中，勾选 Extend scale-out backup repository capacity with object storage 复选框并选择对应的对象存储。如果希望在备份任务运行后立即测试备份数据，请在对象存储选项下方勾选“Copy”复选框并取消勾选“Move”复选框。

### 创建备份任务
#### 使用 Veeam Backup and Replication 备份虚拟机

- 在导航窗格中进入 Home > Jobs > Backup，点击功能区上的 Backup Job 按钮并选择 Virtual Machine，然后按照屏幕向导操作。

- 在 Storage 界面中，选择先前配置好的 Scale-out Backup Repository。

- 继续完成备份任务创建。在 Summary 界面中，勾选 Run the Job when I click Finish 复选框并点击 Finish 按钮。备份任务将立即启动，并为任务中的虚拟机创建一次完整主动备份（Active Full backup）。

- 由于创建 SOBR 时选择了 Copy 模式，备份在性能层（performance tier）生成后会立即复制到容量层。

- 如果启用了 Veeam 不可变备份，可以选择使备份保持不可变的还原点数量或天数。


#### 使用 VBO 备份 Office 365
- 为 VBO 备份创建一个新的存储桶：

```
openstor-cli mb -l myopenstor/vbo
```

- 在 Backup Infrastructure 下，右键点击 Object Storage Repositories 并选择“Add object storage”。

- 按照与 Veeam Backup and Replication 相同的向导步骤完成配置（两款产品的配置流程一致）。

- 进入 Backup Infrastructure -> Backup Repositories，右键选择“Add Backup Repository”。

- 按照向导操作，在“Object Storage Backup Repository”部分选择上一步创建的 OpenStor 对象存储。

- 创建备份任务时，选择上一步创建的备份存储库。

## 验证配置
下次备份任务运行时，可以执行 `openstor-cli admin trace myopenstor` 命令，确认流量正流向 OpenStor 节点。对于 Veeam Backup and Replication，需等待备份先完成写入性能层，之后数据才会迁移至容量层（即 OpenStor）。

```
20:09:10.216 [200 OK] s3.GetObject veeam-openstor01:9000/vbo/Veeam/Backup365/vbotest/Organizations/6571606ecbc4455dbfe23b83f6f45597/Webs/ca2d0986229b4ec88e3a217ef8f04a1d/Items/efaa67764b304e77badb213d131beab6/f4f0cf600f494c3eb702d8eafe0fabcc.aac07493e6cd4c71845d2495a4e1e19b 139.178.68.158    9.789ms      ↑ 90 B ↓ 8.5 KiB
20:09:10.244 [200 OK] s3.GetObject veeam-openstor01:9000/vbo/Veeam/Backup365/vbotest/RepositoryLock/cad99aceb50c49ecb9e07246c3b9fadc_bfd985e5deec4cebaf481847f2c34797 139.178.68.158    16.21ms      ↑ 90 B ↓ 402 B
20:09:10.283 [200 OK] s3.PutObject veeam-openstor01:9000/vbo/Veeam/Backup365/vbotest/CommonInfo/WebRestorePoints/18f1aba8f55f4ac6b805c4de653eb781 139.178.68.158    29.787ms     ↑ 1005 B ↓ 296 B
```
