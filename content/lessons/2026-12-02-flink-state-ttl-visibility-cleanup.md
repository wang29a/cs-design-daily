# Flink 状态过期了，为什么磁盘和检查点里还可能留着它

昨天的增量检查点允许多轮恢复版本共享旧文件。这解决了重复传输，却让另一个问题更尖锐：客户已经很久没有活动，累计状态应当失效，旧 SST 和检查点里却可能仍有他的值。既然没删干净，读取会不会把它当成有效状态？今天只吃透一个设计：把“允许返回什么”和“什么时候收回存储”分别兑现，让清理速度不必成为读取正确性的前提。

先定位到 Flink 2.1.0 的经典 DataStream 状态 API，即 `org.apache.flink.api.common.state`，不讨论 State V2。一个 `keyBy` 后的算子为每个客户维护 `ValueState<Long>`，后端使用 EmbeddedRocksDBStateBackend 与可靠存储上的增量检查点。状态 TTL 是状态描述符上的有效期规则，不是事件时间窗口的结束条件，也不会自动替普通 Java 变量过期。RocksDB 仍负责键值存储与文件整理，Flink 的 TTL 包装负责给访问加上时间判断。 [ValueState 的 TTL 包装入口](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/ttl/TtlValueState.java#L31-L51)

最自然的办法，是给每个键安排一个准时删除的定时器。键少、确实需要到点执行业务回调时，这很直接；但海量键要维护计时信息，更新还要处理旧期限，机器忙时删除动作也未必准点执行。另一种办法是后台反复扫描，删掉到期项。如果读取只相信底层“还能找到这个键”，扫描尚未走到的位置就会继续暴露旧值。扫描加快能缩短这个窗口，却会让前台替清理承担更多 CPU 与磁盘成本。

关键洞察是让值自己携带判断依据。TTL 状态内部保存用户值和时间戳，读取时先判断资格，过期就按所选可见性规则处理；后台删除主要承担空间回收。这样，不必为了保证读取失效而给每个键安排一个准时删除动作。代价是每项多存时间信息，访问路径多一次判断，后端还要另找机会清理无人再访问的数据。 [值与时间戳的表示](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/ttl/TtlValue.java#L33-L51)

本例把期限固定为 10 秒，写入时刷新时间戳，读取不续期，并选择永不返回过期值。为清楚观察“没有后台清理也能守住读取规则”，教学配置关闭默认后台清理，且不另配显式清理策略。这不是日常调参建议。描述符的关键部分如下；代码展示配置，没有运行作业。

```java
StateTtlConfig ttl = StateTtlConfig
    .newBuilder(Duration.ofSeconds(10))
    .setUpdateType(StateTtlConfig.UpdateType.OnCreateAndWrite)
    .setStateVisibility(StateTtlConfig.StateVisibility.NeverReturnExpired)
    .disableCleanupInBackground()
    .build();
ValueStateDescriptor<Long> desc =
    new ValueStateDescriptor<>("recent-total", Long.class);
desc.enableTimeToLive(ttl);
```

这里关闭的是默认后台清理，读取时的过期检查和清理仍然存在；若又显式配置了某项后台策略，单凭这一行也不会把它禁掉。本篇没有这样混配。 [后台清理开关的准确边界](https://github.com/apache/flink/blob/release-2.1.0/flink-core/src/main/java/org/apache/flink/api/common/state/StateTtlConfig.java#L328-L338)

贯穿例子只观察客户键 9，时间单位为毫秒，省略共同的纪元起点。t=1000 时调用 `update(28)`，内部表示记为 `(28,1000)`，随后它进入 SST 文件 F。假设本片段时钟一致且不回拨，拓扑、序列化和 TTL 策略在恢复前后都不变；没有其他状态写入与清理。F、C31 和时间点都是教学命名，没有运行集群、故障注入或空间测量。

判断公式是 `保存的时间戳 + TTL <= 当前处理时间`。因此到期边界为 `1000 + 10000 = 11000`，等号也算过期。t=9000 时读取返回 28，但所选策略不会把时间戳改成 9000；它仍是 1000。到 t=11000，读取资格已经失效；若没有访问和后台清理，这一刻完全可以没有任何线程修改 F。过期是判断结果，不要求磁盘同时发生删除动作。 [包含等号的到期判断](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/ttl/TtlUtils.java#L25-L46)

图一请盯住 t=11000 前后：什么改变了，什么没有改变？

![图一。固定 10 秒 TTL 的教学时序：客户键 9 在 t=1000 写入 28，保存时间戳 1000；t=9000 读取返回 28，但不续期。到 t=11000 满足 1000+10000<=11000，读取资格失效；没有访问和后台清理，SST 文件 F 仍可能保留原表示。t=12000 拍摄的增量检查点 C31 仍可包含 F。箭头表示选定先后，所有时间单位为毫秒，不是运行追踪；图中 t=11000 没有实际执行一次读取。](assets/figures/flink-ttl-visibility.svg)

`t=12000` 时，选择 C31 建立并完整完成，它仍包含 F 中的 `(28,1000)`。这不矛盾：本例没有过期读取触发删除，也没有后台清理；RocksDB 增量检查点保存原生文件视图，不是每轮逐项解释 TTL 的全量扫描。`cleanupFullSnapshot()` 是另一种清理选项，不能据此声称 RocksDB 的增量检查点会自动把所有过期项滤掉。 [全量快照清理的适用边界](https://github.com/apache/flink/blob/release-2.1.0/docs/content/docs/dev/datastream/fault-tolerance/state.md#cleanup-in-full-snapshot)

随后本地状态丢失，在 t=15000 从 C31 恢复。恢复保存的表示，时间戳还是 1000，不能因为“刚加载回来”就变成 15000。TTL 序列化器把时间戳与用户值一同组织进状态，而读取包装仍按当前时间检查：`11000 <= 15000`，已经过期。`value()` 的实现先取内部值，发现过期后调用底层清理；在 NeverReturnExpired 下返回 `null`，不会先把 28 交给业务再慢慢删除。 [时间戳与用户值的序列化](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/ttl/TtlStateFactory.java#L274-L305) · [先清理、再决定是否返回](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/ttl/AbstractTtlDecorator.java#L92-L109)

若在 t=16000 到来一笔增量 3，应用按“读取为空则从 0 开始”计算，再 `update(3)`，本次输出为 3，新表示为 `(3,16000)`，下一到期边界是 26000。它不会得到 31。这里的累计值只表示仍在有效期内延续的状态；若业务要求终身累计，擅自加 TTL 就改变了业务定义，再漂亮的清理实现也补不回被放弃的历史。

图二观察恢复时的两个动作：加载旧表示，为什么不等于重新授予十秒寿命？

![图二。教学恢复路径：C31 保存的 F 含客户键 9 的表示 28、时间戳 1000。t=15000 恢复后读取，仍按到期边界 11000 检查，调用底层 clear 并返回 null；没有把时间戳改成恢复时间。t=16000 输入增量 3，以空值为 0 得到 3，写入新时间戳 16000，新边界为 26000。C31 的旧文件依赖不因在线 clear 自动改变。箭头表示教学先后，不是实际调用追踪，时间单位为毫秒。](assets/figures/flink-ttl-restore.svg)

本篇的不变量可以说得很具体：在固定 TTL 策略下，每次读取的检查时刻，只要保存时间戳加期限不大于当前时间，就不能返回那份过期值。反事实若恢复时重新打时间戳，旧值会获得到 25000 的新寿命，16000 的输入便可能错误地算出 31。若把检查推到“读取后再异步做”，第一位读者也已经拿到旧值。正确顺序把可见性守在状态访问入口，让物理清理延迟不会扩大读取许可。

这里的时间也必须讲准。2.1.0 的这套 TTL 使用处理时间，默认时间提供者接到系统当前毫秒时间；不是记录携带的事件时间，也不等水位线推进。停机不会替 TTL 冻结时钟，恢复不会把时钟倒回检查点时刻。于是源与状态成套恢复，仍不意味着依赖处理时间的业务会重演与无故障执行完全相同的结果。需要按事件时间分组或关闭窗口的逻辑，应由相应的窗口、定时器与迟到策略表达。 [默认时间来源](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/ttl/TtlTimeProvider.java#L21-L27)

可见性与续期策略也是语义选择。改为 OnReadAndWrite，会在尚未过期的读取上刷新时间戳，热键可能长期存活，并让读取带来状态写入；已经过期的值先走过期分支，不靠读取复活。若选择 ReturnExpiredIfNotCleanedUp，则允许返回尚存的过期值，便不能再使用本篇“不返回旧值”的承诺。TTL 配置本身也不随检查点保存成不可变规则：若恢复时把期限从 10 秒改成 30 秒，未被清理的 `(28,1000)` 在 15000 就可能又被认为有效。官方因此明确提醒调整短期限为长期限的风险，恢复时必须核对策略。 [分支顺序与读取续期](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/ttl/AbstractTtlDecorator.java#L98-L108) · [TTL 配置与恢复的边界](https://github.com/apache/flink/blob/release-2.1.0/docs/content/docs/dev/datastream/fault-tolerance/state.md#state-time-to-live-ttl)

再看空间。在线 `clear` 调用 RocksDB 的删除接口，不是在旧 SST 里原地抹掉那几个字节。正常启用后台清理时，Flink 可以在 RocksDB compaction 里安装 TTL 过滤器，整理碰到到期值时不把它写入新结果；这让从不再被访问的冷键也有清理机会，但依赖实际整理进展，并非十秒一到就有硬性回收期限。更积极的整理和时间查询又会增加后台成本。 [clear 的底层删除](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/AbstractRocksDBState.java#L113-L122) · [配置 TTL 合并过滤器](https://github.com/apache/flink/blob/release-2.1.0/flink-state-backends/flink-statebackend-rocksdb/src/main/java/org/apache/flink/state/rocksdb/ttl/RocksDbTtlCompactFiltersManager.java#L130-L183)

即使新文件已不含旧值，昨天讲过的 C31 仍可能引用旧远端文件 F。清理在线数据库，不会回头改写已完成检查点；只有相关恢复版本不再保留、共享依赖释放，文件才具备回收条件。因此，要问“过期后还能不能通过状态 API 读到”，核对访问策略；要问“占用多少磁盘、备份里还留多久”，还要核对整理、检查点保留和存储删除。TTL 不是这些完成条件的总开关。 [共享文件的回收边界](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/runtime/state/SharedStateRegistryImpl.java#L159-L197)

内存键值服务 Redis 的过期键提供了一个具体比较：访问键时做被动过期，同时周期抽样清理无人再访问的到期键，都是让读取规则与后台回收协作。区别是 Redis 的键过期元数据使用绝对截止时间；本篇 Flink 在保存的刷新时间戳之外，还依据当前作业 TTL 配置解释有效期，并且 RocksDB 文件可能被旧检查点继续持有。不能把 Redis 的键空间删除等同于 Flink 全部恢复副本的清除。这是结构比较，不是历史传承判断。 [Redis 的被动与主动过期及时间表示](https://redis.io/docs/latest/commands/expire/#how-redis-expires-keys)

最后先独立预测：另开一条分支，策略改为 OnReadAndWrite，让 t=9000 读取后的状态进入 C31，t=15000 恢复后应怎样判断？若事件时间一直停在 5000，而处理时间已经到 12000，TTL 是否还要等水位线？再假设在线数据已经清理、C31 仍保留，哪一项观察能证明读取失效，哪一项观察才能说明旧文件也已回收？把这几种“结束”分别说清楚，才不会把一个有效期设置误当成整个存储生命周期。
