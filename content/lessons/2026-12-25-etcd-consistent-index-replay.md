# etcd 重启重放日志，怎样跳过已经落盘的修改

昨天整理后端文件时，我们把键值版本与系统元数据一起搬进新库。今天看其中一份元数据的作用。一条已经提交的 Put 可能同时出现在 Raft 的 WAL 和后端数据库里，服务器重启后又从日志中读到它，应该再执行吗？只看日志还在不够，只看键里已有相同值也不够。etcd 让后端保存自己已经处理到的日志位置，并把这份进度与本批修改放在同一事务里持久化。

本文固定 etcd 3.6.0 与 bbolt 1.4.0，只追普通 v3 键值 Put 的本地恢复。Raft 决定共同的提交前缀，WAL 保存 Raft 的日志与状态，MVCC 应用器把提交的命令变成版本记录，bbolt 再把一批修改提交到数据库文件。日志已提交、命令已在内存中应用、后端批次已落盘，可以是三个不同的时刻。这里用正常持久化配置，假定设备履行同步写入的承诺。 [Raft 日志与应用的分工](https://github.com/etcd-io/raft/blob/v3.6.0/README.md) · [后端批次提交与写缓冲](https://github.com/etcd-io/etcd/blob/v3.6.0/server/storage/backend/batch_tx.go#L307-L339)

让 B 在任期 9 稳定领导 A、B、C，今天只观察跟随者 A。起初 A 的后端已经落盘到 Raft 索引 500，键值修订为 52，`/workers=12`。B 提交了一条索引 501、任期 9 的 Put，将 workers 设为 13。选定 A 已把相关日志和提交信息可靠写进 WAL，随后开始应用 501。Raft 快照边界早于 500，恢复所需的这段 WAL 仍在，期间没有其他业务修改。所有编号与崩溃位置都是教学设定，没有执行故障注入。

最省事的恢复办法是，把恢复出的已提交日志从快照边界往后再执行一遍。这对于每次都从同一个旧状态开始的恢复可以成立，但 A 还保留着独立提交的后端数据库。501 的效果可能已经在那里。Put 的数值赋成 13 两次，看上去没有变化，第二次执行却会再产生一份新版本。正常第一次应用把全局 KV revision 从 52 推到 53，再应用一次会推到 54，键的版本信息也会改变。日志只描述一次修改，恢复却制造了两次可观察的更新。 [Put 生成新版本与推进修订](https://github.com/etcd-io/etcd/blob/v3.6.0/server/storage/mvcc/kvstore_txn.go#L142-L232)

一个自然补丁是另外写一份进度文件。先保存“已做到 501”，再改 workers，崩溃可能留下进度 501、值仍为 12，重启就把需要执行的命令跳过。交换次序，先保存值 13 再记录进度，崩溃又可能留下新值和旧进度，恢复时再次产生修订 54。两次独立写入无论怎样排序，总有一个中间状态需要解释。进度与数据必须共享一个能共同成功或共同回退的持久化边界。

etcd 在后端的 meta bucket 中保存 `consistent_index`，并一起保存对应任期。把恢复出来的索引记作 c，含义是这份后端已经承接到的 Raft 日志位置。c 与键值修订属于不同坐标。本例 c=500、revision=52，一条命令也可能是空条目，或包含多个键的事务，因此二者不能相互替代。启动打开后端后，etcd 从这个 meta bucket 读出 c，恢复它关于本地执行进度的认识。 [进度与任期的存储字段](https://github.com/etcd-io/etcd/blob/v3.6.0/server/storage/schema/cindex.go#L36-L62) · [从后端加载执行位置](https://github.com/etcd-io/etcd/blob/v3.6.0/server/etcdserver/cindex/cindex.go#L94-L109) · [启动时恢复进度](https://github.com/etcd-io/etcd/blob/v3.6.0/server/etcdserver/bootstrap.go#L201-L219)

图一看本地事务。WAL 中已经可靠存在 501 时，后端怎样同时建立“值为 13”和“执行到 501”这两个事实？

![图一。普通 Put 的教学持久化边界，向下为先后。A 的后端最初为 c=500、workers=12、KV revision=52。Raft 日志 501 的 Put workers=13 已提交并保存在 WAL。应用器在后端批次中写入新版本，KV revision 到 53；提交前的 hook 把 consistent_index=501 与任期 9 写入同一后端事务。事务提交后，新版本与进度一起落盘。](assets/figures/etcd-cindex-shared-commit.svg)

实现先将正要应用的条目索引和任期放入临时字段。MVCC 获取应用内的后端事务锁时，hook 将这组位置推进到内存中的一致性进度，Put 在锁保护下写入版本记录。到批次真正提交前，`OnPreCommitUnsafe` 把进度也写进当前事务。随后 bbolt 提交这一份事务，业务记录和 meta 中的进度就具有共同的恢复结果。内存中的进度可以先走，重启后相信的依据来自重新打开的后端。 [应用入口登记当前条目](https://github.com/etcd-io/etcd/blob/v3.6.0/server/etcdserver/server.go#L1874-L1894) · [取得事务锁后推进缓存进度](https://github.com/etcd-io/etcd/blob/v3.6.0/server/etcdserver/server.go#L2553-L2559) · [提交前将进度并入事务](https://github.com/etcd-io/etcd/blob/v3.6.0/server/storage/hooks.go#L44-L53)

这也允许后端把多条已应用修改攒成一个批次。普通 Put 未达到批次条件时，可以先留在后端写缓冲，读取路径同时查看已提交数据库与缓冲。若应用完 501 后、批次落盘前进程崩溃，已经可靠保存的 WAL 仍能补回它。批次里若还有后续条目，最终进度就对应这批已处理的前缀。成本由批次缓存、提交时的锁协调和恢复重放承担，收益是多条修改可以分摊后端事务的提交工作。这里没有测量延迟或吞吐。 [写缓冲与提交条件](https://github.com/etcd-io/etcd/blob/v3.6.0/server/storage/backend/batch_tx.go#L307-L339) · [调用提交 hook 后提交事务](https://github.com/etcd-io/etcd/blob/v3.6.0/server/storage/backend/batch_tx.go#L354-L380) · [bbolt 的事务提交](https://github.com/etcd-io/bbolt/blob/v1.4.0/tx.go#L167-L280)

现在分别在后端批次提交前后令 A 崩溃。第一种恢复出旧的一对，c=500，workers=12，revision=52；即使崩溃前内存已经显示过 13，也由 WAL 重新提供 501。第二种恢复出新的一对，c=501，workers=13，revision=53。共同事务排除了本例中“进度新、数据旧”与“数据新、进度旧”的混搭。提交进行中遇到崩溃，也要依据恢复后的事务状态选择对应分支。

图二自己判断两个比较式。501 大于 c 时需要做什么，501 已被 c 覆盖时又应该保留哪一份版本？

![图二。后端提交前后两种崩溃的教学对照，向下箭头为各分支恢复步骤。左侧恢复到 c=500、workers=12、revision=52，重放遇到 501 时因 501>500 执行 Put，生成修订 53，随后把数据与 c=501 一起提交。右侧恢复到 c=501、workers=13、revision=53，重放遇到 501 时因 501<=501 跳过其 v3 键值修改，修订仍为 53。两侧最终后端相同。](assets/figures/etcd-cindex-replay-two-cases.svg)

应用循环对每条待处理日志取索引 i，与 c 比较，只有 `i>c` 才开放它的 v3 后端应用。在左侧，501 重新产生一次最终留下的修改，后端提交后得到新的一对。在右侧，恢复循环仍可经过这条日志，但其 v3 键值修改被跳过，revision 保持 53。日志存在与效果已经在后端，分别由日志记录和 c 提供依据。恢复结束后，两条路径都得到 workers=13、revision=53、c=501。源码还处理旧 v2 状态和成员资料，这个比较所控制的范围需要沿调用参数理解。 [逐条比较日志索引与后端进度](https://github.com/etcd-io/etcd/blob/v3.6.0/server/etcdserver/server.go#L1868-L1917) · [跳过已应用的 v3 请求](https://github.com/etcd-io/etcd/blob/v3.6.0/server/etcdserver/server.go#L2011-L2022)

这份进度解决的是“同一条 Raft 日志是否已进入本地后端”。如果客户端没收到成功回复，重新发起相同内容的 Put，新的请求可以被安排到索引 502，再产生一次合法的修订 54。要识别两次请求是否属于同一业务，仍要用此前操作凭据篇的稳定业务编号和条件事务。前者的身份是内部日志位置，后者的身份由业务调用方定义。把每层需要消除的重复说清楚，才能解释为什么本地恢复正确，业务重试仍有自己的工作。

Kafka 3.9 的消费者文档给出一个具体的迁移场景。若消费结果写进关系数据库，可以让结果与消费位置在同一数据库事务里提交，重启后从保存的位置恢复。否则先写结果再向 Kafka 提交位置，崩溃会留下效果已完成但位置未推进的窗口。它与本例共享“输出状态和输入进度成套恢复”的结构。Kafka 多分区需要分别记录各分区位置，应用还要处理分区归属与并发消费者；etcd 则有一条 Raft 日志的本地应用次序，进度协调由服务器内部完成。共同事务保护的范围延伸到哪里，恢复承诺也就兑现到哪里。 [Kafka 消费者关于外置位置与结果共同提交的说明](https://github.com/apache/kafka/blob/3.9.0/clients/src/main/java/org/apache/kafka/clients/consumer/KafkaConsumer.java#L314-L341)

可以再改一个条件推演。把 c 单独提前保存成 502，却让数据库仍停在 revision=53，然后让真正的 502 是修改 quota 的 Put，恢复会在哪一步漏掉它？再将后端批次扩成 501、502 两条，画出提交前后允许恢复出的两组数据与进度。这个设计用一份很小的本地元数据，把跨重启的执行决定接回了数据库已有的事务边界。
