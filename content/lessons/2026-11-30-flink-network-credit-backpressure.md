# Flink 下游处理变慢，远端发送者怎样知道该停下

昨天的异步队列满了，任务线程靠 mailbox 让出执行机会，等完成操作释放空位。现在把视线移到任务之间：接收任务 R 暂时读不动，发送任务 S 仍不断产生数据。如果只是 R 停止处理，数据可能继续进入网卡、TCP 和接收队列。今天理解 Flink 如何把“这里已经没有位置”变成远端发送端可执行的限制，让背压沿着资源关系传回去。

先定位这段路径。上游算子的输出经序列化进入结果分区，面向接收者的部分叫 subpartition；远端下游通过 input channel 取得数据，再由输入门汇集给任务。网络线程搬运数据，任务线程推进反序列化与算子调用，二者可以不同步。今天固定 Flink 2.1.0 的远端流水式交换，不讨论本地直连、批处理落盘交换或故障恢复。对照官方网络栈说明理解结构，具体规则以固定版本源码为准；旧文中的配置开关不能直接当成今天的配置建议。 [官方网络栈导读](https://flink.apache.org/2019/06/05/a-deep-dive-into-flinks-network-stack/)

最自然的办法是只依赖 TCP：接收端读不动时，传输窗口最终会让发送停止。它确实能工作，简单的一条连接不一定需要再造一层协议。但 TCP 的接收能力对应字节流与套接字缓冲，不能直接表达某个 Flink 输入通道还剩几个网络缓冲区。多个逻辑通道复用连接时，一条慢通道占住底层队列，还可能牵连本来能继续的通道。另一个办法是在应用内不断加队列；若生产长期快于消费，队列只把等待变成内存与延迟，不能改变这个速率矛盾。 [复用连接与旧背压路径的限制](https://flink.apache.org/2019/06/05/a-deep-dive-into-flinks-network-stack/#inflicting-backpressure-1)

关键洞察是把接收容量先变成发送许可。R 为本通道准备一个可用网络缓冲区，便能授予一个 credit；S 每发送一个普通数据缓冲区，先花掉一个 credit。没有额度，就让那份数据留在发送侧等待。这个许可承诺的是数据抵达时有地方接，不必等收到以后才想办法腾位置。它也允许多个缓冲区同时在途，不需要每发一份就停下来等回复。 [发送资格检查](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/netty/CreditBasedSequenceNumberingViewReader.java#L182-L217) · [取出数据时扣减额度](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/netty/CreditBasedSequenceNumberingViewReader.java#L254-L267)

贯穿例子只保留 S 到 R 的一个远端输入通道。R 拥有两个专属缓冲区，容量各为 32 KiB；本片段不借共享缓冲区，关闭缓冲缩减与压缩，不出现控制事件、取消或故障。S 已准备好三个完整的普通数据缓冲区 A、B、C，发送侧另有足够空间容纳它们。A、B、C 是网络数据块，不是三条付款记录；一块可含多条记录，一条大记录也能跨块。数字和时序用于教学，没有运行集群或测量吞吐。

初始化后，R 的两个位置对应 S 的额度 2。S 发送 A，额度变成 1；再发送 B，额度变成 0。即使 A、B 尚在途中，两个位置也已经分别承诺给它们。S 现在看到已就绪的 C，也不能把它交给底层网络。等 A、B 都抵达，它们进入 R 的接收路径，额度依然是 0：数据到达没有创造第三个位置。这里的 A、B 是数据身份，收发两端并不共享同一块物理内存。

图一请观察 C：R 还没把 A、B 交给算子处理，S 为什么已经知道不能继续发？

![图一。教学容量关系：R 的两个专属接收位置各为 32 KiB，初始授予 S 两个 credit。S 已发送 A、B，每块消耗一个额度，当前 credit 为 0，C 留在发送侧。本通道的两个位置分别承诺给 A、B，无论数据在途还是已进入接收路径，都不能再授予 C。绿色箭头表示数据传输；不表示收发两端共享物理缓冲区，也不是运行追踪。](assets/figures/flink-credit-reserved-capacity.svg)

接下来 R 的输入路径读完 A 的缓冲内容，不再需要那块接收内存，便可回收它。`SpillingAdaptiveSpanningRecordDeserializer.getNextRecord` 在返回“缓冲已消费”的结果时回收当前缓冲区。这甚至可以发生在最后一条完整记录交给算子之前，所以额度归还不是业务提交、外部写入完成或检查点完成的证明。跨块记录的中间内容也可能已经复制到别处：限制网络缓冲区并不自动限制全部反序列化内存。 [反序列化与回收位置](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/api/serialization/SpillingAdaptiveSpanningRecordDeserializer.java#L89-L101) · [随后才处理完整记录](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/streaming/runtime/io/AbstractStreamTaskNetworkInput.java#L145-L168)

在本例无共享缓冲区的条件下，A 对应的专属内存返回通道管理器，新增一个可用位置，触发额度通知。R 把它计入尚未宣布的额度，网络路径发送增量通知；多个新增额度可以合并，不必每回收一块就发一条独立消息。通知尚在路上时，S 仍是 0。只有收到这次 +1 并更新本通道账户，S 才重新获得一个发送资格。 [专属缓冲区回收与通知](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/partition/consumer/BufferManager.java#L203-L239) · [累积及取走未宣布额度](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/partition/consumer/RemoteInputChannel.java#L423-L432) · [原子取走计数](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/partition/consumer/RemoteInputChannel.java#L485-L492)

S 接受 +1 后，发送路径重新检查该通道是否同时有额度与数据；本例 C 已就绪，于是 C 被发送，额度又降为 0。R 此时还留着 B，但 A 腾出的位置足以接 C。随后 B、C 的内容也被读走、内存回收，新增额度通知都抵达 S，片段终点为：A、B、C 均经过接收路径，两个位置可再次承接数据，S 的额度恢复到 2。作业可以继续，不能据此声称无界计算已经结束。 [接收额度并重新安排发送](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/netty/PartitionRequestServerHandler.java#L112-L116) · [更新后重新检查可用性](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/netty/PartitionRequestQueue.java#L165-L178)

图二把这个过程压成一份守恒账。设 c 是 S 可花的额度，o 是已经发出、接收位置尚未回收的数据块数，u 是已经回收但新增额度尚未到达 S 的位置数。u 包含通知尚未发送与通知在途两种情况。初始授权已经到账、容量固定为 2 的片段中，始终应有 `c + o + u = 2`；这里的 o 包括在途数据，不只是 R 队列里看得见的数据。

![图二。固定两个专属位置的教学记账：初始 c=2、o=0、u=0；发送 A 后为 1、1、0；发送 B 后为 0、2、0，C 等待；回收 A 后为 0、1、1；新增额度 +1 到达 S 后为 1、1、0；发送 C 后为 0、2、0；最后回收 B、C 且通知全部到账，为 2、0、0。c 是发送端可用额度，o 是已发送尚未回收的块数，u 是新空位的通知尚未到账数。每行总和为 2，箭头表示选定的状态先后，不是抓包结果。](assets/figures/flink-credit-recycle-accounting.svg)

这个不变量还能指出错误方案的失败位置。反事实若 R 在“收到 A”时就归还一个额度，A 仍占着位置，S 却能再发 C；B、C 随后到来，三个尚未释放的数据要争两个位置。另一种错误是把同一空位重复计成两份增量，也会凭空扩大承诺。实际协议把 credit 作为通道上的增量许可处理，不能由应用把通知当作可任意重试的业务请求；消息与连接故障由网络协议和任务恢复处理，不能自己补发一个 +1 来“保险”。 [增量消息的定义](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/netty/NettyMessage.java#L760-L802)

真实 Flink 并非给每路永远只放两个位置。专属缓冲区提供通道自己的基础份额，输入门还有可供通道申请的 floating buffers。发送端报告积压量，接收通道据此尝试借共享缓冲区；只有实际拿到的空间才能变成新增额度，积压本身不是许可。这样可把额外容量交给较忙的通道，同时保留各路的基础份额；代价是共享池竞争与分配记账。本例固定容量的等式不能原封不动套到借入、归还共享位置的时刻。 [按积压申请共享缓冲区](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/partition/consumer/RemoteInputChannel.java#L551-L560) · [拿到缓冲区才计入新增数量](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/partition/consumer/BufferManager.java#L164-L195)

代价也在等待里。即使 R 已腾出位置，通知没到时 S 仍要停；额度太少，链路可能空等，额度太多，在途数据、排队延迟与检查点负担又会上升。只作理想容量估算：若每块从扣额度到额度重新到账需要 2 毫秒，块大小固定 32 KiB，两个位置支持的平均速率上限约为 `2 × 32 KiB / 0.002 s = 31.25 MiB/s`。这是给定周转时间下的教学上限，忽略启动和其他瓶颈，不是网卡峰值、TCP 往返时延或实测结果。 [缓冲数量与周转时间的关系](https://nightlies.apache.org/flink/flink-docs-release-2.1/docs/deployment/memory/network_mem_tuning/#selecting-the-buffer-count)

背压因此没有消灭等待，而是把等待尽量留在仍可控制的发送侧。S 的结果队列继续积压，有限输出缓冲最终使生产路径无法任意前进，压力再传向上游。别的有额度通道仍有机会发送，但它们依然共享物理连接、网络与执行资源，不能据此保证绝对隔离。credit 只守住这段数据搬运的接收容量，不是整个 TaskManager 的内存上限。实现还区分普通数据与网络事件：事件不按普通数据同样扣额度；这也不意味着控制事件可以无条件越过前面的所有数据。 [零额度时对事件的区分](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/io/network/partition/PipelinedSubpartition.java#L592-L603)

这与已经讲过的 TCP 接收窗口有同一种结构：接收者公布承接能力，发送者把在途内容也算进预算，等能力更新再前进。区别是 TCP 在字节序号与接收窗口上管理一条可靠字节流，Flink 在逻辑输入通道上按网络缓冲区分配位置，仍依赖底层传输；两层保护的资源与单位不同。 [TCP 的发送与接收窗口](https://www.rfc-editor.org/rfc/rfc9293.html#section-3.8.6)它也不同于昨天异步队列的容量：查询完成可能还没输出，网络额度却可能在记录业务完成前就已归还。判断背压时，必须先说清究竟是谁的哪种资源被释放。

最后先独立预测：若 A 的位置已经回收，额度通知尚未到达 S，C 能发送吗？若改成两个共享输入通道，都声称可以使用同一个空闲缓冲区，再分别授予一个 credit，守恒账会在哪一刻出错？再把额度从 2 加到 20，假定 R 的长期处理速度完全不变，判断改变的是稳定吞吐、短时吸收能力，还是排队与恢复成本，并说明成立条件。
