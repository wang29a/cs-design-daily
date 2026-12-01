# Flink 的检查点怎样复用旧文件，又恢复完整状态

前几篇已经把输入边界、在途数据和输出提交接成了一套恢复协议。但状态很大时，还有一个朴素问题：每分钟保存一次检查点，难道每分钟都要把未变化的数据再传一遍？如果只保存本轮修改，恢复又会不会变成一条越来越长的补丁链？今天把 Flink 接回此前的 RocksDB，理解完整恢复语义与增量传输怎样同时成立。

先放清系统位置。状态后端负责算子工作状态的组织与访问，检查点存储负责保存可恢复的数据。这里固定 Flink 2.1.0 DataStream 流模式，采用 `EmbeddedRocksDBStateBackend` 并启用增量检查点，存入可靠文件系统；这不同于此前检查点入门篇的堆状态后端。RocksDB 在任务本机读写状态，并不会仅凭本地磁盘存在就完成跨机器恢复。全作业的源位置、其他算子状态与检查点完成协议照常需要成立。 [后端与检查点的职责](https://nightlies.apache.org/flink/flink-docs-release-2.1/docs/ops/state/state_backends/#the-embeddedrocksdbstatebackend)

最自然的方案是每次上传完整状态。它让每份备份在物理上独立，清理与搬运也较容易理解；状态小、存储带宽充足时完全值得采用。但两个检查点间可能只修改很少的键，重复读取、上传大批旧文件会挤占磁盘和网络。另一个自然方案是记录“给客户 9 加 3”这样的操作差异；那需要管理基线、重放顺序和依赖链，还把业务操作与恢复过程绑在一起。Flink 的 RocksDB 增量检查点利用的是文件共享，不是逐笔业务补丁。

此前讲过，RocksDB 把内存更新刷成有序的 SST 文件，旧 SST 不原地改写；后台 compaction 合并产生新文件，再用版本元数据决定当前采用哪些文件。于是可以把矛盾换一种问法：本轮采用的文件中，哪些已经可靠上传，哪些才需要新增？完整状态可以由一组文件引用解释，不必由一组新副本解释。这里复用的是已经确认、允许复用的文件身份，不是对所有内容做全局哈希去重。 [按文件身份查找可复用句柄](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/snapshot/RocksIncrementalSnapshotStrategy.java#L410-L429)

贯穿例子只有一个按键求和子任务、一条可重放输入 P0。记录 100 给键 3 加 10，101 给键 9 加 25，102 再给键 9 加 3。源位置一律表示下一条应读的 offset。拓扑、序列化与并行度不变，每次只推进一轮，使用普通对齐检查点，不启用状态 changelog、检查点文件合并或本地恢复，不涉及 savepoint 所有权。选择一段具体文件演化，隐藏键组前缀、内部编码与真实文件名；没有运行 Flink 或 RocksDB，也没有测量传输量。

C21 固定在前两条之后，源位置为 102，状态为键 3 等于 10、键 9 等于 25。选定其 SST 集合为 F1、F2：F1 含键 3 的 10，F2 含键 9 的 25。本例尚无可复用历史，二者都上传。M21 代表本轮恢复描述及非 SST 文件的集合，不是一份真实同名文件；其中包括解释状态所需的信息。C21 完整完成，且后端收到完成通知后，F1、F2 才成为后续比较使用的已确认文件。

处理 102 后，键 9 变成 28。选择新版本随后刷为 F3，尚未发生合并；C22 的本地稳定视图采用 F1、F2、F3，源位置为 103。F2 的 25 仍在文件里，但新版本 28 遮住它，不是把两份数相加。不能因为 25 已过时就自行删除 F2：本轮 RocksDB 的文件集合仍包含它，移除成员必须由相应的版本变更解释。

同步准备阶段先调用 RocksDB 原生 checkpoint 接口，建立本轮稳定的本地文件视图，再由异步阶段上传。这种本地 checkpoint 与整轮 Flink 检查点不是同一层的完成承诺。原生接口在同一文件系统上可硬链接 SST，同时复制 MANIFEST、CURRENT 等文件；后续在线数据库改变布局，也不能让上传者的旧视图失去依赖。本地硬链接没有把数据送到远端，更没有替代全作业的确认汇集。 [同步建立原生快照](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/snapshot/RocksDBSnapshotStrategyBase.java#L149-L182) · [RocksDB 原生 checkpoint 的文件处理](https://github.com/meta/rocksdb/wiki/Checkpoints)

图一请同时看“采用哪些文件”和“本轮传哪些文件”：C22 没有重新上传 F1，凭什么还能恢复键 3？

![图一。教学中的两轮文件清单：C21 的源位置为 102，恢复描述 M21 引用 F1、F2，状态为键 3 的 10、键 9 的 25。处理 offset 102 的键 9 加 3 后，C22 的源位置为 103，M22 完整引用 F1、F2、F3，其中 F1、F2 复用已完成 C21 的远端文件，新增 F3 保存键 9 的新版本 28。框内画的是文件引用清单，不是每轮独立的物理副本；M21、M22 是恢复信息集合的教学代号。箭头表示选定状态演化，不是运行追踪。](assets/figures/flink-incremental-file-sets.svg)

答案在状态句柄里。C22 扫描本轮本地文件：F1、F2 命中上一已完成检查点的记录，存储也允许复用，就登记旧句柄；F3 没命中，加入上传列表。其他非 SST 文件另行保存，不能把“增量”理解为本轮连元数据都不需要写。最后构造的 `IncrementalRemoteKeyedStateHandle` 同时包含复用与新增的 SST 引用、其他文件及后端元信息。因此少的是重复内容传输，恢复描述仍要覆盖本轮采用的文件。 [合并复用与新增文件句柄](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/snapshot/RocksIncrementalSnapshotStrategy.java#L337-L397) · [构造本轮状态句柄](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/snapshot/RocksIncrementalSnapshotStrategy.java#L292-L309)

任务报告中可以用轻量占位句柄指认已知文件；协调器注册共享状态时，把它替换为真实句柄，并登记本轮使用关系。完成的 C22 依赖的是那些文件继续存在，不要求恢复程序逐轮执行“从 C21 改成 C22”的业务操作。这里的“完整”是恢复引用齐全，绝不是每个检查点目录都包含一份可随意搬走的全部字节。手工只复制某个目录，或把更早上传的共享文件删掉，仍会破坏恢复。 [共享句柄解析与登记](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/IncrementalRemoteKeyedStateHandle.java#L264-L299)

现在单独推演一个故障分支：C22 完整成功，任务本地磁盘随后丢失，恢复仍选择 C22。恢复路径根据它的句柄取得共享与私有文件，再用本轮元信息打开 RocksDB。F1 提供键 3 的 10，F2、F3 按 RocksDB 版本规则提供键 9 的最新值 28；源从 103 继续。若 103 的输入给键 3 加 4，得到 14，键 9 仍为 28，下一源位置变为 104。这是源码支持的推演，不是实际故障注入。 [按所选句柄取得文件](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/RocksDBStateDownloader.java#L203-L208) · [本轮元信息与数据库打开](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/restore/RocksDBIncrementalRestoreOperation.java#L743-L757)

为什么不能复用“已经上传、尚未完成”的另一轮文件？假设它后来失败，任务清理了那次未确认输出，C22 却已经把它算进自己的恢复依据，引用就会悬空。实现因此从最后完成的检查点取得已确认集合；找不到确认记录时，不使用仅上传过的句柄。这个限制把节省传输服从于生命周期安全，而不是只看远端暂时能不能读到文件。 [复用基线与确认条件](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/snapshot/RocksDBSnapshotStrategyBase.java#L400-L436)

回到没有故障的主线，C22 后先不加入新输入。后台合并把 F1、F2、F3 换成 G，G 仍表示键 3 为 10、键 9 为 28；假设没有其他旧快照需要保留被覆盖的值。C23 采用 G，就必须上传 G，虽然业务状态没有改变。C24 也没有新输入，文件集合仍为 G；收到 C23 完成通知后，C24 可以复用 G。这说明增量按物理文件变化工作，少量逻辑修改甚至零新输入，都不保证下一轮只传几个小字节。

图二设普通保留策略只保留最近两轮已完成检查点。C23、C24 依次成功时，哪些旧文件才真正失去保护？

![图二。教学保留关系：C21、C22 都保留时，F1、F2 被两轮使用，F3 被 C22 使用。合并产生 G 并完成 C23 后，只保留 C22、C23，C21 退役，但 C22 仍需要 F1、F2、F3，不能删除这些远端文件。无新输入的 C24 复用 G 并完成后，只保留 C23、C24，C22 退役；假设没有其他持有者，F1、F2、F3 才具备回收条件，G 继续保留。各轮自己的非 SST 恢复信息也分别管理；箭头表示检查点完成后的教学先后，不代表立即执行物理删除。](assets/figures/flink-incremental-retention.svg)

共享把清理责任也改变了：退役 C21 不能按“谁先上传就跟谁一起删除”处理。Flink 的共享状态登记跟踪文件最近被哪轮使用，结合仍需保留的检查点边界判断无用状态，再安排删除；这不是图中每条箭头都对应一个真实引用计数器。对本例而言，F1、F2、F3 最后用于 C22，当保留边界推进到 C23 后才满足条件。具备条件与存储上的物理删除仍是两个时刻。 [使用轮次与无用共享状态的回收](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/SharedStateRegistryImpl.java#L159-L197)

贯穿始终的不变量是：每个仍可选的检查点，其全部恢复依赖必须可达且存活；一个文件不能因为创建它的旧检查点退役，就失去后来检查点的保护。代价是共享文件的登记、保留与清理，稳定本地视图所占的空间，以及恢复时下载完整所需文件的成本。一次上传少不等于恢复也只下载本轮新增量；合并重写会带来传输波动。状态很小或要求备份便于独立搬运时，完整副本的简单性可能更有价值。今天优化的是保存成本，不是削弱原有的恢复边界。

这与 Git 的完整文件树共享旧 blob 有具体的相似结构：新版本保存可解释的完整引用关系，未变内容由旧对象承接。区别在身份和生命周期：Git 的逻辑对象采用内容寻址；本篇 Flink 复用同一后端历史中确认的 SST 句柄，登记键依据物理身份，不会因为两个合并文件“逻辑上相同”就自动把它们去重。Git 的提交父链也不能等同于 Flink 的检查点保留协议。这是结构比较，不是历史传承判断。 [Git 的对象与文件树](https://git-scm.com/book/en/v2/Git-Internals-Git-Objects) · [共享状态登记使用物理身份](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/IncrementalRemoteKeyedStateHandle.java#L287-L299)

最后先独立推演：只保留 C22 的 F3 和 M22，能恢复键 3 吗？C21 退役后，为什么 F1 的“最初上传者已不存在”仍不是删除依据？若每两轮都把大部分 SST 合并重写，增量检查点的收益会怎样变化？沿着“本轮采用谁、已经确认谁、仍由谁保护”回答，才能分清增量传输、完整恢复和安全回收这三项承诺。
