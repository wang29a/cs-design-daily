# Flink 队列满了，任务线程怎样等空位又不堵住回调

昨天的异步查询把结果交回 mailbox，再由任务线程输出。这让队列与输出有了明确的执行者，却留下一个看似绕不出的圈：业务队列满了，任务线程必须等空位；释放空位的完成待办，又必须由这条线程执行。若它真的睡着等“别人释放”，谁还能推动完成？今天沿这个圈进入 Flink 的任务执行模型，理解它怎样把等待变成一次受控的工作切换。

先把系统位置放清楚。TaskManager 可以执行多个任务，每个相关流任务有自己的任务线程。`StreamTask` 把处理输入注册为 mailbox 的默认动作；`MailboxProcessor` 组织默认动作与待办的执行。客户端回调可以从别的线程投递一个可执行操作，但不直接取得算子队列的控制权。这不是整个 Flink 只有一条线程，网络、客户端与后台保存仍可并发；今天讨论的是同一流任务内的执行归属。 [默认动作接到输入处理](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/streaming/runtime/tasks/StreamTask.java#L414-L416) · [mailbox 模型的串行执行边界](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/streaming/runtime/tasks/mailbox/MailboxProcessor.java#L44-L61)

本篇固定 Flink 2.1.0 DataStream 流模式，只观察一个 `AsyncWaitOperator`。沿用只读稳定参考表与每次一条结果，选 `unorderedWait`，容量改为 1，不启用重试，超时设为 5 秒。片段中没有水位线、取消或故障，查询均及时完成，下游输出不背压；输入 A 金额 20、B 金额 3，结果为 A′、B′。T 是任务线程，Q 是客户端回调线程，R_A、R_B 是相应完成待办，均为教学代号。下面只按源码推演，没有运行 Flink、采集线程栈或测量延迟。

A 先入业务队列，占用 1/1，外部查询已经发起，T 可以继续处理 B。B 来到 `addToWorkQueue`，却发现容量已满。注意这里有两个容器：业务队列保存尚未输出的输入条目，mailbox 保存等待任务线程执行的操作。容量 1 限制前者，不是说 mailbox 最多只能放一封待办。此时 B 仍在当前调用的局部变量里，没有成功入队，也没有发起 B 的查询。

最自然的等待方法，是反复检查业务队列，或者在“有空位”的条件上普通阻塞。现在 Q 已拿到 A 的结果，按既定协议只投递 R_A。A 的查询虽然完成，队列里那项还没有由 T 更新并输出，所以空位没有出现。T 等空位，空位等 R_A，R_A 又等 T 从等待中回来；仅靠正常完成路径无法前进。反复睡一小会儿再检查，只是降低了空转，并没有执行释放资源的操作。

图一中的红色箭头是等待依赖。请沿着它们绕一圈，找出究竟缺少哪个执行者。

![图一。错误等待方案的教学依赖图：业务队列只有 A，容量占用 1/1，B 尚未入队。客户端 Q 已完成 A 的查询，只向 mailbox 投递 R_A；R_A 等任务线程 T 执行，T 却在处理 B 时普通阻塞等空位，释放 A 又需要 R_A 更新并输出 A′。红箭头表示等待依赖，绿箭头表示跨线程投递；不考虑取消或失败打断，正常完成路径形成相互等待。图不是实际线程追踪。](assets/figures/flink-mailbox-wait-cycle.svg)

让 Q 直接修改队列、直接向下游输出，也是一条可能的设计路线，但同步责任随之改变：输入入队、结果完成、移除条目、输出及快照访问都得协调。只给队列外壳套一把锁，并不会自动规定整套动作的正确先后。Flink 在这里选择保留队列操作的任务线程归属，把多线程同步集中在结果递交和投递边界；它省下的是许多算子内部动作之间的并发交错，不是声称整个运行时没有锁。

关键洞察是：等待某种资源时，当前执行者可以先做那件能够释放资源的待办，再回到原来的动作。`AsyncWaitOperator.addToWorkQueue` 的循环不是空转：插入失败就调用 `mailboxExecutor.yield()`。`MailboxExecutorImpl.yield` 从 mailbox 取出一个符合执行条件的 mail，在当前线程调用 `mail.run()`，运行结束后才返回。因此让出的是当前动作的执行机会，而不是把业务队列交给 Q，也不是创建第二条任务线程。 [满队列时让出](https://github.com/apache/flink/blob/release-2.1.0/flink-streaming-java/src/main/java/org/apache/flink/streaming/api/operators/async/AsyncWaitOperator.java#L333-L354) · [yield 实际执行什么](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/streaming/runtime/tasks/mailbox/MailboxExecutorImpl.java#L89-L97)

把三种对象重新接起来：T 的业务队列仍是 A；它正在 B 的调用栈里执行 yield。如果 R_A 尚未投递，T 可以等待一封可执行待办到来；Q 随后投递 R_A，线程安全的 mailbox 入队路径发出唤醒信号。T 醒来执行 R_A，把 A 的结果交给队列，再输出 A′，占用从 1 变 0。Q 没有替 T 移除 A。 [跨线程入队与唤醒](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/streaming/runtime/tasks/mailbox/TaskMailboxImpl.java#L293-L304) · [结果在任务线程中推进](https://github.com/apache/flink/blob/release-2.1.0/flink-streaming-java/src/main/java/org/apache/flink/streaming/api/operators/async/AsyncWaitOperator.java#L647-L669)

图二请一直盯住 T：执行 R_A 的时候，原来那个等待入队的 B 去哪里了？

![图二。教学执行时序：T 处理 B，发现业务队列 A 已占满；T 在 B 的调用中执行 yield，Q 投递 R_A 后仍由 T 执行它，输出 A′，队列占用变 0。yield 返回原调用，T 重新尝试并成功放入 B，才发起 B 的查询。B 完成后 Q 投递 R_B，T 再执行并输出 B′，业务队列最终为空。所有队列更新与输出都由同一 T 执行；箭头表示选定先后，不是线程切换记录。](assets/figures/flink-mailbox-yield-resume.svg)

R_A 返回，yield 也返回，T 仍在同一个 `addToWorkQueue(B)` 循环里。它必须重新检查条件，不能因为执行过一封 mail 就假定已有空位；本例确实已经输出 A，于是 B 成功入队，占用重新为 1，然后才调用 B 的 `asyncInvoke`。函数快速返回，任务继续推进。之后 Q 递交 B 的完成待办 R_B，T 执行它并输出 B′。片段终点是 A′、B′ 各输出一次，队列为空；这不表示无界作业已经结束。

这也解释了接口为什么区分 `execute` 与 `yield`。前者可由其他线程投递，后者只能由 mailbox 线程调用，以守住单线程执行模型。若释放资源依赖别人投递的 mail，等待一封 mail 有意义；若资源只靠当前线程之后的某段代码释放，却根本没人会投递，盲目 yield 同样可能等住。API 对这种区别和 `tryYield` 的使用条件有明确说明，不能把它当作通用的 `Thread.yield()`。 [投递、让出与等待成立的条件](https://github.com/apache/flink/blob/release-2.1.0/flink-core/src/main/java/org/apache/flink/api/common/operators/MailboxExecutor.java#L37-L81)

更重要的是，串行执行不等于一整条记录处理不可插入。T 处理 B 的调用尚未返回，就已经执行了 R_A；这是显式让出点带来的重入。程序必须在让出前留下可被待办观察的合法状态。本例 B 插入失败就不能先占一个位置：反事实若先把占用数从 1 加成 2，R_A 移除 A 后仍记作 1，队列明明已空，B 却会继续认为容量已满。这是故意破坏不变量的错误方案，不是当前实现的行为；实际 `tryPut` 只有成功接纳条目后才增加计数。 [成功入队后才计数](https://github.com/apache/flink/blob/release-2.1.0/flink-streaming-java/src/main/java/org/apache/flink/streaming/api/operators/async/queue/UnorderedStreamElementQueue.java#L75-L103)

也不能把 mailbox 理解成所有待办随意重入的全局 FIFO。算子执行器的优先级限制了 yield 可处理的操作范围，接口约定主要处理本算子及下游操作，避免尚未完成输入时任意推进上游；可延后的操作也可能跳过。本文只放同一异步算子的 R_A、R_B，省略了这些竞争。这个约束本身属于设计的一部分，而不是证明只要单线程就可以不管中间状态。 [让出的操作范围](https://github.com/apache/flink/blob/release-2.1.0/flink-core/src/main/java/org/apache/flink/api/common/operators/MailboxExecutor.java#L46-L53) · [可延后操作的规则](https://github.com/apache/flink/blob/release-2.1.0/flink-core/src/main/java/org/apache/flink/api/common/operators/MailboxExecutor.java#L89-L99)

在默认输入动作可运行时，主循环在一轮 mail 处理后运行它。实现把普通待办按批次取出，避免后来不断投递的普通 mail 永远延长当前批次；紧急 mail 仍可优先处理，所以这不是严格的公平性或墙钟延迟保证。代价是投递、唤醒、排队和重入约束，长时间占住 T 的用户代码仍能拖住回调、输入及控制工作。若在 `asyncInvoke` 内做阻塞数据库调用，mailbox 不会凭空抢占那段 Java 调用；今天能进展，是因为执行路径明确走到了合适的让出点。 [主循环与默认动作](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/streaming/runtime/tasks/mailbox/MailboxProcessor.java#L214-L234) · [按批执行 mail](https://github.com/apache/flink/blob/release-2.1.0/flink-runtime/src/main/java/org/apache/flink/streaming/runtime/tasks/mailbox/MailboxProcessor.java#L355-L400)

这与 Node.js 的事件循环有一个具体联系：外部 I/O 可以等待，同一事件循环承接的 JavaScript 回调仍要依次执行，长回调会耽误其他回调。共同结构是把并发完成报告交给受控执行者，减少状态并发交错。区别在于本篇 Flink 的 yield 会在当前 Java 调用栈中运行合适 mail 再返回，且有任务默认动作与算子优先级约束；不能按 Node.js 的事件循环阶段推断 Flink 的执行顺序。这是机制比较，不是历史传承判断。 [Node.js 对回调与阻塞的说明](https://nodejs.org/learn/asynchronous-work/dont-block-the-event-loop)

最后独立推演：若 R_A 只把 A 标记完成，却尚未输出，yield 返回后 B 能立即入队吗？若 Q 只把结果写进普通共享变量，没有投递任何 mail，在没有其他待办到来的这段等待中，正等在 mailbox 上的 T 会自动得到执行机会吗？沿着“谁改变条件、谁能执行、谁负责唤醒”逐项推导，才能判断一段等待究竟在施加背压，还是把能解除等待的人也堵在了门外。
