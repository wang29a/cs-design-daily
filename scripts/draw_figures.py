#!/usr/bin/env python3
"""Regenerate teaching diagrams with only the Python standard library."""
from html import escape
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'assets/figures'
INK, MUTED, LINE = '#18283b', '#5b6877', '#d9dfdc'
RUST, TEAL = '#a54426', '#287467'
PAPER, WHITE, GREEN, PEACH = '#f7f5f0', '#fffefb', '#e7f2ed', '#fae9df'


class Drawing:
    def __init__(self, name, height, title, subtitle):
        self.name, self.height = name, height
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="560" height="{height}" '
                      f'viewBox="0 0 560 {height}" role="img" aria-labelledby="title desc">',
                      f'<title id="title">{escape(title)}</title><desc id="desc">{escape(subtitle)}</desc>',
                      '<defs>']
        for key, color in [('ink', INK), ('teal', TEAL), ('rust', RUST)]:
            self.parts.append(f'<marker id="{key}" viewBox="0 0 10 10" refX="9" refY="5" '
                              f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                              f'<path d="M 0 0 L 10 5 L 0 10 z" fill="{color}"/></marker>')
        self.parts.extend(['</defs>', '<g font-family="-apple-system,BlinkMacSystemFont,PingFang SC,Microsoft YaHei,sans-serif">'])
        self.rect(0, 0, 560, height, PAPER, radius=12, stroke='none')
        self.text(32, 48, title, size=26, weight=650)
        self.text(32, 80, subtitle, size=20, color=MUTED)

    def rect(self, x, y, w, h, fill=WHITE, radius=10, stroke=LINE, dash=False):
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" '
                          f'fill="{fill}" stroke="{stroke}" stroke-width="1.5"' +
                          (' stroke-dasharray="7 5"' if dash else '') + '/>')

    def text(self, x, y, value, size=24, color=INK, weight=400, anchor='start'):
        self.parts.append(f'<text x="{x}" y="{y}" fill="{color}" font-size="{size}" '
                          f'font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>')

    def arrow(self, points, color='ink', dash=False):
        stroke = {'ink': INK, 'teal': TEAL, 'rust': RUST}[color]
        path = 'M ' + ' L '.join(f'{x} {y}' for x, y in points)
        self.parts.append(f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="2.5" '
                          f'marker-end="url(#{color})"' + (' stroke-dasharray="7 5"' if dash else '') + '/>')

    def rule(self, y):
        self.parts.append(f'<path d="M 32 {y} H 528" stroke="{LINE}"/>')

    def card(self, x, y, w, h, title, detail='', fill=WHITE, color=INK, size=24):
        self.rect(x, y, w, h, fill)
        self.text(x + w / 2, y + (h / 2 + 8 if not detail else 34), title,
                  size=size, color=color, weight=600, anchor='middle')
        if detail:
            self.text(x + w / 2, y + 65, detail, size=20, color=MUTED, anchor='middle')

    def save(self):
        self.parts.extend(['</g>', '</svg>'])
        (OUT / (self.name + '.svg')).write_text('\n'.join(self.parts) + '\n', encoding='utf-8')


def pipe_flow():
    d = Drawing('pipe-flow', 650, '接口负责连接，程序负责自己的工作', '实线箭头：字节流向 · 与正文的四行日志对应')
    rows = [(112, 'app.log', '四行日志，其中两行以 ERROR 开头', WHITE),
            (234, 'grep', '筛选 ERROR → 标准输出 fd 1', WHITE),
            (356, '内核管道缓冲区', '传递字节，不解释日志的业务含义', GREEN),
            (478, 'wc -l', '标准输入 fd 0 → 统计换行符', WHITE)]
    for y, title, detail, fill in rows:
        d.card(40, y, 480, 86, title, detail, fill)
    for y in [198, 320, 442]:
        d.arrow([(280, y + 5), (280, y + 30)], color='teal')
    d.rule(591)
    d.text(280, 626, '最终输出 2；两边无需知道对方是谁', size=22, anchor='middle')
    d.save()


def pipe_eof():
    d = Drawing('pipe-eof', 608, '缓冲区为空，还不能说明输入结束', '普通阻塞管道 · 两个状态只差最后一个写端引用')
    for y, title, refs, result, fill, color in [
        (112, '① grep 退出，父进程仍保留写端', '1', 'wc 的 read 继续等待', PEACH, RUST),
        (364, '② 父进程关闭最后一个写端', '0', 'read 返回 0 → wc 输出 2', GREEN, TEAL),
    ]:
        d.rect(24, y, 512, 202, fill)
        d.text(44, y + 36, title, size=23, weight=600)
        d.card(44, y + 58, 232, 64, '缓冲区：空', size=23)
        d.card(294, y + 58, 222, 64, '写端引用：' + refs, size=23)
        d.text(280, y + 167, result, color=color, weight=600, anchor='middle')
    d.arrow([(280, 320), (280, 352)])
    d.text(280, 594, 'EOF 需要：数据读空，并且所有写端都关闭', size=21, anchor='middle')
    d.save()


def vm_mapping():
    d = Drawing('vm-mapping', 570, '相同虚拟地址，可以指向不同物理页', '教学模型：页大小 4096 字节 · 箭头表示地址翻译')
    for y, name, ppn, address, fill in [
        (122, '编辑器的映射上下文', '9', '0x9234', GREEN),
        (312, '索引器的映射上下文', '20', '0x14234', PEACH),
    ]:
        d.text(40, y, name, size=23, weight=600)
        d.card(32, y + 20, 212, 100, '虚拟地址 0x1234', '页 1 · 偏移 0x234', size=21)
        d.card(314, y + 20, 214, 100, '物理地址 ' + address, '物理页 ' + ppn + ' · 偏移不变', fill, size=20)
        d.arrow([(252, y + 69), (306, y + 69)], color='teal')
        d.text(280, y + 154, '改的是页号，保留同一个页内偏移', size=21, color=MUTED, anchor='middle')
    d.rule(502)
    d.text(280, 541, '物理地址 = 物理页号 × 4096 + 0x234', size=22, anchor='middle')
    d.save()


def cow_states():
    d = Drawing('cow-states', 718, '写时复制：先共享，实际写入时分离', '箭头表示映射 · A / B 表示目标字节的内容')
    d.text(32, 124, '① fork 后：同一页，双方都暂时只读', size=23, weight=600)
    d.card(32, 148, 224, 82, '父进程 · 虚拟页 1', '只读 / COW', size=22)
    d.card(304, 148, 224, 82, '子进程 · 虚拟页 1', '只读 / COW', size=22)
    d.card(148, 276, 264, 82, '物理页 9 · A', '引用计数 2', GREEN)
    d.arrow([(144, 234), (144, 254), (210, 254), (210, 270)], color='teal')
    d.arrow([(416, 234), (416, 254), (350, 254), (350, 270)], color='teal')
    d.rule(382)
    d.text(32, 417, '② 子进程触发异常：复制、改映射、重试', size=22, weight=600)
    d.card(32, 444, 224, 82, '父进程 · 虚拟页 1', '仍只读 / COW', size=22)
    d.card(304, 444, 224, 82, '子进程 · 虚拟页 1', '已恢复写权限', PEACH, size=22)
    d.card(32, 570, 224, 82, '物理页 9 · A', '引用计数 1', GREEN)
    d.card(304, 570, 224, 82, '物理页 20 · B', '复制 A 后重试写入 B', PEACH, size=23)
    d.arrow([(144, 532), (144, 563)], color='teal')
    d.arrow([(416, 532), (416, 563)], color='rust')
    d.text(280, 694, '写入落到私有副本，父进程仍读取 A', size=22, anchor='middle')
    d.save()


def wal_commit():
    d = Drawing('wal-commit', 640, '日志里有新页面，不等于事务已提交', 'SQLite WAL 教学模型 · 省略文件头、校验与锁')
    d.card(32, 112, 496, 80, '主数据库始终暂存 A0、B0', '下面观察提交前后的 WAL 与读者视图')
    for y, heading, wal, view, fill, color in [
        (220, '① 尚未追加', 'WAL：无新页面', '可见 A0、B0', WHITE, INK),
        (352, '② 只追加 A1', 'WAL：A1，尚无提交边界', '仍可见 A0、B0', PEACH, RUST),
        (484, '③ 提交边界有效', 'WAL：A1、B1 + 提交边界', '新读者可见 A1、B1', GREEN, TEAL),
    ]:
        d.rect(32, y, 496, 112, fill)
        d.text(52, y + 30, heading, size=22, weight=600)
        d.text(52, y + 62, wal, size=21, color=MUTED)
        d.text(52, y + 94, view, size=22, color=color, weight=600)
    d.text(280, 625, '可见性看提交边界；掉电保证还要看同步策略', size=20, anchor='middle')
    d.save()


def wal_readers():
    d = Drawing('wal-readers', 704, '旧读者守住旧边界，新读者看到新提交', '时间自上而下 · 首次读取才建立本例的旧快照')
    x = 56
    d.arrow([(x, 117), (x, 654)], color='teal')
    for y, heading, detail, fill in [
        (116, '① R：BEGIN 后执行 SELECT', '读取 A0、B0，固定旧的可见边界', WHITE),
        (266, '② 写者提交 A1、B1', '主数据库仍为 A0、B0；新版本在 WAL', GREEN),
        (416, '③ R 在同一读事务内再次查询', '仍读到 A0、B0，不跨过旧边界', WHITE),
        (566, '④ N 开始新的读事务', '按新边界从 WAL 读到 A1、B1', GREEN),
    ]:
        d.card(88, y, 440, 92, heading, detail, fill, size=22)
    d.text(280, 689, 'R 的旧视图维持到读事务结束', size=22, anchor='middle')
    d.save()


def git_objects():
    d = Drawing('git-objects', 650, '完整版本，共享同一份未变化内容', '实线：对象引用 · 虚线：提交的父关系')
    d.card(32, 112, 216, 60, '提交 C0')
    d.card(312, 112, 216, 60, '提交 C1', fill=PEACH)
    d.arrow([(306, 142), (254, 142)], dash=True)
    for x, label, fill in [(32, '0', WHITE), (312, '1', PEACH)]:
        d.card(x, 220, 216, 64, '根 tree · T' + label, fill=fill, size=23)
        d.card(x, 334, 216, 84, 'notes tree · D' + label, '记录文件名 → blob', fill, size=23)
        d.arrow([(x + 108, 177), (x + 108, 213)])
        d.arrow([(x + 108, 290), (x + 108, 327)])
    d.card(24, 510, 150, 68, 'blob M0', size=23)
    d.card(205, 510, 150, 68, 'blob N0', fill=GREEN, color=TEAL, size=23)
    d.card(386, 510, 150, 68, 'blob M1', fill=PEACH, color=RUST, size=23)
    d.arrow([(94, 424), (94, 503)])
    d.arrow([(199, 424), (240, 468), (250, 503)], color='teal')
    d.arrow([(365, 424), (326, 468), (310, 503)], color='teal')
    d.arrow([(462, 424), (462, 503)], color='rust')
    d.text(280, 483, '共享', size=20, color=TEAL, anchor='middle')
    d.text(99, 607, 'memory.md', size=20, anchor='middle')
    d.text(280, 607, 'network.md', size=20, anchor='middle')
    d.text(461, 607, 'memory.md', size=20, anchor='middle')
    d.text(280, 637, 'memory.md 改为 M1；network.md 仍为 N0', size=21, anchor='middle')
    d.save()


def git_refs():
    d = Drawing('git-refs', 580, '移动分支名字，保留已有的内容与历史', '实线：分支引用 · 虚线：提交的父关系')
    d.text(32, 121, '① 创建 experiment：只新增一个引用', size=22, weight=600)
    d.card(32, 145, 224, 58, 'main', fill=GREEN, color=TEAL)
    d.card(304, 145, 224, 58, 'experiment', fill=PEACH, color=RUST)
    d.card(184, 255, 192, 60, 'C1')
    d.arrow([(144, 209), (144, 234), (230, 234), (230, 248)], color='teal')
    d.arrow([(416, 209), (416, 234), (330, 234), (330, 248)], color='rust')
    d.rule(341)
    d.text(32, 379, '② 新提交 C2：只移动 experiment', size=22, weight=600)
    d.card(32, 403, 224, 58, 'main', fill=GREEN, color=TEAL)
    d.card(304, 403, 224, 58, 'experiment', fill=PEACH, color=RUST)
    d.card(56, 503, 176, 58, 'C1')
    d.card(328, 503, 176, 58, 'C2', fill=PEACH)
    d.arrow([(144, 466), (144, 496)], color='teal')
    d.arrow([(416, 466), (416, 496)], color='rust')
    d.arrow([(322, 532), (238, 532)], dash=True)
    d.text(280, 520, '父提交', size=20, color=MUTED, anchor='middle')
    d.save()


def tcp_window():
    d = Drawing('tcp-window', 660, '确认推进，新的发送额度随之释放', '教学模型：有效窗口恒为 4000 字节 · 每格 1000 字节')
    x0, cell = 36, 97
    for y, heading, states in [
        (153, '① 已发三段，尚未收到确认', ['在途', '在途', '在途', '可发送', '窗外']),
        (417, '② 收到 ACK 2000，尚未发送新数据', ['已确认', '在途', '在途', '可发送', '可发送']),
    ]:
        d.text(32, y - 35, heading, size=23, weight=600)
        for i, state in enumerate(states):
            color = GREEN if state in ('可发送', '已确认') else PEACH if state == '在途' else WHITE
            d.rect(x0 + i * cell, y, cell - 4, 68, color, radius=5)
            d.text(x0 + i * cell + 45, y + 42, state, size=22, anchor='middle')
        for i in range(6):
            d.text(x0 + i * cell, y + 98, str(1000 + i * 1000), size=20,
                   color=MUTED, anchor='middle')
        start = 0 if y == 153 else 1
        d.parts.append(f'<path d="M {x0+start*cell} {y+125} v 10 h {4*cell-4} v -10" '
                       f'fill="none" stroke="{TEAL}" stroke-width="2.5"/>')
        d.text(280, y + 169, '发送范围 [1000, 5000)' if start == 0 else '发送范围 [2000, 6000)',
               size=23, color=TEAL, anchor='middle')
    d.text(280, 637, '下一个待发送位置仍为 4000；剩余额度 1000 → 2000', size=20, anchor='middle')
    d.save()


def tcp_gap():
    d = Drawing('tcp-gap', 660, '后面的字节到了，确认也不能跨过缺口', '接收端视图 · ACK 表示下一个期望收到的字节序号')
    for y, title, middle, ack, fill in [
        (154, '① 第二段丢失，第三段已到达', '缺失', 'ACK 2000', PEACH),
        (422, '② 第二段重传到达，连续前缀补齐', '已收到', 'ACK 4000', GREEN),
    ]:
        d.text(32, y - 36, title, size=22, weight=600)
        for i, state in enumerate(['已收到', middle, '已收到']):
            x = 32 + i * 168
            d.card(x, y, 160, 100, state, str(1000 + i * 1000) + '—' + str(1999 + i * 1000),
                   fill if i == 1 else GREEN, size=23)
        boundary = 200 if y == 154 else 528
        d.arrow([(boundary, y + 138), (boundary, y + 105)], color='rust' if y == 154 else 'teal')
        d.text(280, y + 172, ack + ('：前沿停在缺口前' if y == 154 else '：前沿越过已补齐区间'),
               size=23, color=RUST if y == 154 else TEAL, anchor='middle')
    d.text(280, 645, '乱序缓存不等于连续收到；累计确认承诺连续前缀', size=20, anchor='middle')
    d.save()


def bloom_bits(d, y, bits, highlights=()):
    for i, value in enumerate(bits):
        x = 36 + i * 61
        d.text(x + 27, y - 14, str(i), size=22, color=MUTED, anchor='middle')
        d.rect(x, y, 55, 56, GREEN if value else WHITE, radius=5,
               stroke=TEAL if i in highlights else LINE)
        d.text(x + 27, y + 37, str(value), size=27, weight=600, anchor='middle')


def bloom_insert():
    d = Drawing('bloom-insert', 638, '标记可以叠加，不需要专属位置', '教学模型：m = 8 位，k = 2 · 向下箭头表示时间')
    for y, heading, bits, highlights in [
        (158, '① 初始：所有位置为 0', [0] * 8, ()),
        (337, '② 插入 24：置位 (1, 4)', [0, 1, 0, 0, 1, 0, 0, 0], (1, 4)),
        (516, '③ 插入 31：置位 (4, 6)', [0, 1, 0, 0, 1, 0, 1, 0], (4, 6)),
    ]:
        d.text(32, y - 49, heading, size=24, weight=600)
        bloom_bits(d, y, bits, highlights)
    for y in (225, 404):
        d.arrow([(280, y), (280, y + 30)], color='teal')
    d.text(280, 614, '位置 4 被共享；插入只置 1，不清零', size=23, anchor='middle')
    d.save()


def bloom_query():
    d = Drawing('bloom-query', 742, '相同最终答案，不同查询成本', '教学集合 {24, 31} · 箭头表示处理顺序')
    bloom_bits(d, 133, [0, 1, 0, 0, 1, 0, 1, 0])
    for x, key, positions, values, decision, end, fill, color in [
        (32, '57', '(2, 6)', '(0, 1)', '一定不存在', '跳过精确查询', GREEN, 'teal'),
        (294, '29', '(1, 6)', '(1, 1)', '可能存在', '继续精确查询', PEACH, 'rust'),
    ]:
        d.card(x, 234, 234, 87, '查询 ' + key, '位置 ' + positions, size=26)
        d.arrow([(x + 117, 325), (x + 117, 350)], color=color)
        d.card(x, 358, 234, 87, '读到 ' + values, decision, fill, size=25)
        d.arrow([(x + 117, 449), (x + 117, 474)], color=color)
        d.card(x, 482, 234, 87, end, '最终：不存在', fill, size=24)
        d.text(x + 117, 616, '可靠否定' if key == '57' else '一次误报',
               size=24, color=TEAL if key == '57' else RUST, weight=600, anchor='middle')
    d.rule(652)
    d.text(280, 695, '“可能存在”只放行，精确查询负责最终确认', size=22, anchor='middle')
    d.save()


def snapshot_money():
    d = Drawing('snapshot-money', 670, '钱会离开账户，却没有离开系统', '教学模型 · 横向为转移方向，向下为阶段顺序')
    for y, heading, a, channel, b in [
        (135, '① 发送前', 'A：100 元', '通道：空', 'B：100 元'),
        (323, '② x 已发送，尚未接收', 'A：90 元', 'x：10 元', 'B：100 元'),
        (511, '③ B 收到 x', 'A：90 元', '通道：空', 'B：110 元'),
    ]:
        d.text(32, y - 27, heading, size=24, weight=600)
        d.card(32, y, 150, 68, a, size=23)
        d.card(206, y, 148, 68, channel, fill=PEACH if 'x' in channel else GREEN, size=23)
        d.card(378, y, 150, 68, b, size=23)
        d.arrow([(184, y + 34), (202, y + 34)], color='teal')
        d.arrow([(356, y + 34), (374, y + 34)], color='teal')
        d.text(280, y + 102, '90 + 10 + 100 = 200' if 'x' in channel else
               ('100 + 0 + 100 = 200' if y == 135 else '90 + 0 + 110 = 200'),
               size=23, anchor='middle')
    for y in (253, 441):
        d.arrow([(280, y), (280, y + 28)], color='ink')
    d.text(280, 648, '通道里的业务消息，也是全局状态', size=24, anchor='middle')
    d.save()


def snapshot_marker():
    d = Drawing('snapshot-marker', 960, '保存的照片，不跟着实时状态改', '同一轮快照 · x 已发送 · 向下表示本例事件顺序')
    rows = [
        (110, '① B 发起：保存 B = 100',
         '开始记录 A→B；B→A 发出 M_B', 'A→B 中仍有 x；B 尚未收到', WHITE),
        (299, '② A 收到 M_B：保存 A = 90',
         '记录 B→A 为空；发出 M_A', 'A→B 的交付顺序：x → M_A', WHITE),
        (488, '③ B 收到 x：实时余额 = 110',
         '保存的 B 仍是 100，不再修改', 'A→B 清单：加入 x（10 元）', PEACH),
        (677, '④ B 收到 M_A：关闭清单',
         'A→B 保存 x；B→A 保存空', '两端与两条通道记录均已完成', GREEN),
    ]
    for y, heading, line1, line2, fill in rows:
        d.rect(32, y, 496, 149, fill)
        d.text(52, y + 37, heading, size=24, weight=600)
        d.text(52, y + 80, line1, size=23)
        d.text(52, y + 119, line2, size=23, color=MUTED)
        if y != 677:
            d.arrow([(280, y + 155), (280, y + 181)], color='teal')
    d.rule(856)
    d.text(280, 897, '收集结果：90 + 100 + 10 + 0 = 200', size=24, anchor='middle')
    d.text(280, 935, 'M_A、M_B 是标记，不转移金额', size=22, color=MUTED, anchor='middle')
    d.save()


def snapshot_order():
    d = Drawing('snapshot-order', 658, '标记一旦超车，记录就会漏钱', '同样保存 A = 90、B = 100 · 横向为 B 的接收顺序')
    for y, heading, first, second, record, result, fill, color in [
        (117, '① 正确：业务消息先到', 'x：10 元', 'M_A',
         '记录 x 后，标记关闭清单', '通道保存 10 元；合计 200 元', GREEN, 'teal'),
        (375, '② 反事实：标记超过 x', 'M_A', 'x：10 元',
         '先关闭空清单，x 随后才到', '通道保存 0 元；合计 190 元', PEACH, 'rust'),
    ]:
        d.rect(32, y, 496, 224, fill)
        d.text(52, y + 36, heading, size=24, weight=600)
        d.card(64, y + 54, 184, 59, first, size=24)
        d.card(312, y + 54, 184, 59, second, size=24)
        d.arrow([(258, y + 83), (300, y + 83)], color=color)
        d.text(280, y + 155, record, size=23, anchor='middle')
        d.text(280, y + 195, result, size=23, weight=600,
               color=TEAL if color == 'teal' else RUST, anchor='middle')
    d.text(280, 636, '业务消息与标记，需要同一逻辑通道的顺序保证', size=21, anchor='middle')
    d.save()


def lsm_path():
    d = Drawing('lsm-path', 860, '同一批修改，需要两种不同表示', '教学模型：单数据分组 · WAL 开启 · sync=true')
    d.card(32, 112, 496, 90, '应用：Put / Delete', '修改 a、b、c；需要查询，也需要恢复')
    d.card(32, 258, 236, 100, 'WAL', '按修改顺序记录', PEACH)
    d.card(292, 258, 236, 100, 'memtable', '内存中的有序数据', GREEN)
    d.arrow([(220, 210), (150, 248)], color='rust')
    d.arrow([(340, 210), (410, 248)], color='teal')
    d.text(150, 402, '恢复依据完成同步', size=21, color=RUST, anchor='middle')
    d.text(150, 434, '成功返回前的必要条件', size=20, color=MUTED, anchor='middle')
    d.card(32, 478, 496, 86, '冻结旧 memtable，启用新的 memtable', '旧批次稳定下来，新修改继续进入内存', GREEN, size=22)
    d.arrow([(410, 366), (410, 450), (280, 450), (280, 470)], color='teal')
    d.card(32, 612, 496, 86, '刷出：生成 L0 的新 SST 文件', 'S1、S2、S3 各自按键有序，写完后保持不变', size=22)
    d.arrow([(280, 572), (280, 604)], color='teal')
    d.card(32, 746, 496, 78, '后台合并：重建新的有序文件', '维持读取答案，控制重复版本与候选文件', GREEN, size=22)
    d.arrow([(280, 706), (280, 738)], color='teal')
    d.text(280, 847, '箭头表示流向，不表示完整并发调用时序', size=20, color=MUTED, anchor='middle')
    d.save()


def lsm_versions():
    d = Drawing('lsm-versions', 738, '文件各自有序，同一个键仍有多个版本', '删除标记已刷出 · 本例按串行刷出顺序查找 L0')
    rows = [
        (122, 'S3：最新批次', 'a@5 = DEL', 'Get(a) → 不存在；到这里结束', PEACH, RUST),
        (314, 'S2：第二批次', 'b@3 = 21，c@4 = 30', 'Get(b) → 21；不用取 S1 的旧值', GREEN, TEAL),
        (506, 'S1：第一批次', 'a@1 = 10，b@2 = 20', '旧记录仍在文件里，已被更新覆盖', WHITE, MUTED),
    ]
    for y, title, data, result, fill, color in rows:
        d.rect(32, y, 496, 150, fill)
        d.text(54, y + 34, title, size=24, weight=600)
        d.text(280, y + 81, data, size=26, anchor='middle')
        d.text(280, y + 123, result, size=22, color=color, anchor='middle')
    d.arrow([(16, 156), (16, 528)], color='teal')
    d.text(280, 699, 'DEL 是覆盖证据；文件缺失一个键只排除该文件', size=21, anchor='middle')
    d.text(280, 727, '@ 后的数字是修改序号，不是时间戳', size=20, color=MUTED, anchor='middle')
    d.save()


def lsm_delete():
    d = Drawing('lsm-delete', 888, '删掉删除标记，旧数据可能重新出现', '教学模型：没有旧快照 · 所有相关文件在图中')
    d.rect(32, 116, 496, 290, PEACH)
    d.text(54, 154, '反事实：只处理 S3', size=25, weight=600)
    d.card(54, 180, 224, 72, 'a@5 = DEL', size=24)
    d.card(348, 180, 158, 72, '无输出', size=24)
    d.arrow([(286, 216), (338, 216)], color='rust')
    d.text(280, 293, 'S1 仍有 a@1 = 10', size=25, anchor='middle')
    d.arrow([(280, 308), (280, 337)], color='rust')
    d.text(280, 375, 'Get(a) → 10：已删除的值“复活”', size=23, color=RUST, weight=600, anchor='middle')
    d.rect(32, 442, 496, 374, GREEN)
    d.text(54, 480, '正确：完整覆盖 S1、S2、S3', size=24, weight=600)
    d.text(280, 533, 'a：DEL@5 与 10@1 → 都省去', size=23, anchor='middle')
    d.text(280, 577, 'b：21@3 与 20@2 → 留 21@3', size=23, anchor='middle')
    d.text(280, 621, 'c：30@4 → 留 30@4', size=23, anchor='middle')
    d.arrow([(280, 643), (280, 674)], color='teal')
    d.card(54, 688, 452, 72, '新文件：b@3 = 21，c@4 = 30', size=24)
    d.text(280, 794, 'Get(a) → 不存在；读取答案保持一致', size=23, color=TEAL, weight=600, anchor='middle')
    d.text(280, 855, '仍有更旧记录或旧快照时，不能照此省去', size=22, anchor='middle')
    d.save()


def rocksdb_version_readers():
    d = Drawing('rocksdb-version-readers', 886, '入口切换了，旧读者仍有自己的路径', '教学模型：单列族 · 序号 5 · 箭头表示持有')
    d.rect(32, 112, 496, 280, PEACH)
    d.text(54, 150, '旧迭代器 R：发布前创建，尚未关闭', size=23, weight=600)
    d.card(54, 172, 452, 66, 'R → V0 = {S1, S2, S3}', size=25)
    d.arrow([(280, 246), (280, 273)], color='rust')
    for y, label in [(306, 'S1：a@1=10，b@2=20'), (342, 'S2：b@3=21，c@4=30'), (378, 'S3：a@5=DEL')]:
        d.text(280, y, label, size=23, anchor='middle')
    d.rect(32, 426, 496, 222, GREEN)
    d.text(54, 465, '新请求 N：发布后取得当前集合', size=23, weight=600)
    d.card(54, 487, 452, 66, 'N → V1 = {S4}', size=25)
    d.arrow([(280, 561), (280, 588)], color='teal')
    d.text(280, 625, 'S4：b@3=21，c@4=30', size=25, anchor='middle')
    d.rule(690)
    d.text(280, 733, '两条读取路径：a 不存在，b=21，c=30', size=24, weight=600, anchor='middle')
    d.text(280, 779, '旧文件集合 ≠ 旧修改序号', size=25, color=TEAL, anchor='middle')
    d.text(280, 820, '假设：无旧快照、无其他相关文件', size=22, color=MUTED, anchor='middle')
    d.text(280, 855, '图中省略 memtable 与 SuperVersion', size=21, color=MUTED, anchor='middle')
    d.save()


def rocksdb_publication_crash():
    d = Drawing('rocksdb-publication-crash', 945, '落盘的成员记录决定重启后用谁', '教学模型：正常同步成功 · 向下箭头表示顺序')
    d.card(40, 116, 480, 90, '① 写完 S4，同步文件与目录', 'S4 内容：b@3=21，c@4=30', size=24)
    d.arrow([(280, 214), (280, 249)], color='teal')
    d.rect(40, 265, 480, 124, PEACH)
    d.text(280, 305, '断电 A：edit 尚未追加', size=24, weight=600, anchor='middle')
    d.text(280, 342, '恢复 V0 = {S1, S2, S3}', size=24, color=RUST, anchor='middle')
    d.text(280, 374, 'S4 存在，也尚未取得成员资格', size=21, anchor='middle')
    d.arrow([(280, 397), (280, 433)], color='teal')
    d.card(40, 449, 480, 90, '② 完整 edit 追加并同步成功', '移除 S1、S2、S3；加入 S4', size=24)
    d.arrow([(280, 547), (280, 582)], color='teal')
    d.rect(40, 598, 480, 110, GREEN)
    d.text(280, 638, '断电 B：尚未发布内存集合', size=24, weight=600, anchor='middle')
    d.text(280, 678, '恢复 V1 = {S4}', size=25, color=TEAL, anchor='middle')
    d.arrow([(280, 716), (280, 752)], color='teal')
    d.card(40, 768, 480, 66, '③ 正常运行中发布 V1', size=25)
    d.text(280, 882, '追加后、同步结果未知：不在 A 的范围内', size=22, anchor='middle')
    d.text(280, 919, 'VersionEdit 是逻辑替换，不是磁盘原子写', size=22, color=MUTED, anchor='middle')
    d.save()


def rocksdb_retirement():
    d = Drawing('rocksdb-retirement', 893, '不再接待新读者，不代表可以销毁', '教学模型：无其他持有者 · 不画精确引用计数')
    d.rect(32, 112, 496, 207, PEACH)
    d.text(54, 153, '① 发布 V1；R 还在读取', size=25, weight=600)
    d.card(54, 173, 452, 66, '当前入口 → V1 → S4', size=25)
    d.text(280, 284, 'R → V0 → S1、S2、S3', size=25, color=RUST, anchor='middle')
    d.arrow([(280, 327), (280, 365)], color='teal')
    d.rect(32, 381, 496, 200, GREEN)
    d.text(54, 422, '② R 关闭；所有旧持有者结束', size=24, weight=600)
    d.card(54, 445, 452, 66, 'V0 不再存活', size=25)
    d.text(280, 552, 'S1、S2、S3 满足回收条件', size=24, color=TEAL, anchor='middle')
    d.arrow([(280, 589), (280, 627)], color='teal')
    d.card(32, 643, 496, 90, '③ 清理工作实际删除旧文件', '满足条件与执行删除，可以相隔一段时间', size=24)
    d.rule(768)
    d.text(280, 810, '持久性保护：恢复不能依赖缺失文件', size=23, anchor='middle')
    d.text(280, 850, '生命周期保护：活读者不能失去依赖', size=23, anchor='middle')
    d.save()


def rocksdb_pressure_loop():
    d = Drawing('rocksdb-pressure-loop', 820, '后台压力，要能返回写入入口', '实线：工作推进 · 虚线：压力反馈 · 教学示意')
    d.card(40, 116, 480, 90, '写入入口：r 受压力约束', 'r 是获准进入的用户字节速率', size=25)
    d.arrow([(280, 214), (280, 248)], color='teal')
    d.card(40, 264, 480, 90, 'memtable：接收更新，冻结后待刷', '压力①：待刷缓冲', size=23)
    d.arrow([(280, 362), (280, 396)], color='teal')
    d.text(319, 388, 'flush', size=22, color=TEAL)
    d.card(40, 412, 480, 90, 'L0：刚刷出的 SST 文件', '压力②：L0 文件数量', size=25)
    d.arrow([(280, 510), (280, 544)], color='teal')
    d.card(40, 560, 480, 90, 'compaction：整理各层文件', '压力③：估计待合并字节', size=25)
    d.arrow([(40, 605), (16, 605), (16, 161), (32, 161)], color='rust', dash=True)
    d.arrow([(40, 309), (16, 309)], color='rust', dash=True)
    d.arrow([(40, 457), (16, 457)], color='rust', dash=True)
    d.rule(693)
    d.text(280, 734, '不同部件，暴露不同的积压位置', size=25, weight=600, anchor='middle')
    d.text(280, 775, 'WAL 另存恢复依据，不负责偿还整理工作', size=22, color=MUTED, anchor='middle')
    d.save()


def rocksdb_debt_budget():
    d = Drawing('rocksdb-debt-budget', 806, '缓冲买到时间，减速才能让欠账下降', '教学模型：1 MiB 用户更新 → 3 MiB 工作量')
    d.text(32, 124, 'Q：等价工作量 / MiB', size=22)
    xs = [100, 200, 300, 400, 500]
    y_for = lambda q: 484 - 3 * q
    for q in [0, 20, 40, 60, 80, 100]:
        y = y_for(q)
        color = RUST if q == 100 else (TEAL if q == 60 else LINE)
        d.parts.append(f'<path d="M 82 {y} H 510" stroke="{color}" stroke-width="1" stroke-dasharray="4 5"/>')
        d.text(67, y + 7, str(q), size=21, anchor='end')
    d.arrow([(80, 484), (80, 146)])
    d.arrow([(80, 484), (526, 484)])
    for t, x in enumerate(xs):
        d.text(x, 518, str(t), size=22, anchor='middle')
    d.text(280, 558, '时间 / 秒（每秒末重新记账）', size=22, anchor='middle')
    def line(qs, color, offset=0):
        coords = ' '.join(f'{xs[i+offset]},{y_for(q)}' for i, q in enumerate(qs))
        d.parts.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="4" stroke-linejoin="round"/>')
        for i, q in enumerate(qs):
            d.parts.append(f'<circle cx="{xs[i+offset]}" cy="{y_for(q)}" r="5" fill="{color}"/>')
    line([20, 40, 60], INK)
    line([60, 80, 100], RUST, 2)
    line([60, 50, 40], TEAL, 2)
    d.text(493, 173, '停止线 100', size=21, color=RUST, anchor='end')
    d.text(510, 293, '减速线 60', size=21, color=TEAL, anchor='end')
    d.card(32, 590, 240, 92, '放任：每秒 +20', 'r=20：新增60，完成40', PEACH, RUST, size=22)
    d.card(288, 590, 240, 92, '减速：每秒 −10', 'r=10：新增30，完成40', GREEN, TEAL, size=22)
    d.text(280, 723, '共同路径 Q：20 → 40 → 60', size=24, anchor='middle')
    d.text(280, 763, '教学恢复线 40；不是 RocksDB 的配置项', size=22, color=MUTED, anchor='middle')
    d.save()


def rocksdb_stall_recovery():
    d = Drawing('rocksdb-stall-recovery', 927, '入口可以停，偿还工作不能停', '教学模型：后台一秒无推进后，Q 达到 100')
    rows = [(116, '第5→6秒：停止接收', 'Q：100 → 60', 'r=0，μ=40：只消化积欠', PEACH, RUST),
            (302, '第6→7秒：慢速接收', 'Q：60 → 50', 'r=10，μ=40：新增30，完成40', GREEN, TEAL),
            (488, '第7→8秒：慢速接收', 'Q：50 → 40', 'r=10，μ=40：新增30，完成40', GREEN, TEAL),
            (674, '第8→9秒：应用不再提交', 'Q：40 → 0', 'r=0，μ=40：本轮积欠排空', WHITE, INK)]
    for y, title, state, detail, fill, color in rows:
        d.rect(32, y, 496, 148, fill)
        d.text(54, y + 35, title, size=24, weight=600)
        d.text(280, y + 81, state, size=27, color=color, weight=600, anchor='middle')
        d.text(280, y + 121, detail, size=22, anchor='middle')
    for y in [272, 458, 644]:
        d.arrow([(280, y), (280, y + 22)], color='teal')
    d.text(280, 865, 'Q：MiB 工作量；μ：MiB 工作量/秒', size=22, anchor='middle')
    d.text(280, 904, 'r：MiB 用户数据/秒；不计外部排队', size=22, color=MUTED, anchor='middle')
    d.save()


def rocksdb_snapshot_views():
    d = Drawing('rocksdb-snapshot-views', 1000, '边界固定，更新继续前进', '教学模型：单列族普通更新 · 向下为操作顺序')
    rows = [(1, 'a = 10', ''), (2, 'b = 20', '登记 P2：边界 2'),
            (3, 'b = 21', ''), (4, 'c = 30', '登记 P4：边界 4'),
            (5, 'a = DEL', ''), (6, 'b = 22', ''), (7, 'b = 23', '观察最新视图')]
    d.arrow([(58, 124), (58, 565)], color='teal')
    for i, (seq, value, note) in enumerate(rows):
        y = 108 + i * 66
        d.rect(84, y, 444, 56, GREEN if seq in (2, 4) else WHITE)
        d.text(100, y + 37, str(seq), size=25, weight=600)
        d.text(145, y + 37, value, size=24)
        if note:
            d.text(512, y + 36, note, size=22, color=TEAL, anchor='end')
    d.rule(588)
    for y, title, values, fill in [
        (615, 'P2：只考虑序号 ≤ 2', 'a=10，b=20，c 不存在', WHITE),
        (727, 'P4：只考虑序号 ≤ 4', 'a=10，b=21，c=30', GREEN),
        (839, '最新：本例更新止于序号 7', 'a 不存在，b=23，c=30', PEACH),
    ]:
        d.rect(32, y, 496, 96, fill)
        d.text(54, y + 34, title, size=24, weight=600)
        d.text(54, y + 73, values, size=24)
    d.text(280, 975, 'DEL 是删除标记；序号不是墙钟时间', size=22, color=MUTED, anchor='middle')
    d.save()


def rocksdb_snapshot_stripes():
    d = Drawing('rocksdb-snapshot-stripes', 880, '留下答案，丢掉被遮住的中间值', '教学模型：P2、P4 活跃 · 同键按新到旧处理')
    d.text(54, 129, '记录', size=23, weight=600)
    d.text(282, 129, '所在区间 / 作用', size=23, weight=600)
    rows = [(154, 'b@7 = 23', 'P4 之后：最新答案', GREEN, TEAL),
            (230, 'b@6 = 22', 'P4 之后：被 7 遮住', PEACH, RUST),
            (306, 'b@3 = 21', '(2, 4]：P4 的答案', WHITE, INK),
            (382, 'b@2 = 20', '≤ 2：P2 的答案', WHITE, INK)]
    for y, record, meaning, fill, color in rows:
        d.rect(32, y, 496, 62, fill)
        d.text(52, y + 40, record, size=25, color=color, weight=600)
        d.text(286, y + 40, meaning, size=22, color=color)
    d.text(280, 487, '没有 P6：无人需要 22 → 可以丢弃', size=24, color=RUST, anchor='middle')
    d.rule(519)
    d.text(32, 558, 'a 的旧值与删除必须配套留下', size=24, weight=600)
    d.card(32, 583, 232, 100, 'a@5 = DEL', '最新视图：不存在', PEACH, RUST, size=25)
    d.card(296, 583, 232, 100, 'a@1 = 10', 'P2、P4：都返回 10', GREEN, TEAL, size=25)
    d.rect(32, 716, 496, 102, WHITE)
    d.text(54, 751, '只删 DEL、留下旧值，会发生什么？', size=23, weight=600)
    d.text(54, 791, '最新视图错误返回 10：旧值复活', size=24, color=RUST)
    d.text(280, 855, '更换文件，不能更换受保护的读取答案', size=22, color=MUTED, anchor='middle')
    d.save()


def rocksdb_snapshot_release():
    d = Drawing('rocksdb-snapshot-release', 990, '释放边界，后续合并才有更多自由', '教学语义记录数 · 无新写入、无其他历史保护')
    rows = [(112, '① P2、P4 都活跃：6 条',
             ['a：DEL@5，10@1', 'b：23@7，21@3，20@2', 'c：30@4'], WHITE),
            (394, '② 只剩 P4：5 条',
             ['a：DEL@5，10@1', 'b：23@7，21@3', 'c：30@4'], GREEN),
            (676, '③ 两者都释放：2 条',
             ['a：删除与旧值一同清掉', 'b：23@7', 'c：30@4'], PEACH)]
    for y, title, records, fill in rows:
        d.rect(32, y, 496, 196, fill)
        d.text(54, y + 37, title, size=25, weight=600)
        for i, record in enumerate(records):
            d.text(54, y + 83 + i * 40, record, size=25)
    for y, text in [(324, '安全释放 P2 → 再次合并'),
                    (606, '安全释放 P4 → 完整覆盖历史')]:
        d.arrow([(58, y), (58, y + 54)], color='teal')
        d.text(100, y + 32, text, size=24, color=TEAL)
    d.text(280, 915, '最后一步还须：下层无遗漏旧值', size=23, anchor='middle')
    d.text(280, 953, 'ReleaseSnapshot 不同步保证磁盘回收', size=22, color=MUTED, anchor='middle')
    d.save()



def rocksdb_batch_publication():
    d = Drawing('rocksdb-batch-publication', 1010, '内部逐条安装，外部只取完整边界', '教学模型：甲、乙总量 140 · 下箭头表示步骤')
    rows = [(112, '① 初始：V = 2', '甲@1=100，乙@2=40',
             '边界 2 的答案：(100, 40)', WHITE),
            (378, '② 仅安装甲@3=90：V 仍为 2', '新甲在内存里，还不能对读者公布',
             '跳过序号 3 → 仍读 (100, 40)', PEACH),
            (644, '③ 两条安装完成：V 推进到 4', '新记录：甲@3=90，乙@4=50',
             '新边界 4 的答案：(90, 50)', GREEN)]
    for y, title, detail, answer, fill in rows:
        d.rect(32, y, 496, 198, fill)
        d.text(52, y+38, title, size=24, weight=600)
        d.text(52, y+85, detail, size=23)
        d.text(52, y+136, answer, size=23, color=TEAL, weight=600)
        if y == 378:
            d.text(52, y+174, 'V 不能提前公布为 3', size=22, color=RUST)
        elif y == 644:
            d.text(52, y+174, '旧 P2 仍读 (100, 40)', size=22)
    for y in [322, 588]:
        d.arrow([(280,y),(280,y+42)], color='teal')
    d.rule(873)
    d.text(280, 918, '本例先完成 WAL 写入与要求的同步', size=23, anchor='middle')
    d.text(280, 958, '再安装记录、发布边界、返回成功', size=23, anchor='middle')
    d.text(280, 991, '物理位置变化，不必同时发生', size=21, color=MUTED, anchor='middle')
    d.save()


def rocksdb_batch_read_view():
    d = Drawing('rocksdb-batch-read-view', 1030, '原子写入，还要配合一致的读取视图', '教学模型：批次前 (100,40)，批次后 (90,50)')
    d.text(32, 124, '① 两次独立 Get：跨了两个时点', size=24, weight=600)
    for y, title, fill in [(148, 'Get 甲 → 100（旧视图）', WHITE),
                            (251, '完整批次公布 → V = 4', GREEN),
                            (354, 'Get 乙 → 50（新视图）', WHITE)]:
        d.card(80, y, 448, 73, title, fill=fill, size=24)
    d.arrow([(54, 165), (54, 408)], color='rust')
    d.text(280, 465, '拼出 100 + 50 = 150：不是一个视图', size=23, color=RUST, anchor='middle')
    d.rule(499)
    d.text(32, 540, '② 两次 Get 都使用同一个 P2', size=24, weight=600)
    for y, title, fill in [(564, 'P2 下 Get 甲 → 100', WHITE),
                            (667, '完整批次公布 → V = 4', GREEN),
                            (770, 'P2 下 Get 乙 → 40', WHITE)]:
        d.card(80, y, 448, 73, title, fill=fill, size=24)
    d.arrow([(54, 581), (54, 824)], color='teal')
    d.text(280, 882, '同一旧视图：100 + 40 = 140', size=24, color=TEAL, anchor='middle')
    d.text(280, 940, 'P2 固定在 2，不跟随 V 推进', size=23, anchor='middle')
    d.text(280, 990, '箭头表示调用顺序，不是运行追踪', size=22, color=MUTED, anchor='middle')
    d.save()



def rocksdb_txn_conflict():
    d = Drawing('rocksdb-txn-conflict', 940, '旧答案仍可读，旧依据未必可提交', '实线：推进 · 虚线：T2 保留待提交状态')
    d.card(32, 112, 496, 100, '两事务基准 = 2', '甲@1=100，乙@2=40', size=25)
    d.card(32, 258, 232, 110, 'T1：转移 10', '暂存 (90, 50)', GREEN, TEAL, size=24)
    d.card(296, 258, 232, 110, 'T2：转移 20', '暂存 (80, 60)', PEACH, RUST, size=24)
    d.arrow([(148, 217), (148, 250)], color='teal')
    d.arrow([(412, 217), (412, 250)], color='rust')
    d.rect(32, 414, 496, 164, GREEN)
    d.text(52, 451, '① T1 校验通过，完整写入生效', size=24, weight=600)
    d.text(52, 496, '甲@3=90，乙@4=50', size=25, color=TEAL)
    d.text(52, 541, '数据库现在是 (90, 50)', size=24)
    d.arrow([(148, 374), (148, 407)], color='teal')
    d.arrow([(412, 374), (544, 374), (544, 616), (412, 616), (412, 632)], color='rust', dash=True)
    d.rect(32, 640, 496, 184, PEACH)
    d.text(52, 677, '② T2 校验：修改已越过基准 2', size=24, weight=600)
    d.text(52, 724, '甲：3 > 2；乙：4 > 2', size=25, color=RUST)
    d.text(52, 767, '冲突 Busy → 不写入 (80, 60)', size=24, color=RUST)
    d.text(52, 803, '数据库仍为 (90, 50)', size=23)
    d.arrow([(280, 585), (280, 632)], color='rust')
    d.text(280, 869, '假设内存修改历史足够，且没有其他错误', size=22, anchor='middle')
    d.text(280, 908, 'T2 的旧读取视图与提交校验各有职责', size=22, color=MUTED, anchor='middle')
    d.save()


def rocksdb_txn_retry():
    d = Drawing('rocksdb-txn-retry', 962, '重试保留业务意图，重新取得依据', '教学时序：无进一步干扰 · 总量始终为 140')
    rows = [(112, '① 终止失败的 T2 尝试', '旧基准 2、旧结果 (80,60) 均不复用', PEACH),
            (298, '② 创建 T2′，新基准 = 4', '重新读取：甲=90，乙=50', WHITE),
            (484, '③ 仍要从甲转给乙 20', '重新计算：(90−20, 50+20)=(70,70)', GREEN),
            (670, '④ 新校验通过，完整生效', '甲@5=70，乙@6=70 → 两笔均完成', GREEN)]
    for y, title, detail, fill in rows:
        d.rect(32, y, 496, 136, fill)
        d.text(52, y+38, title, size=24, weight=600)
        d.text(52, y+91, detail, size=22)
    for y in [256, 442, 628]:
        d.arrow([(280,y),(280,y+31)], color='teal')
    d.rule(840)
    d.text(280, 888, '结束条件：T1 成功，T2′ 成功', size=24, anchor='middle')
    d.text(280, 930, '反复提交旧结果，不会修复过时计算', size=22, color=RUST, anchor='middle')
    d.save()



def pg_row_versions():
    d = Drawing('pg-row-versions', 854, '更新生成新行，旧行暂时仍有用途', '教学模型：行标记是事务身份，不是提交顺序')
    for y, key, old, new in [(126, '甲', '100', '90'), (398, '乙', '40', '50')]:
        d.text(32, y, key + '：T101 更新，尚未提交', size=24, weight=600)
        for x, title, xmin, xmax, fill in [(32, '旧行：' + old, '100', '101', WHITE),
                                         (312, '新行：' + new, '101', '0', PEACH)]:
            d.rect(x, y+24, 216, 166, fill)
            d.text(x+108, y+63, title, size=25, weight=600, anchor='middle')
            d.text(x+108, y+109, 'xmin = ' + xmin, size=24, anchor='middle')
            d.text(x+108, y+155, 'xmax = ' + xmax, size=24, anchor='middle')
        d.arrow([(256,y+107),(304,y+107)], color='rust')
        d.text(280, y+223, '创建者 / 替换者决定版本怎样被解释', size=22, color=MUTED, anchor='middle')
    d.rule(682)
    d.text(280, 730, '旧行创建于 T100，替换动作属于 T101', size=23, anchor='middle')
    d.text(280, 772, '新行创建于 T101；xmax=0 表示尚无替换', size=22, anchor='middle')
    d.text(280, 822, '箭头：生成新版本；省略索引与页面布局', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_snapshot_hole():
    d = Drawing('pg-snapshot-hole', 920, '编号上界之内，也有未完成的空洞', '教学快照 S：101:103:101 · 顶层事务，无回绕')
    d.rect(32, 112, 496, 111, GREEN)
    d.text(54, 148, 'S.xmin = 101，S.xmax = 103', size=25, weight=600)
    d.text(54, 190, 'S.active = {101}：取快照时未完成', size=23)
    rows = [(257, '100 < 101', '取快照前已提交；不在进行中范围', WHITE, INK),
            (389, '101 ∈ {101}', '取快照时未完成；之后仍被 S 排除', PEACH, RUST),
            (521, '102 < 103', '不在集合，且已提交；可以使用', GREEN, TEAL),
            (653, '编号 ≥ 103', '相对 S 尚未完成；不纳入此次视图', WHITE, MUTED)]
    for y, title, detail, fill, color in rows:
        d.rect(32, y, 496, 105, fill)
        d.text(54, y+36, title, size=26, weight=600, color=color)
        d.text(54, y+78, detail, size=22, color=color)
    d.rule(793)
    d.text(280, 836, '快照时已结束 ≠ 现在已经结束', size=24, anchor='middle')
    d.text(280, 881, '行是否可见，还要检查创建与替换事务', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_snapshot_readers():
    d = Drawing('pg-snapshot-readers', 1030, '后来提交，不会重写旧快照的事实', '教学时序：R 只读 Repeatable Read · 下为时间')
    rows = [(112, '① T101 更新额度，尚未提交', '甲、乙的新版本为 (90,50)', PEACH),
            (278, '② T102 后取得编号，却先提交', '只把无关备注改成“已核”', GREEN),
            (444, '③ R 第一次 SELECT，固定 S', 'S=101:103:101 → 额度 (100,40)', WHITE),
            (610, '④ T101 提交两份额度更新', '当前已提交额度变成 (90,50)', GREEN)]
    for y, title, detail, fill in rows:
        d.rect(32, y, 496, 123, fill)
        d.text(52, y+37, title, size=24, weight=600)
        d.text(52, y+85, detail, size=23)
    for y in [243, 409, 575, 741]:
        d.arrow([(280,y),(280,y+26)], color='teal')
    d.rect(32, 778, 496, 151, WHITE)
    d.text(52, 815, '⑤ R 再查：仍为 (100,40)', size=24, weight=600)
    d.text(52, 861, 'N 的新快照：得到 (90,50)', size=24, color=TEAL)
    d.text(52, 904, 'R 的 S 不变；结束事务才退出旧视图', size=22)
    d.text(280, 987, '100、101、102 是事务编号，不是时间', size=22, color=MUTED, anchor='middle')
    d.save()



def pg_hot_chain():
    d = Drawing('pg-hot-chain', 1040, '入口不变，快照决定选哪个版本', '教学模型：同一表页 42 · 箭头表示引用或后继')
    d.card(32, 112, 496, 88, 'B-tree：键 7 → TID (42,1)', '只有 id 索引；balance 没有索引', size=25)
    d.arrow([(280,208),(280,244)], color='teal')
    d.rect(32, 252, 496, 454, WHITE)
    d.text(52, 290, '表页 42：新旧版本都在本页', size=25, weight=600)
    d.rect(56, 316, 448, 142, WHITE)
    d.text(76, 352, '槽位 1 → 旧行：id=7，额度 100', size=24, weight=600)
    d.text(76, 394, 'xmin=100，xmax=101', size=24)
    d.text(76, 435, 'HOT 后继：t_ctid=(42,4)', size=23, color=RUST)
    d.arrow([(280,466),(280,510)], color='rust')
    d.rect(56, 518, 448, 156, GREEN)
    d.text(76, 555, '槽位 4 → 新行：id=7，额度 90', size=24, weight=600)
    d.text(76, 599, 'xmin=101，xmax=0', size=24)
    d.text(76, 643, 'heap-only：没有独立索引入口', size=23, color=TEAL)
    d.text(32, 753, 'T101 提交后，两个读者都从槽位 1 进入', size=23, weight=600)
    d.card(32, 782, 496, 88, 'R：旧快照 → 在旧行停下 → 100', fill=WHITE, size=24)
    d.card(32, 893, 496, 88, 'N：新快照 → 沿链到新行 → 90', fill=GREEN, color=TEAL, size=24)
    d.text(280, 1015, '槽位号不是行数据的字节偏移', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_hot_prune():
    d = Drawing('pg-hot-prune', 1020, '旧数据可回收，外部入口还要保留', '教学模型：先保留旧版本，再满足回收条件')
    for y, title, root, fill in [(112, '① 清理前：旧读者仍可能需要 100', '槽位 1 → 旧行 100 → 槽位 4', WHITE),
                                 (533, '② 清理后：旧版本已无人需要', '槽位 1：LP_REDIRECT → 槽位 4', GREEN)]:
        d.rect(32, y, 496, 320, fill)
        d.text(52, y+37, title, size=24, weight=600)
        d.text(52, y+88, '索引：键 7 → (42,1)　保持不变', size=23)
        d.arrow([(280,y+103),(280,y+134)], color='teal')
        d.rect(52, y+145, 456, 58, WHITE)
        d.text(280, y+182, root, size=23, anchor='middle')
        d.arrow([(280,y+211),(280,y+240)], color='teal')
        d.text(280, y+278, '槽位 4 → 新行 90', size=25, color=TEAL, weight=600, anchor='middle')
    d.text(280, 472, '旧快照结束，满足回收条件并取得同步', size=22, anchor='middle')
    d.arrow([(280,484),(280,522)], color='rust')
    d.text(280, 902, '可回收：旧行 100 的数据区域', size=24, color=TEAL, anchor='middle')
    d.text(280, 949, '仍保留：索引引用的根槽位 1', size=24, color=RUST, anchor='middle')
    d.text(280, 994, '清理并整理页内空间；不是运行追踪', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_ios_candidates():
    d = Drawing('pg-ios-candidates', 1020, '数值在索引里，能否使用仍要判断', '教学模型：T101 已提交，旧快照 R 仍在')
    d.text(32, 124, '同一个 id=7，暂存两份索引候选', size=25, weight=600)
    d.card(32, 150, 496, 86, '额度 100 → TID (42,1)', fill=WHITE, size=25)
    d.card(32, 256, 496, 86, '额度 90 → TID (42,4)', fill=PEACH, size=25)
    d.arrow([(280,350),(280,390)], color='rust')
    d.card(32, 398, 496, 100, 'V[42] = 0：没有整页保证', '0 不等于不可见；必须检查表行', PEACH, RUST, size=25)
    d.arrow([(280,506),(280,548)], color='rust')
    d.rect(32, 556, 496, 240, WHITE)
    d.text(52, 597, '访问表页 42，按各自快照判断', size=24, weight=600)
    d.text(52, 652, 'R：接受旧版本，排除新版本', size=24)
    d.text(52, 704, 'N：排除旧版本，接受新版本', size=24, color=TEAL)
    d.text(52, 757, '候选检查顺序不按本图固定', size=22, color=MUTED)
    d.arrow([(280,804),(280,846)], color='teal')
    d.card(32, 854, 496, 90, '从通过检查的索引项取值', 'R → 100；N → 90；各返回一行', GREEN, TEAL, size=25)
    d.text(280, 991, '箭头：检查流程 · 未运行数据库', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_ios_lifecycle():
    d = Drawing('pg-ios-lifecycle', 1050, '撤销保证要及时，重建保证要有依据', '教学时序：页 42 · 向下表示事件先后')
    rows = [(112, '① 初始已确认：V[42] = 1', '索引中的 100 可直接返回', '表页此前满足全部可见条件', GREEN),
            (344, '② T101 更新：V[42] = 0', '额度 100 → 90，建立新索引项', '新入口发布前，先撤销整页保证', PEACH),
            (576, '③ T101 提交：V[42] 仍为 0', '旧快照 R 还要 100；N 要 90', '提交不等于对所有快照可见', WHITE),
            (808, '④ 条件满足，VACUUM → V = 1', '清旧行、旧索引项，核对整页', '此后新查询可直接采用索引的 90', GREEN)]
    for y, title, detail, condition, fill in rows:
        d.rect(32, y, 496, 177, fill)
        d.text(52, y+38, title, size=24, weight=600)
        d.text(52, y+91, detail, size=23)
        d.text(52, y+143, condition, size=22, color=MUTED)
    for y in [297,529,761]:
        d.arrow([(280,y),(280,y+37)], color='teal')
    d.text(280, 1022, '④ 还要求 R 结束且其他保护条件允许', size=22, anchor='middle')
    d.save()


def pg_ssi_write_skew():
    d = Drawing('pg-ssi-write-skew', 936, '各自保留旧视图，仍可能一起做错', '教学模型：Repeatable Read · 向下为事件推进')
    d.card(32, 112, 496, 92, '初始：甲在岗，乙在岗', '业务不变量：人数至少为 1', GREEN, TEAL, size=25)
    d.arrow([(280,212),(280,253)], color='teal')
    d.rect(32, 261, 496, 158, WHITE)
    d.text(52, 300, 'A 读人数 → 2，批准甲下班', size=24, weight=600)
    d.text(52, 352, 'B 读人数 → 2，批准乙下班', size=24, weight=600)
    d.text(52, 395, '两次读取都在任何更新之前', size=22, color=MUTED)
    d.arrow([(280,427),(280,468)], color='rust')
    d.rect(32, 476, 496, 158, PEACH)
    d.text(52, 515, 'A：只修改甲 → 离岗', size=25)
    d.text(52, 566, 'B：只修改乙 → 离岗', size=25)
    d.text(52, 610, '没有同一行的写写冲突', size=22, color=RUST)
    d.arrow([(280,642),(280,683)], color='rust')
    d.card(32, 691, 496, 112, '两笔都可提交 → 在岗人数 0', '快照稳定，业务规则仍被破坏', PEACH, RUST, size=25)
    d.text(280, 863, 'A：甲的申请；B：乙的申请', size=23, anchor='middle')
    d.text(280, 907, '这不是脏读，也不是覆盖同一行', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_ssi_dependencies():
    d = Drawing('pg-ssi-dependencies', 848, '两条顺序要求，无法同时满足', 'rw 箭头：读者 → 改变其读取依据的写者')
    d.card(32, 112, 496, 110, 'A：甲申请下班', '读乙在岗；写甲离岗', WHITE, size=26)
    d.card(32, 496, 496, 110, 'B：乙申请下班', '读甲在岗；写乙离岗', WHITE, size=26)
    d.arrow([(72,230),(72,488)], color='rust')
    d.arrow([(488,488),(488,230)], color='teal')
    d.text(280, 315, 'A → B：A 读旧乙，B 改乙', size=24, color=RUST, anchor='middle')
    d.text(280, 369, 'B → A：B 读旧甲，A 改甲', size=24, color=TEAL, anchor='middle')
    d.text(280, 433, '要求 A 在 B 前，也要求 B 在 A 前', size=23, anchor='middle')
    d.rule(654)
    d.text(280, 703, '这是依赖环，不是线程等待图', size=24, weight=600, anchor='middle')
    d.text(280, 755, '不表示消息方向或实际提交顺序', size=23, color=MUTED, anchor='middle')
    d.text(280, 807, '图用于解释异常，不是完整 SSI 算法', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_ssi_retry():
    d = Drawing('pg-ssi-retry', 1010, '重做判断，才能得到合法的业务结果', '教学结局之一：A 成功，B 失败 · 向下为步骤')
    rows = [(112, '① A 提交：甲离岗，乙仍在岗', 'B 的旧尝试失败并回滚：40001', PEACH),
            (318, '② B′：开始新的 Serializable 事务', '重读人数 → 1，放弃旧的批准依据', WHITE),
            (524, '③ 业务判断：拒绝乙下班', '不把乙改成离岗，正常结束事务', GREEN),
            (730, '④ 最终：甲离岗，乙继续值班', '在岗人数 = 1，规则仍成立', GREEN)]
    for y, title, detail, fill in rows:
        d.rect(32, y, 496, 145, fill)
        d.text(52, y+40, title, size=23, weight=600)
        d.text(52, y+100, detail, size=23)
    for y in [265,471,677]:
        d.arrow([(280,y),(280,y+43)], color='teal')
    d.text(280, 928, '冲突回滚 ≠ 业务拒绝下班', size=24, anchor='middle')
    d.text(280, 975, '不承诺固定失败者或固定报错时机', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_group_frontier():
    d = Drawing('pg-group-frontier', 1010, '写出到 240，还不等于持久化到 240', '教学位置：KiB · 省略共同基址与实际记录布局')
    d.card(32, 112, 496, 100, '提交目标：A=160，B=200，C=240', '目标是提交记录结束位置，不是事务号', size=24)
    d.rect(32, 260, 496, 240, PEACH)
    d.text(52, 303, '① 已写出：W=240，F=120', size=25, weight=600)
    d.text(52, 360, '日志可能仍在易失缓存里', size=24)
    d.text(52, 414, '120 < 160、200、240', size=25, color=RUST)
    d.text(52, 468, '三笔的本地持久化义务均未满足', size=23, color=RUST)
    d.arrow([(500,508),(500,566)], color='teal')
    d.text(52, 548, '完成所选方法要求的同步', size=22)
    d.rect(32, 574, 496, 240, GREEN)
    d.text(52, 617, '② 已可靠刷新：F=240', size=25, weight=600)
    d.text(52, 674, '240 ≥ 160；240 ≥ 200；240 ≥ 240', size=23)
    d.text(52, 728, '一份连续前缀，覆盖三个目标', size=24, color=TEAL)
    d.text(52, 782, '各自继续完成事务结束与响应', size=23, color=TEAL)
    d.rule(857)
    d.text(280, 904, 'W：写出前沿；F：已持久化前沿', size=23, anchor='middle')
    d.text(280, 957, '假设写出与同步可区分；不是运行追踪', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_group_followers():
    d = Drawing('pg-group-followers', 1040, '等别人完成后，先重查自己的条件', '教学时序：位置单位 KiB · 向下表示事件推进')
    rows = [(112, '① A 请求刷新到 160，F=120', '准备 I/O 时，完整日志前缀已到 240', WHITE),
            (330, '② A 负责一次写出与同步', 'B、C 等待；完成后公布 F=240', GREEN),
            (548, '③ B、C 重检目标 200、240', '条件已满足 → 跳过重复同步', GREEN),
            (766, '④ 后来的 D：目标 280', '240 < 280 → 仍要等后续刷新', PEACH)]
    for y, title, detail, fill in rows:
        d.rect(32, y, 496, 152, fill)
        d.text(52, y+42, title, size=24, weight=600)
        d.text(52, y+105, detail, size=23)
    for y in [272,490,708]:
        d.arrow([(280,y),(280,y+47)], color='teal')
    d.text(280, 970, '共享 I/O；A、B、C 仍是独立事务', size=23, anchor='middle')
    d.text(280, 1014, '不保证固定领头者、批量或响应先后', size=22, color=MUTED, anchor='middle')
    d.save()


def pg_checkpoint_moving_pages():
    d = Drawing('pg-checkpoint-moving-pages', 1060, '各页陆续写回，不必同时最新', '教学时序 · 向下为时间 · 位置单位 KiB')
    rows = [(112, '① 开始前：内存 A80、B60', '磁盘 A0、B0；旧修改日志已可靠保存', WHITE),
            (270, '② 建立重做起点 R=100', '固定本轮需要承接的旧历史', GREEN),
            (428, '③ A 更新到 120，再写回 A120', '磁盘 A120、B0', WHITE),
            (586, '④ B 更新到 140；A 又更新到 160', '内存 A160、B140；磁盘 A120、B0', PEACH),
            (744, '⑤ 写回 B140，完成必要同步', '磁盘 A120、B140；A160 仍脏', GREEN)]
    for y, title, detail, fill in rows:
        d.rect(32,y,496,120,fill)
        d.text(50,y+38,title,size=23,weight=600)
        d.text(50,y+87,detail,size=22)
    for y in [239,397,555,713]:
        d.arrow([(280,y),(280,y+22)], color='teal')
    d.rule(904)
    d.text(280,948,'旧历史已承接 ≠ 内存再无脏页',size=25,anchor='middle')
    d.text(280,995,'A160 可由 R 之后的 WAL 补齐',size=24,color=TEAL,anchor='middle')
    d.text(280,1035,'省略其他页、提交记录与真实日志布局',size=21,color=MUTED,anchor='middle')
    d.save()


def pg_checkpoint_redo_start():
    d = Drawing('pg-checkpoint-redo-start', 950, '完成记录的位置，不是重做起点', '教学对照 · 假设相关事务均已同步提交')
    d.card(32,112,496,104,'完成记录 C=200，内含 redo=100', '崩溃后磁盘：A120、B140',size=24)
    d.rect(32,265,496,245,GREEN)
    d.text(52,309,'正确：从 R=100 开始扫描',size=25,weight=600)
    d.text(52,369,'解释 120、140、160 等后续记录',size=23)
    d.text(52,428,'找到尚未落盘的 A160 修改',size=24,color=TEAL)
    d.text(52,484,'最终：A160、B140',size=25,color=TEAL,weight=600)
    d.rect(32,557,496,245,PEACH)
    d.text(52,601,'错误：从 C=200 开始扫描',size=25,weight=600)
    d.text(52,661,'跳过 160，日志补齐路线被切断',size=23)
    d.text(52,720,'磁盘仍是 A120，内存 A160 已丢',size=23,color=RUST)
    d.text(52,776,'已确认的修改无法恢复',size=25,color=RUST,weight=600)
    d.rule(845)
    d.text(280,889,'保留扫描范围，才能容许数据页落后',size=23,anchor='middle')
    d.text(280,931,'不是重放业务 SQL，也不是实际恢复追踪',size=21,color=MUTED,anchor='middle')
    d.save()


def pg_checkpoint_publication():
    d = Drawing('pg-checkpoint-publication', 970, '先完成承接，再发布恢复入口', '教学顺序 · 两个故障点只取明确的持久化边界')
    d.card(32,112,496,110,'① 可靠保存本轮必需数据与状态', '不能只有 write 返回；还需必要同步',fill=WHITE,size=24)
    d.text(52,269,'此时若尚未写新完成记录就崩溃：',size=22)
    d.text(52,310,'仍使用此前已发布的检查点',size=24,color=RUST)
    d.arrow([(500,230),(500,348)],color='teal')
    d.card(32,364,496,110,'② 写并刷新完整的完成记录', 'C=200；记录内保存 R=100',fill=GREEN,size=24)
    d.arrow([(280,485),(280,533)],color='teal')
    d.card(32,550,496,110,'③ 持久更新 pg_control 指向 C', '启动由 C 找到 R，再从 R 扫描',fill=GREEN,size=24)
    d.text(52,715,'此步可靠完成后若崩溃：',size=23)
    d.text(52,762,'采用新入口，从 R=100 恢复',size=24,color=TEAL)
    d.rule(810)
    d.text(280,853,'仅建立 R，不代表本轮检查点已完成',size=23,anchor='middle')
    d.text(280,900,'不推断控制文件写入途中或损坏的结果',size=21,color=MUTED,anchor='middle')
    d.text(280,943,'完整协议还包括其他持久状态的协调',size=21,color=MUTED,anchor='middle')
    d.save()


def linux_vfs_open_state():
    d = Drawing('linux-vfs-open-state', 970, '共享数据，不等于共享读取进度', '教学引用图 · 箭头表示关联或持有关系')
    d.card(32,112,496,80,'目录中的名字：app.log',size=25)
    d.arrow([(280,202),(280,240)],color='teal')
    d.card(32,252,496,104,'文件身份 I17', '内容：ABCDEF（没有复制数据）',fill=GREEN,size=25)
    d.card(32,450,236,110,'打开对象 X', '偏移 = 4',size=24)
    d.card(292,450,236,110,'打开对象 Y', '偏移 = 2',size=24)
    d.arrow([(150,440),(150,366)],color='teal')
    d.arrow([(410,440),(410,366)],color='teal')
    for x,title in [(32,'fd 3'),(208,'fd 4'),(384,'fd 5')]:
        d.card(x,690,144,76,title,size=25)
    d.arrow([(104,680),(104,615),(150,615),(150,570)],color='teal')
    d.arrow([(280,680),(280,595),(220,595),(220,570)],color='teal')
    d.arrow([(456,680),(456,615),(410,615),(410,570)],color='teal')
    d.text(280,818,'3 读 AB；4 接着读 CD；5 独立读 AB',size=23,anchor='middle')
    d.rule(850)
    d.text(280,894,'dup 共享 X；再次 open 新建 Y',size=24,anchor='middle')
    d.text(280,940,'省略 dentry、挂载与其他内核中间结构',size=21,color=MUTED,anchor='middle')
    d.save()


def linux_vfs_unlink_lifetime():
    d = Drawing('linux-vfs-unlink-lifetime', 1070, '同名新文件，不会接管旧描述符', '教学时序 · 向下为时间 · 旧对象无其他持有者')
    rows = [(112,'① unlink，再创建同名 app.log','新名字 → I23，内容 XYZ；新 fd 6',GREEN),
            (314,'② 旧引用仍通往 I17：ABCDEF','3、4 → X，偏移 4；5 → Y，偏移 2',PEACH),
            (516,'③ 沿各自对象继续读取','各自推进打开对象里的偏移',WHITE),
            (718,'④ 关闭 3、4，仍有 5 引用 Y','再关闭 5 → I17 才满足回收条件',GREEN)]
    for y,title,detail,fill in rows:
        d.rect(32,y,496,140,fill)
        d.text(50,y+42,title,size=23,weight=600)
        if y == 516:
            d.text(50,y+80,'4 读 EF → X 偏移 6',size=22)
            d.text(50,y+118,'6 读 XYZ → Z 偏移 3',size=22)
        else:
            d.text(50,y+103,detail,size=22)
    for y in [263,465,667]:
        d.arrow([(280,y),(280,y+38)],color='teal')
    d.rule(902)
    d.text(280,949,'I17 硬链接数为 0，仍可被打开引用持有',size=23,anchor='middle')
    d.text(280,995,'名称、打开引用、偏移：三种不同状态',size=24,anchor='middle')
    d.text(280,1043,'图中排除其他硬链接、映射与后台持有关系',size=21,color=MUTED,anchor='middle')
    d.save()


def linux_pagecache_shared():
    d = Drawing('linux-pagecache-shared', 960, '独立打开状态，共用文件缓存', '教学模型 · 实线：关联 · 虚线：稍后写回路径')
    d.card(32,112,236,108,'写者 fd 3', '偏移 100 写 XY',size=24)
    d.card(292,112,236,108,'读者 fd 5', '偏移 100 读得 XY',size=24)
    d.arrow([(150,230),(150,287),(240,287),(240,338)],color='teal')
    d.arrow([(410,230),(410,287),(320,287),(320,338)],color='teal')
    d.rect(32,350,496,198,GREEN)
    d.text(52,392,'I17 的共享页缓存 P0',size=25,weight=600)
    d.text(52,448,'字节 100、101：XY',size=25)
    d.text(52,509,'D=1：待写回；W=0：尚未接手',size=23,color=TEAL)
    d.arrow([(280,560),(280,651)],color='rust',dash=True)
    d.card(32,665,496,110,'设备稳定存储：仍是 AB', 'write 返回 2，尚未要求 fsync',fill=PEACH,size=25)
    d.rule(820)
    d.text(280,865,'读者可见 ≠ 已获得断电持久化保证',size=24,anchor='middle')
    d.text(280,910,'P0 大小按 4096 字节设定，非磁盘扇区',size=21,color=MUTED,anchor='middle')
    d.text(280,944,'仅标出字节 100、101；其余内容不变',size=21,color=MUTED,anchor='middle')
    d.save()


def linux_pagecache_redirty():
    d = Drawing('linux-pagecache-redirty', 1080, '旧写回结束，不能抹掉新修改', '教学时序 · 向下为时间 · D：脏，W：写回中')
    rows = [(112,'① write 返回 2；缓存 XY','D=1，W=0：有待写回工作',WHITE),
            (279,'② 本轮接手 XY，I/O 尚未结束','D=0，W=1：不代表已经持久化',WHITE),
            (446,'③ 再改 Y → Z；缓存变成 XZ','D=1，W=1：新旧两份责任并存',PEACH),
            (613,'④ 旧轮完成：只结束 W','D=1，W=0：XZ 仍需再次写回',GREEN),
            (780,'⑤ 下一轮写回 XZ，期间不再修改','D=0，W=0：本轮也已结束',GREEN)]
    for y,title,detail,fill in rows:
        d.rect(32,y,496,125,fill)
        d.text(50,y+39,title,size=23,weight=600)
        d.text(50,y+94,detail,size=23)
    for y in [245,412,579,746]:
        d.arrow([(280,y),(280,y+25)],color='teal')
    d.rule(944)
    d.text(280,985,'选定旧轮只携带 XY，不承诺写回快照',size=22,anchor='middle')
    d.text(280,1027,'D=0、W=0 不等于 fsync 已成功',size=24,color=RUST,anchor='middle')
    d.text(280,1065,'省略块级标记、索引标签与同步保护',size=21,color=MUTED,anchor='middle')
    d.save()


def linux_mmap_fault():
    d = Drawing('linux-mmap-fault', 1050, '映射成功以后，缺页才兑现具体数据', '教学模型：4096 字节一页 · 冷缓存的一条成功路径')
    rows = [
        (112, '① 建立映射区域 VMA', 'a = 0x40000000，映射文件偏移 4096', '权限：只读；目标页表项：尚未建立', WHITE),
        (284, '② 读取 a + 0x34 → 缺页', '文件偏移 = 0x1000 + 0x34', '= 0x1034：P1 内偏移 52 的字节', PEACH),
        (456, '③ 取得文件页 P1 的有效数据', '缓存原先没有 P1：读取，可能等待', '教学物理页 F42：页内偏移 52 是 K', WHITE),
        (628, '④ 建立只读页表项', '甲的虚拟页 → P1 / F42', '文件、偏移、权限与数据有效性须一致', GREEN),
        (800, '⑤ 重试原来的内存读取', 'CPU 翻译到 F42，读取页内偏移 52', '甲得到 K，继续执行索引器', GREEN),
    ]
    for y, title, first, second, fill in rows:
        d.rect(32, y, 496, 140, fill)
        d.text(50, y + 36, title, size=25, weight=600)
        d.text(50, y + 78, first, size=22)
        d.text(50, y + 116, second, size=22, color=MUTED)
    for y in [252, 424, 596, 768]:
        d.arrow([(280, y + 5), (280, y + 26)], color='teal')
    d.rule(968)
    d.text(280, 1006, '省略预读与重试；箭头不是设备请求计数', size=22, color=MUTED, anchor='middle')
    d.save()


def linux_mmap_sharing():
    d = Drawing('linux-mmap-sharing', 1080, '不同的虚拟地址，接到同一份文件页', '教学模型：同一文件 I17、同一偏移、P1 保持驻留')
    for x, name, addr in [(32, '进程甲', '0x40000034'), (298, '进程乙', '0x70000034')]:
        d.rect(x, 114, 230, 182)
        d.text(x + 115, 151, name, size=26, weight=600, anchor='middle')
        d.text(x + 115, 194, addr, size=23, anchor='middle')
        d.text(x + 115, 233, '各自的只读页表项', size=22, anchor='middle')
        d.text(x + 115, 272, '页内偏移 52', size=22, color=MUTED, anchor='middle')
    d.arrow([(147, 302), (147, 334), (225, 388)], color='teal')
    d.arrow([(413, 302), (413, 334), (335, 388)], color='teal')
    d.text(280, 362, '地址翻译', size=22, color=TEAL, anchor='middle')
    d.card(80, 396, 400, 100, '同一个缓存页 P1 / F42', '页内偏移 52 的字节：K', GREEN, size=25)
    d.arrow([(280, 504), (280, 554)], dash=True)
    d.card(80, 568, 400, 100, '文件 I17 的第二页 P1', '文件偏移 4096—8191', size=25)
    d.text(280, 711, '虚线：文件页的身份关系', size=22, color=MUTED, anchor='middle')
    d.rule(744)
    d.text(32, 789, '随后，甲解除自己的映射', size=26, weight=600)
    d.card(32, 814, 230, 100, '甲：映射已撤销', 'a 不再提供该访问', PEACH, RUST, size=24)
    d.card(298, 814, 230, 100, '乙：仍有映射', 'b 仍可以读到 K', GREEN, size=24)
    d.arrow([(413, 922), (413, 959), (350, 959)], color='teal')
    d.card(80, 930, 268, 58, 'P1 / F42 仍被引用', fill=GREEN, size=23)
    d.text(280, 1034, '全部解除映射，也不要求立即清空页缓存', size=22, color=MUTED, anchor='middle')
    d.save()



def linux_epoll_ready():
    d = Drawing('linux-epoll-ready', 1040, '长期登记不变，只有就绪线索进入本轮', '教学模型：A=fd 7，B=fd 8，C=fd 9 · 默认水平触发')
    d.card(32, 112, 496, 90, '应用 → E：登记 A、B、C 的 EPOLLIN', 'epoll_ctl(ADD) 建立持续的关注关系', size=23)
    for x, name in [(32, 'A / fd 7'), (204, 'B / fd 8'), (376, 'C / fd 9')]:
        d.arrow([(x + 76, 210), (x + 76, 250)], dash=True)
        d.card(x, 262, 152, 88, name, '登记保留', size=23)
    d.arrow([(280, 358), (280, 399)], color='teal')
    d.card(56, 410, 448, 100, 'B 的接收缓冲：Hi', 'A、C 仍为空；对端均未关闭', PEACH, size=25)
    d.arrow([(280, 518), (280, 552)], color='teal')
    d.card(56, 562, 448, 100, '对象唤醒 → epoll 回调', '把 B 接入就绪候选，唤醒等待者', size=25)
    d.arrow([(280, 670), (280, 704)], color='teal')
    d.card(56, 714, 448, 100, 'epoll_wait：复查后报告 B', '返回标记 B 与 EPOLLIN，不搬走 Hi', GREEN, size=25)
    d.rule(850)
    d.text(280, 895, '虚线：持续登记；实线：本次处理顺序', size=22, color=MUTED, anchor='middle')
    d.text(280, 939, '重复通知可以合并，不是数据包日志', size=24, weight=600, anchor='middle')
    d.text(280, 987, '登记时也检查已就绪状态，避免只等新变化', size=22, color=MUTED, anchor='middle')
    d.save()


def linux_epoll_level():
    d = Drawing('linux-epoll-level', 1070, '缓冲是否有数据，与候选是否保留分开看', '教学时序：只有 B 收到 Hi；A、C 为空且未关闭')
    rows = [
        (112, '① B 收到 Hi', '接收缓冲：Hi；就绪候选：B', '长期关注 A、B、C 的登记仍存在', PEACH),
        (282, '② 第一次 wait 报告 B；应用读 H', '接收缓冲：i；就绪候选：B', '水平触发交付时，B 已重新排队', GREEN),
        (452, '③ 第二次 wait 仍报告 B；应用读 i', '接收缓冲：空；就绪候选：B', '读取不会直接同步删除候选项', GREEN),
        (622, '④ 第三次 wait 重新检查 B', 'B 已无可报告条件 → 移出候选', '候选为空，但 A、B、C 仍受关注', WHITE),
        (792, '⑤ 受保护地复查并建立等待', '没有事件时，线程才可以睡眠', '后续 C 到来：候选与唤醒协议接手', WHITE),
    ]
    for y, title, first, second, fill in rows:
        d.rect(32, y, 496, 140, fill)
        d.text(48, y + 35, title, size=23, weight=600)
        d.text(48, y + 78, first, size=23)
        d.text(48, y + 116, second, size=22, color=MUTED)
    for y in [252, 422, 592, 762]:
        d.arrow([(280, y + 4), (280, y + 24)], color='teal')
    d.rule(962)
    d.text(280, 1003, '时间向下推进 · 此图省略并发与错误分支', size=22, color=MUTED, anchor='middle')
    d.text(280, 1040, '候选是复查责任，不是缓冲状态快照', size=24, color=TEAL, anchor='middle')
    d.save()



def linux_futex_handoff():
    d = Drawing('linux-futex-handoff', 1070, '所有权靠原子操作取得，等待交给内核', '教学模型：同进程 A、B · 锁字 L 初始 0，计数 X 初始 0')
    rows = [
        (112, '① A：CAS 把 L 从 0 改成 1', '成功取得锁；X 目前为 0', '无竞争获取：只需用户态原子操作', GREEN),
        (282, '② B：CAS 失败，exchange 1 → 2', 'A 仍持锁；B 标记竞争后 WAIT(2)', '选定此时序：B 已经入队等待', PEACH),
        (452, '③ A：X 加到 1，释放 L：2 → 0', '旧值是 2 → 发起 WAKE，最多唤醒 1 人', 'B 获得再次竞争的机会，尚未持锁', WHITE),
        (622, '④ B：exchange 读到 0，写入 2', '这次才取得锁；读取 X=1，再加到 2', '保留 2：不丢弃可能仍有的唤醒责任', GREEN),
        (792, '⑤ B：释放 L：2 → 0，再 WAKE', '无其他等待者：唤醒数量可以为 0', '本次结束：L=0，X=2', GREEN),
    ]
    for y, title, first, second, fill in rows:
        d.rect(32, y, 496, 140, fill)
        d.text(48, y + 35, title, size=23, weight=600)
        d.text(48, y + 78, first, size=22)
        d.text(48, y + 116, second, size=22, color=MUTED)
    for y in [252, 422, 592, 762]:
        d.arrow([(280, y + 4), (280, y + 24)], color='teal')
    d.rule(962)
    d.text(280, 1003, '箭头表示时间推进，不是实测线程轨迹', size=22, color=MUTED, anchor='middle')
    d.text(280, 1040, 'L=2 不是人数，也不等于刚被唤醒者持锁', size=23, color=TEAL, anchor='middle')
    d.save()


def linux_futex_check_sleep():
    d = Drawing('linux-futex-check-sleep', 910, '唤醒先到，不代表后来就该直接睡下', '另一条教学时序：释放早于 WAIT 检查 · 无新增竞争者')
    rows = [
        (112, '① B 标记 L：1 → 2', '知道 A 仍持锁，准备执行 WAIT(2)', '此刻 B 尚未进入内核等待队列', PEACH),
        (282, '② A 先释放 L：2 → 0，再 WAKE', '队列中没有 B，唤醒数量为 0', 'L 已经改变，不能再按旧判断入睡', WHITE),
        (452, '③ B 进入 WAIT：期望 L=2', '内核检查到 L=0，与期望值不同', '返回 EAGAIN，不把 B 留在队列里睡眠', GREEN),
        (622, '④ B 重试 exchange：旧值为 0', '原子地把 L 改为 2，成功取得锁', '由用户态继续推进，不再等待旧通知', GREEN),
    ]
    for y, title, first, second, fill in rows:
        d.rect(32, y, 496, 140, fill)
        d.text(48, y + 35, title, size=23, weight=600)
        d.text(48, y + 78, first, size=22)
        d.text(48, y + 116, second, size=22, color=MUTED)
    for y in [252, 422, 592]:
        d.arrow([(280, y + 4), (280, y + 24)], color='teal')
    d.rule(796)
    d.text(280, 837, '比较与阻塞必须衔接，避免双方都错过', size=24, color=TEAL, anchor='middle')
    d.text(280, 878, '若 B 先建立等待，就由后续 WAKE 接住它', size=22, color=MUTED, anchor='middle')
    d.save()



def linux_pidns_views():
    d = Drawing('linux-pidns-views', 860, '同一进程，可以有两套 PID 表示', '教学模型：N1 是 N0 的子命名空间 · 不复制进程')
    d.text(147, 132, '外层视图 N0', size=25, weight=600, anchor='middle')
    d.text(413, 132, '内层视图 N1', size=25, weight=600, anchor='middle')
    rows = [
        (160, 'P：4200', '监督者只属于 N0', 'P：没有对应 PID', '不能用外层编号寻找 P', WHITE, PEACH),
        (340, 'I：4201', '同一个初始化进程 I', 'I：1', '同一个初始化进程 I', GREEN, GREEN),
        (520, 'W：4202', '同一个工作进程 W', 'W：2', '同一个工作进程 W', WHITE, WHITE),
    ]
    for y, left, ld, right, rd, lf, rf in rows:
        d.card(32, y, 230, 112, left, ld, lf, size=24)
        d.card(298, y, 230, 112, right, rd, rf, size=24)
        if y != 160:
            d.arrow([(269, y + 54), (291, y + 54)], color='teal')
        else:
            d.text(280, y + 63, '×', size=25, color=RUST, anchor='middle')
    d.rule(680)
    d.text(280, 724, '查找目标需要：命名空间 + 该处的编号', size=24, weight=600, anchor='middle')
    d.text(280, 770, '箭头仅表示编号对应，不表示复制或父子关系', size=22, color=MUTED, anchor='middle')
    d.text(280, 817, '4200、4201、4202、1、2 均为教学假设', size=22, color=MUTED, anchor='middle')
    d.save()


def linux_pidns_lifecycle():
    d = Drawing('linux-pidns-lifecycle', 1050, '局部 PID 1，把创建与结束组织起来', '教学模型：P → I → W 是父子关系 · 下方两栏互斥')
    d.card(32, 112, 496, 100, 'P 创建 N1 中第一个进程 I', 'I 的编号：N0 中 4201，N1 中 1', size=25)
    d.arrow([(280, 220), (280, 250)], color='teal')
    d.card(32, 262, 496, 100, 'I 再 fork 工作进程 W', 'W 的编号：N0 中 4202，N1 中 2', size=25)
    d.arrow([(280, 370), (280, 398), (147, 425), (147, 452)], color='teal')
    d.arrow([(280, 398), (413, 425), (413, 452)], color='rust')
    for x, title, fill, color in [(32, '正常结束', GREEN, TEAL), (298, 'I 提前退出', PEACH, RUST)]:
        d.rect(x, 464, 230, 414, fill)
        d.text(x + 115, 504, title, size=26, weight=600, color=color, anchor='middle')
    for x, lines in [
        (147, [(550, '① W 先退出'), (590, 'I 等待 PID 2'), (626, '并回收 W'),
               (684, '② I 再退出'), (724, 'P 等待 PID 4201'), (760, '并回收 I'), (830, '内外各用自己的编号')]),
        (413, [(550, '① I 退出时'), (590, 'W 仍在运行'), (636, '② 内核终止 W'),
               (672, '并等待清理'), (724, '③ P 等待 4201'), (760, '回收 I'), (830, '原 N1 不能重新开工')]),
    ]:
        for y, value in lines:
            d.text(x, y, value, size=22, anchor='middle')
    d.rule(920)
    d.text(280, 963, '两栏是不同结束顺序，不能先左后右', size=24, weight=600, anchor='middle')
    d.text(280, 1010, '省略其他子进程、信号处理与收养规则', size=22, color=MUTED, anchor='middle')
    d.save()



def linux_cgroup_budget():
    d = Drawing('linux-cgroup-budget', 870, '多个执行者，共用一份组预算', '教学模型：G · Q=50 CPU·ms · T=100 ms')
    d.card(32, 112, 496, 112, '服务组 G：每周期共 50 CPU·ms', '额度属于组，不属于某个线程或 CPU', GREEN, size=25)
    d.text(280, 269, '按需分批分配运行额度', size=23, color=MUTED, anchor='middle')
    d.arrow([(280, 287), (280, 310), (147, 310), (147, 348)], color='teal')
    d.arrow([(280, 310), (413, 310), (413, 348)], color='teal')
    for x, cpu, thread in [(32, 'CPU 0', '线程 A'), (298, 'CPU 1', '线程 B')]:
        d.card(x, 360, 230, 108, cpu + ' 的组队列', '持有分到的本地额度', size=23)
        d.arrow([(x + 115, 478), (x + 115, 534)], color='teal')
        d.card(x, 546, 230, 108, thread, '实际执行，扣本地账', GREEN, size=25)
    d.rule(696)
    d.text(280, 737, 'A 用 25 + B 用 25 = G 用 50 CPU·ms', size=23, weight=600, anchor='middle')
    d.text(280, 783, '不能给每颗 CPU 各复制一份 50', size=24, color=RUST, anchor='middle')
    d.text(280, 831, '箭头：额度分配 · 省略祖先与其他服务', size=22, color=MUTED, anchor='middle')
    d.save()


def linux_cgroup_throttle():
    d = Drawing('linux-cgroup-throttle', 1090, '能继续做事，不等于还有执行额度', '教学模型：两个 CPU 同时运行 · 时间自上而下')
    rows = [
        (112, '① 0—25 ms：两颗 CPU 同时运行', 'A、B 各执行 25，共用 50 CPU·ms', 'R：50 → 0；两项各剩 15 CPU·ms', GREEN),
        (334, '② 25—100 ms：额度耗尽，暂停', '两项各剩 15 CPU·ms，但不能继续', '等待补充；其他有资格的任务仍可运行', PEACH),
        (556, '③ t=100 ms：进入下一周期', '组额度补充，重新取得运行资格', 'R=50；不代表真实系统会立即调度', WHITE),
        (778, '④ 100—115 ms：继续并完成', 'A、B 各执行剩余 15，共用 30', 'R=20；两项均完成，不必用光额度', GREEN),
    ]
    for y, title, first, second, fill in rows:
        d.rect(32, y, 496, 180, fill)
        d.text(48, y + 38, title, size=23, weight=600)
        d.text(48, y + 89, first, size=22)
        d.text(48, y + 139, second, size=22, color=MUTED)
    for y in [292, 514, 736]:
        d.arrow([(280, y + 8), (280, y + 32)], color='teal')
    d.rule(994)
    d.text(280, 1034, 'R 是教学总余额，单位 CPU·ms', size=23, anchor='middle')
    d.text(280, 1070, '省略调度与记账细节，不是测量轨迹', size=22, color=MUTED, anchor='middle')
    d.save()


def linux_memcg_reclaim():
    d = Drawing('linux-memcg-reclaim', 980, '腾出缓存，给新数据让位置', '教学汇总账：high=96 MiB · max=128 MiB')
    d.rect(32, 112, 496, 214, WHITE)
    d.text(280, 151, '起点：G 共用 80 MiB', size=25, weight=600, anchor='middle')
    d.card(48, 178, 224, 108, '匿名页 64 MiB', '业务仍需保留', GREEN, size=24)
    d.card(288, 178, 224, 108, '干净缓存 16 MiB', '已有磁盘副本', PEACH, size=23)
    d.arrow([(280, 338), (280, 370)], color='teal')
    d.rect(32, 382, 496, 126, WHITE, dash=True)
    d.text(280, 423, '新输入需要 32 MiB 匿名页', size=25, weight=600, anchor='middle')
    d.text(280, 470, '若保留全部缓存，需求是 112 MiB', size=23, color=MUTED, anchor='middle')
    d.arrow([(280, 520), (280, 560)], color='teal')
    d.text(280, 600, '申请途中：回收 16 MiB 干净缓存', size=24, color=TEAL, weight=600, anchor='middle')
    d.rect(32, 634, 496, 214, GREEN)
    d.text(280, 673, '本轮结束：G 共用 96 MiB', size=25, weight=600, anchor='middle')
    d.card(48, 700, 224, 108, '匿名页 96 MiB', '原 64 + 新增 32', WHITE, size=24)
    d.card(288, 700, 224, 108, '文件缓存 0', '下次需要时再读取', WHITE, size=24)
    d.rule(882)
    d.text(280, 919, '112 是保留缓存的需求，不是实测峰值', size=22, anchor='middle')
    d.text(280, 957, '箭头：工作与账本变化 · 省略逐页交错', size=22, color=MUTED, anchor='middle')
    d.save()


def linux_memcg_max():
    d = Drawing('linux-memcg-max', 1090, '无可回收空间时，还需要最终边界', '教学故障分支：无 swap · 无可丢弃缓存')
    rows = [
        (112, '① 使用 128 MiB，仍在 high 之上', '全部是仍需保留的匿名页', 'max=128 MiB；重复回收也无空间', WHITE),
        (334, '② 再申请一页 4 KiB', '触及 max 压力，先尝试回收与重试', '本例始终无法得到所需空间', PEACH),
        (556, '③ 选定：进入 G 内 OOM 处理', '本例假定选中工作进程 W', '不是所有触线或分配都走这一分支', PEACH),
        (778, '④ W 退出，原匿名页被释放', '组内占用下降，资源得以让出', '但本次业务没有交出正常结果', GREEN),
    ]
    for y, title, first, second, fill in rows:
        d.rect(32, y, 496, 180, fill)
        d.text(48, y + 38, title, size=23, weight=600)
        d.text(48, y + 89, first, size=22)
        d.text(48, y + 139, second, size=22, color=MUTED)
    for y in [292, 514, 736]:
        d.arrow([(280, y + 8), (280, y + 32)], color='rust')
    d.rule(994)
    d.text(280, 1034, '箭头：选定故障过程，不是运行追踪', size=23, anchor='middle')
    d.text(280, 1070, '不承诺被杀对象、处理时延或全组一起退出', size=21, color=MUTED, anchor='middle')
    d.save()


def go_netpoll_handoff():
    d = Drawing('go-netpoll-handoff', 890, '任务保留状态，线程继续做事', '教学模型：GOMAXPROCS=1 · 只画两项业务任务')
    for y, heading, a, ad, b, bd, foot, af, bf in [
        (112, '① GA 正在运行', 'GA：Running', '正在读取连接 A', 'GB：Runnable', '输入已齐，等待安排', 'M1 持有 P0，当前执行 GA', GREEN, WHITE),
        (472, '② GA 等待，改为推进 GB', 'GA：Waiting', '保留栈与等待关系', 'GB：Running', '计算本地结果 B', '同一个 M1 继续持有 P0，执行 GB', PEACH, GREEN),
    ]:
        d.rect(32, y, 496, 266, WHITE)
        d.text(52, y + 39, heading, size=25, weight=600)
        d.card(48, y + 64, 224, 104, a, ad, af, size=24)
        d.card(288, y + 64, 224, 104, b, bd, bf, size=24)
        d.text(280, y + 222, foot, size=23, anchor='middle')
    d.arrow([(280, 390), (280, 426)], color='teal')
    d.text(280, 457, '读取暂无数据，建立等待并挂起 GA', size=22, color=MUTED, anchor='middle')
    d.rule(778)
    d.text(280, 818, 'M 是系统线程；P 是运行时调度资源', size=23, anchor='middle')
    d.text(280, 859, '箭头表示状态推进，不是创建新线程', size=22, color=MUTED, anchor='middle')
    d.save()


def go_netpoll_resume():
    d = Drawing('go-netpoll-resume', 1170, '通知只恢复资格，读取才取得字节', '选定时序 · GOMAXPROCS=1 · 时间自上而下')
    rows = [
        (112, '① GA：读取 1 字节，暂无数据', 'fd 7 的非阻塞 read 得到 EAGAIN', '标准库转入等待，不向业务直接返回它', WHITE),
        (304, '② GA 等待，M1 + P0 执行 GB', 'GA 的调用尚未结束，状态仍保留', 'GB 有完整输入，可以继续计算', GREEN),
        (496, '③ GB 运行期间，fd 7 收到 Q', '字节先在内核接收路径中', '没有直接写入 GA 的 Go 缓冲区', PEACH),
        (688, '④ GB 完成后，运行时取得就绪', '找到等待读取的 GA，转为 Runnable', '这时还未承诺 GA 已经取得字节', WHITE),
        (880, '⑤ M1 + P0 再执行 GA', '重试 read：n=1、err=nil，取得 Q', 'GA 计算结果 A；两项本地工作结束', GREEN),
    ]
    for y, title, first, second, fill in rows:
        d.rect(32, y, 496, 150, fill)
        d.text(48, y + 35, title, size=23, weight=600)
        d.text(48, y + 81, first, size=22)
        d.text(48, y + 124, second, size=22, color=MUTED)
    for y in [262, 454, 646, 838]:
        d.arrow([(280, y + 8), (280, y + 32)], color='teal')
    d.rule(1070)
    d.text(280, 1111, '可读 ≠ 已调度 ≠ 请求已完成', size=25, weight=600, anchor='middle')
    d.text(280, 1149, '省略超时、关闭与其他任务；不是运行轨迹', size=21, color=MUTED, anchor='middle')
    d.save()


def go_stack_copy():
    d = Drawing('go-stack-copy', 936, '栈变大，活动内容仍贴着高端', '教学地址 · 4 KiB → 8 KiB · 栈向低地址增长')
    for y, title, hi, sp, lo, free, fill in [
        (112, '① 旧栈：4 KiB', '0x11000', '0x10C00', '0x10000', '下面余 3 KiB：新调用装不下', PEACH),
        (532, '② 新栈：8 KiB', '0x22000', '0x21C00', '0x20000', '下面余 7 KiB：可继续本例调用', GREEN),
    ]:
        d.rect(32, y, 496, 288, WHITE)
        d.text(52, y + 35, title, size=25, weight=600)
        d.text(52, y + 73, '高端 hi = ' + hi, size=23)
        d.rect(48, y + 89, 464, 62, fill)
        d.text(280, y + 129, '活动 1 KiB：复制后内容仍在这里', size=23, anchor='middle')
        d.text(52, y + 184, 'SP = ' + sp, size=24, color=TEAL, weight=600)
        d.text(52, y + 225, free, size=23)
        d.text(52, y + 267, '低端 lo = ' + lo, size=23)
    d.arrow([(280, 413), (280, 452)], color='teal')
    d.text(280, 486, '位移 Δ = new.hi − old.hi = 0x11000', size=23, anchor='middle')
    d.rule(845)
    d.text(280, 881, 'SP 离高端始终为 0x400 字节', size=24, anchor='middle')
    d.text(280, 919, '图不按容量比例绘制；箭头表示状态推进', size=21, color=MUTED, anchor='middle')
    d.save()


def go_stack_pointers():
    d = Drawing('go-stack-pointers', 868, '槽位搬了，指向关系也要保留', '教学模型 · 横向箭头表示指针引用 · Δ=0x11000')
    for y, title, pslot, pvalue, xaddr, fill in [
        (112, '① 搬迁前', '0x10E00', '0x10F00', '0x10F00', PEACH),
        (494, '② 复制并修复后', '0x21E00', '0x21F00', '0x21F00', GREEN),
    ]:
        d.rect(32, y, 496, 252, WHITE)
        d.text(52, y + 36, title, size=25, weight=600)
        d.card(48, y + 60, 210, 84, 'p @ ' + pslot, '内容 ' + pvalue, fill, size=23)
        d.card(306, y + 60, 206, 84, 'x @ ' + xaddr, '值为 7', fill, size=23)
        d.arrow([(264, y + 103), (300, y + 103)], color='teal')
        d.text(52, y + 187, '普通整数 n = 0x10F00', size=24)
        d.text(52, y + 227, 'n 没有指针语义，数值不加 Δ', size=23, color=MUTED)
    d.arrow([(280, 376), (280, 412)], color='teal')
    d.text(280, 448, '识别指针槽，再调整指入旧栈的引用', size=23, anchor='middle')
    d.rule(774)
    d.text(280, 814, '随后 *p = 8，改到新位置的同一个 x', size=23, anchor='middle')
    d.text(280, 851, '省略其他帧与运行时引用；不是运行证据', size=21, color=MUTED, anchor='middle')
    d.save()


def go_gc_deletion():
    d = Drawing('go-gc-deletion', 1150, '旧引用删掉前，先接住扫描责任', '独立推演 A · GA 栈已扫描 · C 初值 7')
    grey = '#e3e7ec'
    for y, title, stack, hc, hd, cc, cf, refs in [
        (112, '① H 等待扫描，C 尚未发现', '已扫 GA 栈：h→H；p=nil', '灰', 'next→C', '白', WHITE, False),
        (442, '② 记录旧 C，再清空 H.next', '已扫 GA 栈：h→H；p→C', '灰', 'next=nil', '灰', grey, True),
        (772, '③ GC 处理待办，C 得到保留', '已扫 GA 栈：h→H；p→C', '黑', 'next=nil', '黑', GREEN, True),
    ]:
        d.rect(32, y, 496, 268, WHITE)
        d.text(48, y + 35, title, size=24, weight=600)
        d.card(48, y + 54, 464, 48, stack, size=23)
        d.card(48, y + 138, 204, 80, 'H：' + hc, hd, grey if hc == '灰' else GREEN, size=24)
        d.card(308, y + 138, 204, 80, 'C：' + cc, 'value=7', cf, size=24)
        d.arrow([(150, y + 107), (150, y + 132)], color='teal')
        if refs:
            d.arrow([(410, y + 107), (410, y + 132)], color='teal')
        else:
            d.arrow([(258, y + 178), (302, y + 178)], color='teal')
        d.text(280, y + 251, '保留的是 C 的发现责任，不是 H.next 这条边' if refs else 'H 已发现；内部 next 还未被扫描', size=20, color=MUTED, anchor='middle')
    for y in [380, 710]:
        d.arrow([(280, y + 14), (280, y + 47)], color='rust')
    d.rule(1060)
    d.text(280, 1097, '白：未发现 · 灰：待扫描 · 黑：已扫描', size=22, anchor='middle')
    d.text(280, 1133, '简化：记录与标记合并；框间箭头为步骤', size=21, color=MUTED, anchor='middle')
    d.save()


def go_gc_insertion():
    d = Drawing('go-gc-insertion', 1150, '新引用装进去，也要保留扫描责任', '独立推演 B · GA 栈未扫描 · B 已扫描')
    grey = '#e3e7ec'
    for y, title, stack, bd, cc, cf, from_stack in [
        (112, '① C 只在尚未扫描的栈上', '未扫 GA 栈：p→C', 'next=nil', '白', WHITE, True),
        (442, '② 记录新 C，再写入 B.next', '未扫 GA 栈：p→C', 'next→C', '灰', grey, True),
        (772, '③ p 清空，GC 仍完成 C 的扫描', 'GA 栈：p=nil', 'next→C', '黑', GREEN, False),
    ]:
        d.rect(32, y, 496, 268, WHITE)
        d.text(48, y + 35, title, size=24, weight=600)
        d.card(48, y + 54, 464, 48, stack, size=23)
        d.card(48, y + 138, 204, 80, 'B：黑', bd, GREEN, size=24)
        d.card(308, y + 138, 204, 80, 'C：' + cc, 'value=7', cf, size=24)
        if from_stack:
            d.arrow([(410, y + 107), (410, y + 132)], color='teal')
        if bd == 'next→C':
            d.arrow([(258, y + 178), (302, y + 178)], color='teal')
        d.text(280, y + 251, 'B 由已处理的全局根可达；省略该根' if y == 112 else 'C 已登记，不依赖稍后从 p 再次发现', size=20, color=MUTED, anchor='middle')
    for y in [380, 710]:
        d.arrow([(280, y + 14), (280, y + 47)], color='rust')
    d.rule(1060)
    d.text(280, 1097, '白：未发现 · 灰：待扫描 · 黑：已扫描', size=22, anchor='middle')
    d.text(280, 1133, '简化：记录与标记合并；框内箭头为引用', size=21, color=MUTED, anchor='middle')
    d.save()


def go_scheduler_steal():
    d = Drawing('go-scheduler-steal', 1006, '局部队列留在原地，待办可以转移', '教学交错 · GOMAXPROCS=2 · runnext 为空')
    for y, title, sourceq, target, targetq, fill in [
        (112, '① 转移前：一边有队列，一边找工作', 'A → B → C → D', '寻找工作', '空', PEACH),
        (578, '② 转移并开始执行后', 'C → D', '运行 B', 'A', GREEN),
    ]:
        d.rect(32, y, 496, 328, WHITE)
        d.text(48, y + 37, title, size=24, weight=600)
        d.card(48, y + 60, 464, 104, 'M0 + P0：运行 X', '普通队列：' + sourceq, WHITE, size=25)
        d.card(48, y + 196, 464, 104, 'M1 + P1：' + target, '普通队列：' + targetq, fill, size=25)
    d.arrow([(280, 457), (280, 500)], color='teal')
    d.text(280, 540, '接走 A、B；B 返回给调度器先运行', size=23, anchor='middle')
    d.rule(930)
    d.text(280, 967, '队列箭头：从头到尾；框间箭头：状态推进', size=21, anchor='middle')
    d.text(280, 996, '转移待运行的 G；正在执行的 X 没有被拆开', size=21, color=MUTED, anchor='middle')
    d.save()


def go_scheduler_claim():
    d = Drawing('go-scheduler-claim', 1112, '抄到任务，不等于取得执行权', '独立竞争分支 · h 为队头序号，t 为队尾序号')
    rows = [
        (112, '① P1 读到旧范围，还没有领取', 'P0：h=0，t=4；队列 A B C D', 'P1 未公布槽：A、B', '仅是指针副本，还不能运行', WHITE),
        (432, '② P0 先消费队头 A', 'CAS：h 仍为 0 → 改为 1，成功', 'P0 取得 A；有效队列 B C D', 'h=1，t=4；X 已在此分支结束', GREEN),
        (752, '③ P1 的旧提交必须失败', '尝试 CAS：期待 h=0，改为 2', '实际 h=1 → 失败，不能领 A、B', '重新读取范围，再决定下一批', PEACH),
    ]
    for y, title, a, b, c, fill in rows:
        d.rect(32, y, 496, 256, fill)
        d.text(48, y + 37, title, size=24, weight=600)
        d.text(48, y + 91, a, size=23)
        d.text(48, y + 151, b, size=23)
        d.text(48, y + 216, c, size=22, color=MUTED)
    for y in [368, 688]:
        d.arrow([(280, y + 14), (280, y + 47)], color='rust')
    d.rule(1030)
    d.text(280, 1069, '成功消费位置，才交接这一份排队记录', size=23, anchor='middle')
    d.text(280, 1100, '箭头表示动作先后；不是机器时间测量', size=21, color=MUTED, anchor='middle')
    d.save()


def go_preempt_safe_point():
    d = Drawing('go-preempt-safe-point', 850, '信号送达，还需核对暂停条件', 'Linux/amd64 · 普通调度抢占分支 · 教学流程')
    d.card(32, 112, 496, 88, '① SIGURG 到达 M0', '当前用户 G 是否仍需抢占？', size=25)
    d.arrow([(280, 213), (280, 244)], color='teal')
    d.rect(32, 254, 496, 200, WHITE)
    d.text(52, 292, '② 核对可暂停条件', size=25, weight=600)
    d.text(52, 340, '运行时状态允许切走吗？', size=23)
    d.text(52, 386, '栈余量足够放下抢占入口吗？', size=23)
    d.text(52, 431, '编译器与运行时允许在此 PC 暂停吗？', size=22)
    d.arrow([(280, 466), (280, 493), (148, 493), (148, 531)], color='rust')
    d.arrow([(280, 466), (280, 493), (412, 493), (412, 531)], color='teal')
    d.text(105, 523, '否', size=24, color=RUST, weight=600)
    d.text(452, 523, '是', size=24, color=TEAL, weight=600)
    for x, title, a, b, fill in [
        (32, '本次不注入', '继续原代码', '不是切换完成', PEACH),
        (296, '改写恢复上下文', '信号返回后进入', 'asyncPreempt', GREEN),
    ]:
        d.rect(x, 544, 232, 172, fill)
        d.text(x + 116, 584, title, size=23, weight=600, anchor='middle')
        d.text(x + 116, 632, a, size=22, anchor='middle')
        d.text(x + 116, 682, b, size=22, anchor='middle')
    d.rule(748)
    d.text(280, 789, '请求、可暂停、已切换，是不同阶段', size=24, anchor='middle')
    d.text(280, 832, '箭头为判定流程；后续仍可重试或同步响应', size=21, color=MUTED, anchor='middle')
    d.save()


def go_preempt_resume():
    d = Drawing('go-preempt-resume', 1070, '执行机会换人，计算状态要保留', 'N=1,000,000,000 · GOMAXPROCS=1 · 教学交错')
    for y, title, a, b, c, fill in [
        (112, '① GA 运行，GB 已排队', 'M0 + P0：GA 在循环头 L', 'i=121，sum=7260', '已完成 1 到 120 的相加', WHITE),
        (402, '② 安全保存后，换 GB 运行', 'M0 + P0：GB → 输出 42', 'GA 的继续位置、寄存器与标志已保存', 'GA：Runnable；没有在等网络', GREEN),
        (692, '③ 恢复 GA，继续原计算', 'M0 + P0：GA 回到 L', '7260 + 121 = 7381', '随后 i=122；没有从头重算', WHITE),
    ]:
        d.rect(32, y, 496, 242, fill)
        d.text(48, y + 37, title, size=25, weight=600)
        d.text(48, y + 92, a, size=24)
        d.text(48, y + 147, b, size=22)
        d.text(48, y + 208, c, size=22, color=MUTED)
    for y in [354, 644]:
        d.arrow([(280, y + 12), (280, y + 38)], color='teal')
    d.rule(956)
    d.text(280, 995, '最后 GA 输出 500000000500000000', size=23, anchor='middle')
    d.text(280, 1034, '数值用于验算，不代表抢占计时', size=22, color=MUTED, anchor='middle')
    d.text(280, 1061, '箭头表示选定顺序；同一 M 恢复不是保证', size=20, color=MUTED, anchor='middle')
    d.save()


def go_channel_handoff():
    d = Drawing('go-channel-handoff', 1030, '交付了值，不等于业务已经做完', '无缓冲 c · v 假定在 GR 栈上 · 教学顺序')
    d.rect(32, 112, 496, 224, WHITE)
    d.text(48, 151, '① GR 先到：登记后等待', size=25, weight=600)
    d.card(48, 174, 218, 85, 'c 的接收等待记录', '保存 GR 与目标地址', size=21)
    d.card(332, 174, 180, 85, 'GR 栈中的 v', '尚未收到值', size=21)
    d.arrow([(274, 216), (323, 216)])
    d.text(52, 304, 'GR：Waiting；c 没有数据缓冲区', size=23)
    d.arrow([(280, 348), (280, 378)])
    d.rect(32, 390, 496, 267, GREEN)
    d.text(48, 429, '② GS 写 meta=7，再发送 42', size=24, weight=600)
    d.card(48, 452, 178, 85, 'GS 的值 42', '等待记录已取出', size=22)
    d.card(334, 452, 178, 85, 'GR 的 v=42', '直接复制到目标', size=22)
    d.arrow([(235, 494), (325, 494)], color='teal')
    d.text(52, 578, '释放 c 的锁 → goready(GR)', size=23)
    d.text(52, 624, 'GR：Runnable；GS 可以先返回', size=23)
    d.arrow([(280, 669), (280, 699)])
    d.rect(32, 711, 496, 204, WHITE)
    d.text(48, 750, '③ 调度器随后让 GR 继续', size=25, weight=600)
    d.text(52, 801, '接收完成 → 读取 meta=7', size=24)
    d.text(52, 852, 'result = 42 + 7 = 49', size=25, color=TEAL, weight=600)
    d.text(52, 892, 'GR：Running；计算后退出', size=22, color=MUTED)
    d.rule(944)
    d.text(280, 981, '绿色箭头：值复制；其余箭头：先后或引用', size=21, anchor='middle')
    d.text(280, 1014, '选定合法顺序，不是实际运行追踪', size=21, color=MUTED, anchor='middle')
    d.save()


def go_channel_wait_race():
    d = Drawing('go-channel-wait-race', 1134, '登记等待，不能留下检查的缝隙', '上：错误教学实现 · 下：固定版本的真实职责')
    d.rect(32, 112, 496, 403, PEACH)
    d.text(48, 152, '反事实：把检查与登记拆开', size=25, color=RUST, weight=600)
    for y, a, b in [
        (186, 'GR：未找到 GS，先解锁', '尚未登记接收等待'),
        (296, 'GS：未找到 GR，登记后睡下', '发送队列有 GS'),
        (406, 'GR：用旧判断登记后睡下', '接收队列有 GR；双方都在等'),
    ]:
        d.text(52, y + 22, a, size=23)
        d.text(52, y + 58, b, size=21, color=RUST)
        if y < 406:
            d.arrow([(280, y + 70), (280, y + 94)], color='rust')
    d.rule(542)
    d.text(48, 582, '真实路径：让锁保护整个决定', size=25, color=TEAL, weight=600)
    for y, title, a, b, fill in [
        (608, '① GR 持有 c 的锁', '检查无人可配对 → 登记接收等待', 'GS 尚不能进入 c 的临界区', WHITE),
        (772, '② 运行时提交 GR 的等待', 'GR：Running → Waiting', 'chanparkcommit 最后释放 c 的锁', GREEN),
        (936, '③ GS 此后取得 c 的锁', '找到 GR → 复制 42 → 释放锁', 'goready：GR → Runnable', WHITE),
    ]:
        d.rect(32, y, 496, 137, fill)
        d.text(48, y + 32, title, size=24, weight=600)
        d.text(48, y + 73, a, size=23)
        d.text(48, y + 113, b, size=21, color=MUTED)
    for y in [745, 909]:
        d.arrow([(280, y + 5), (280, y + 21)], color='teal')
    d.text(280, 1116, '箭头表示动作先后，不表示计时', size=21, color=MUTED, anchor='middle')
    d.save()


def go_select_registration():
    d = Drawing('go-select-registration', 732, '两条队列，只对应一份继续资格', 'c / done 均未就绪 · GR 已提交等待 · 教学模型')
    for x, title, a, b in [
        (32, 'c 的接收队列', 'Sc：等待结果', '接收目标槽位'),
        (296, 'done 的接收队列', 'Sd：等待取消', '不接收业务值'),
    ]:
        d.rect(x, 116, 232, 166, WHITE)
        d.text(x+116, 154, title, size=23, weight=600, anchor='middle')
        d.text(x+116, 205, a, size=22, anchor='middle')
        d.text(x+116, 251, b, size=21, color=MUTED, anchor='middle')
    d.arrow([(148, 290), (148, 324), (228, 324), (228, 359)])
    d.arrow([(412, 290), (412, 324), (332, 324), (332, 359)])
    d.rect(32, 372, 496, 159, GREEN)
    d.text(280, 411, '同一个 GR：Waiting', size=25, weight=600, anchor='middle')
    d.text(280, 465, 'GR.selectDone = 0', size=26, color=TEAL, weight=600, anchor='middle')
    d.text(280, 506, '本轮尚无人取得交接与唤醒资格', size=22, anchor='middle')
    d.rule(566)
    d.text(280, 607, 'Sc、Sd 都引用 GR；不是两个任务', size=23, anchor='middle')
    d.text(280, 652, '各自持有 channel 锁，还要争同一枚标记', size=22, anchor='middle')
    d.text(280, 702, '箭头表示引用；图不构成运行证据', size=21, color=MUTED, anchor='middle')
    d.save()


def go_select_winner():
    d = Drawing('go-select-winner', 1110, '取消后来到达，不能改写已选交接', '选定 GS 先取得资格，GR 最后恢复 · 教学顺序')
    rows = [
        (112, '① GS 在 c 上取得资格', '摘下 Sc；原子地将标记 0 → 1', '交付 42 → 解锁 → 让 GR 可运行', GREEN),
        (348, '② GX 关闭 done，遇到 Sd', '尝试将同一标记 0 → 1：失败', '摘掉过期 Sd；不再唤醒 GR', PEACH),
        (584, '③ GR 恢复，重新取得相关锁', '确认 Sc 是本轮获胜记录', 'Sd 已离队；两份等待记录都回收', WHITE),
        (820, '④ 只执行结果分支', 'v = 42；answer = 42 × 2 = 84', '本轮 select 结束；取消不再覆盖它', GREEN),
    ]
    for y, title, a, b, fill in rows:
        d.rect(32, y, 496, 186, fill)
        d.text(48, y+38, title, size=24, weight=600)
        d.text(48, y+94, a, size=22)
        d.text(48, y+149, b, size=22, color=MUTED)
    for y in [298, 534, 770]:
        d.arrow([(280, y+12), (280, y+38)], color='teal')
    d.rule(1034)
    d.text(280, 1071, '取得资格、完成交付、执行业务是不同阶段', size=22, anchor='middle')
    d.text(280, 1100, '箭头表示动作先后，不表示实际计时', size=21, color=MUTED, anchor='middle')
    d.save()


def go_context_cancel_tree():
    d = Drawing('go-context-cancel-tree', 962, '一次取消沿哪条分支传播', 'R 商品页请求 · S 推荐 · I 库存 · H 画像')
    d.rect(32, 110, 496, 348, WHITE)
    d.text(50, 147, '① 请求刚建立', size=24, weight=600)
    d.card(184, 174, 192, 52, 'R 请求', fill=GREEN, size=23)
    d.arrow([(260, 226), (260, 246), (155, 246), (155, 270)])
    d.arrow([(300, 226), (300, 246), (405, 246), (405, 270)])
    d.card(62, 274, 186, 52, 'S 推荐', fill=GREEN, size=23)
    d.card(312, 274, 186, 52, 'I 库存', fill=GREEN, size=23)
    d.arrow([(155, 326), (155, 363)])
    d.card(62, 368, 186, 52, 'H 画像', fill=GREEN, size=23)
    d.text(304, 394, '四个节点均未取消', size=21, color=MUTED)
    d.arrow([(280, 470), (280, 496)], color='teal')
    d.rect(32, 508, 496, 164, WHITE)
    d.text(50, 547, '② 调用 cancelS()', size=24, weight=600)
    d.text(50, 591, 'S、H 的 Done 已关闭', size=23, color=RUST)
    d.text(50, 638, 'R 的子集合只留下 I', size=23, color=TEAL)
    d.arrow([(280, 683), (280, 709)], color='teal')
    d.rect(32, 721, 496, 148, PEACH)
    d.text(50, 761, '③ 调用 cancelR()', size=24, weight=600)
    d.text(50, 810, 'R、I 的 Done 也关闭', size=23)
    d.text(50, 848, '四个节点都已收到取消通知', size=21, color=MUTED)
    d.rule(895)
    d.text(280, 930, '深色箭头为派生，绿色箭头为阶段先后', size=21, anchor='middle')
    d.save()


def go_context_register_race():
    d = Drawing('go-context-register-race', 756, '新孩子怎样接到取消', 'L 正从 S 派生，首次检查时 S.Done 仍打开')
    cases = [
        (114, '顺序一：L 先登记', 'L 持 S 的锁，加入子集合', 'S 随后持锁取消，遍历到 L', GREEN),
        (406, '顺序二：S 先取消', 'S 持锁写入错误，清空子集合', 'L 随后持锁复查，直接继承取消', PEACH),
    ]
    for y, title, first, second, fill in cases:
        d.rect(32, y, 496, 256, fill)
        d.text(50, y+42, title, size=24, weight=650)
        d.text(50, y+97, first, size=23)
        d.arrow([(280, y+111), (280, y+141)], color='teal')
        d.text(50, y+180, second, size=23)
        d.text(50, y+228, '结果　L.Done 已关闭', size=23, weight=600)
    d.rule(691)
    d.text(280, 726, '箭头表示先后。两段交错均为教学推演。', size=21, anchor='middle')
    d.save()


def go_errgroup_buffer_lifetime():
    d = Drawing('go-errgroup-buffer-lifetime', 812, '收到错误时，B 还归谁用', 'R 当前请求 · R2 新请求 · P 查价 · I 库存')
    stages = [
        (112, '① 库存 I 返回错误 E', 'R 仍持有 B，查价 P 正在使用', WHITE),
        (332, '② 若 R 立刻归还 B', 'R2 可能借到 B，与 P 重叠访问', PEACH),
        (552, '安全归还所需的完成条件', 'P 结束对 B 的最后一次访问并返回', GREEN),
    ]
    for y, title, detail, fill in stages:
        d.rect(32, y, 496, 162, fill)
        d.text(50, y+48, title, size=25, weight=650)
        d.text(50, y+108, detail, size=23)
    d.arrow([(280, 285), (280, 320)], color='rust')
    d.rule(520)
    d.rule(747)
    d.text(280, 782, '上方是提前归还的反例，下方给出归还条件。', size=21, anchor='middle')
    d.save()


def go_errgroup_cancel_join():
    d = Drawing('go-errgroup-cancel-join', 988, '先发取消信号，再等组员返回', 'C 是派生上下文 · n 是未完成任务数')
    stages = [
        (112, '① P 和 I 都已登记', 'n = 2，C 尚未取消', 'R 进入 Wait，保留 B', WHITE),
        (319, '② I 返回 E', '先记下 E 并取消 C，再把 n 减到 1', 'R 继续等，B 仍可能被 P 使用', PEACH),
        (526, '③ P 完成最后一次访问并返回', '包装函数把 n 减到 0', 'B 的组内使用结束', GREEN),
        (733, '④ Wait 返回 E', 'R 归还 B，再向上层报告失败', '返回的仍是库存错误 E', GREEN),
    ]
    for y, title, status, meaning, fill in stages:
        d.rect(32, y, 496, 169, fill)
        d.text(50, y+38, title, size=24, weight=650)
        d.text(50, y+89, status, size=22)
        d.text(50, y+137, meaning, size=22, color=MUTED)
    for y in (281, 488, 695):
        d.arrow([(280, y+7), (280, y+31)], color='teal')
    d.rule(929)
    d.text(280, 963, '箭头表示步骤先后。时序为教学推演。', size=21, anchor='middle')
    d.save()


def go_singleflight_register():
    d = Drawing('go-singleflight-register', 598, '三次登记，共用一次回源', '教学模型 · K 代表 SKU42 的公开人民币价格')
    requests = [(32, 'R1', '创建 C'), (202, 'R2', '加入 C'), (372, 'R3', '加入 C')]
    for x, request, detail in requests:
        d.card(x, 112, 156, 86, request, detail)
    d.rect(32, 248, 496, 177, GREEN)
    for index, (x, _, _) in enumerate(requests, start=1):
        d.arrow([(x+78, 205), (x+78, 273)])
        d.card(x+16, 280, 124, 51, f'ch{index}', size=22)
    d.text(280, 371, 'K → C · 组表中的当前调用', size=25, weight=650, anchor='middle')
    d.text(280, 403, 'C 执行 R1 提供的 fn', size=22, anchor='middle')
    d.arrow([(280, 432), (280, 475)], color='teal')
    d.text(303, 461, '查询 1 次', size=21, color=TEAL)
    d.card(131, 483, 298, 55, '价格后端', size=23)
    d.rule(554)
    d.text(280, 580, '深色箭头表示登记，绿色箭头表示查询。', size=21, anchor='middle')
    d.save()


def go_singleflight_delivery():
    d = Drawing('go-singleflight-delivery', 780, 'R2 离开，C 继续到完成', '教学模型 · ch1、ch2、ch3 各有一格缓冲')
    stages = [
        (112, '① C 正在回源', 'R1、R2、R3 分别等 ch1、ch2、ch3', WHITE),
        (244, '② R2 的请求超时', 'R2 结束等待，C 仍保留 ch2', PEACH),
        (376, '③ fn 回填 69 元并返回', 'C 撤下 K → C，向三个通道各送一份结果', GREEN),
    ]
    for y, title, detail, fill in stages:
        d.rect(32, y, 496, 94, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+71, detail, size=22)
    for y in (206, 338):
        d.arrow([(280, y+5), (280, y+30)], color='teal')
    for x, channel, outcome, fill in [(32, 'ch1', 'R1 取走', WHITE),
                                        (202, 'ch2', '留在缓冲', PEACH),
                                        (372, 'ch3', 'R3 取走', WHITE)]:
        d.arrow([(x+78, 477), (x+78, 520)], color='teal')
        d.rect(x, 527, 156, 144, fill)
        d.text(x+78, 561, channel, size=24, weight=650, anchor='middle')
        d.text(x+78, 608, '69 元', size=23, anchor='middle')
        d.text(x+78, 645, outcome, size=22, color=MUTED, anchor='middle')
    d.text(280, 710, 'ch2 无人接收，发送仍然可以完成。', size=22, weight=600, anchor='middle')
    d.rule(732)
    d.text(280, 760, '箭头表示步骤先后。', size=21, anchor='middle')
    d.save()


def go_weighted_admission():
    d = Drawing('go-weighted-admission', 758, '还有空位，先留给队首', '教学模型 · 总预算 5 个单位 · 队首写在左边')
    stages = [
        (112, '① A 和 B 已开始解码', '占用 4 · 空闲 1', '持有 A 3、B 1', WHITE),
        (251, '② C 和 D 先后入队', '占用 4 · 空闲 1', '队列［C 需 4，D 需 1］', PEACH),
        (390, '③ B 归还 1，队首仍放不下', '占用 3 · 空闲 2', '队列［C 需 4，D 需 1］', PEACH),
        (529, '④ A 归还 3，空闲一度达到 5', '先授予 C 4，再授予 D 1', '占用 5 · 空闲 0 · 队列清空', GREEN),
    ]
    for y, title, state, detail, fill in stages:
        d.rect(32, y, 496, 106, fill)
        d.text(49, y+33, title, size=24, weight=650)
        d.text(49, y+63, state, size=22)
        d.text(49, y+91, detail, size=21, color=MUTED)
    for y in (218, 357, 496):
        d.arrow([(280, y+5), (280, y+27)], color='teal')
    d.text(280, 674, 'C、D 完成并归还后，占用回到 0。', size=22, weight=600, anchor='middle')
    d.rule(706)
    d.text(280, 739, '箭头表示步骤先后。授予先后独立于运行先后。', size=20, anchor='middle')
    d.save()


def go_weighted_cancel():
    d = Drawing('go-weighted-cancel', 567, '队首退出，原有空位就能发放', '教学模型 · A 和 B 全程持有 4 个单位')
    stages = [
        (112, '① C 等 4，D 等 1', '占用 4 · 空闲 1 · C 在队首', WHITE),
        (238, '② C 超时，离开队首', '占用仍是 4 · 空闲仍是 1', PEACH),
        (364, '③ D 成为队首，获准解码', '占用 5 · 空闲 0 · 队列清空', GREEN),
    ]
    for y, title, detail, fill in stages:
        d.rect(32, y, 496, 92, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+71, detail, size=22)
    for y in (204, 330):
        d.arrow([(280, y+5), (280, y+28)], color='teal')
    d.text(280, 496, 'C 返回超时错误，D 拿到原本空着的 1。', size=22, weight=600, anchor='middle')
    d.rule(519)
    d.text(280, 550, '箭头表示步骤先后。', size=21, anchor='middle')
    d.save()


def go_rate_reservation():
    d = Drawing('go-rate-reservation', 610, '余额越低，最早发送时刻越晚', '教学模型 · 桶容量 2 · 每秒补 2 枚令牌')
    stages = [
        (112, 'A 先取 2 枚', '余额 2 → 0', '0 秒', WHITE),
        (234, 'B 再预约 1 枚', '余额 0 → −1', '0.5 秒', GREEN),
        (356, 'C 再预约 1 枚', '余额 −1 → −2', '1 秒', GREEN),
    ]
    for y, title, balance, send, fill in stages:
        d.rect(32, y, 496, 89, fill)
        d.text(50, y+35, title, size=24, weight=650)
        d.text(50, y+66, balance, size=22)
        d.text(446, y+34, send, size=25, color=TEAL, weight=650, anchor='middle')
        d.text(446, y+65, '最早发送', size=20, color=MUTED, anchor='middle')
    for y in (201, 323):
        d.arrow([(280, y+4), (280, y+25)], color='teal')
    d.rect(32, 474, 496, 64)
    d.text(280, 514, '缺口 ÷ 每秒 2 枚 = 还要等待的秒数', size=22, weight=600, anchor='middle')
    d.rule(553)
    d.text(280, 587, 'A、B、C 都在 0 秒申请。箭头表示记账先后。', size=20, anchor='middle')
    d.save()


def go_rate_cancel():
    d = Drawing('go-rate-cancel', 674, '取消同样一枚，可退的却不同', '教学模型 · B 预约 0.5 秒 · C 预约 1 秒')
    branches = [
        (113, '分支一 · 0.25 秒取消 C', '推进余额 −1.5，退 1 枚，余额 −0.5',
         '1 秒时有 1 枚，D 可以立即发送', GREEN),
        (369, '分支二 · 0.25 秒取消 B', 'C 的预约比 B 晚 0.5 秒，只退 0 枚',
         '1 秒时余额为 0，D 拿不到令牌', PEACH),
    ]
    for y, title, cancellation, outcome, fill in branches:
        d.rect(32, y, 496, 106, fill)
        d.text(48, y+36, title, size=24, weight=650)
        d.text(48, y+76, cancellation, size=22)
        d.arrow([(280, y+112), (280, y+140)], color='teal')
        d.rect(32, y+147, 496, 67)
        d.text(280, y+189, outcome, size=22, weight=600, anchor='middle')
    d.rule(608)
    d.text(280, 646, '两条分支独立，箭头表示各自的时序。', size=21, anchor='middle')
    d.save()


def kafka_log_cursors():
    d = Drawing('kafka-log-cursors', 550, '共享日志，各记各的恢复点', '教学模型 · 三条记录均已可读 · offset 属于 P0')
    d.text(32, 126, '分区 P0 · 记录读过以后仍保留', size=23, weight=600)
    records = [(32, '100', '下单'), (158, '101', '付款'), (284, '102', '发货')]
    for x, offset, event in records:
        d.card(x, 151, 118, 86, offset, event, GREEN)
    d.rect(410, 151, 118, 86, WHITE, dash=True)
    d.text(469, 185, '103', size=24, weight=600, anchor='middle')
    d.text(469, 216, '末尾位置', size=20, color=MUTED, anchor='middle')
    d.arrow([(142, 336), (142, 286), (217, 286), (217, 244)])
    d.arrow([(418, 336), (418, 286), (469, 286), (469, 244)])
    for x, group, committed, detail in [
        (32, '通知组 N', '已提交 101', '已完成下单'),
        (308, '统计组 S', '已提交 103', '已完成三条'),
    ]:
        d.rect(x, 344, 220, 118)
        d.text(x+110, 377, group, size=24, weight=650, anchor='middle')
        d.text(x+110, 411, committed, size=23, anchor='middle')
        d.text(x+110, 442, detail, size=21, color=MUTED, anchor='middle')
    d.rule(489)
    d.text(280, 526, '箭头指向恢复后下一次读取的位置。', size=21, anchor='middle')
    d.save()


def kafka_log_replay():
    d = Drawing('kafka-log-replay', 741, '通知已发出，恢复点还未前进', '教学时序 · N 手动提交 · S 始终已提交 103')
    stages = [
        (112, '① N 读取付款事件 101', '原已提交 101', WHITE),
        (251, '② 付款通知成功发出，随后崩溃', '尚未提交 102 · 已提交仍为 101', PEACH),
        (390, '③ 新实例从 101 恢复', '再次取得付款事件 · 通知可能重复', PEACH),
        (529, '④ 再处理成功，并成功提交 102', '接着处理发货 102，完成后提交 103', GREEN),
    ]
    for y, title, detail, fill in stages:
        d.rect(32, y, 496, 105, fill)
        d.text(49, y+38, title, size=24, weight=650)
        d.text(49, y+80, detail, size=22)
    for y in (217, 356, 495):
        d.arrow([(280, y+5), (280, y+28)], color='teal')
    d.rule(677)
    d.text(280, 713, '箭头表示先后。重读不会倒退 S 的恢复点。', size=21, anchor='middle')
    d.save()


def kafka_log_retention():
    d = Drawing('kafka-log-retention', 620, '恢复地址还在，对应历史已过期', '教学分支 · N 停在 101 · 段界为简化设定')
    d.rect(32, 113, 496, 139)
    d.text(49, 146, '① 清理之前，可读起点为 100', size=24, weight=650)
    d.card(49, 162, 292, 72, '旧段［100，101］', size=23)
    d.card(359, 162, 152, 72, '后段［102］', size=22)
    d.arrow([(80, 260), (80, 302)], color='teal')
    d.text(300, 290, '旧段满足条件，整体清理', size=21, color=TEAL, anchor='middle')
    d.rect(32, 314, 496, 139, GREEN)
    d.text(49, 348, '② 清理之后，可读起点为 102', size=24, weight=650)
    d.card(49, 366, 292, 68, '100、101 已无法读取', size=23, fill=PEACH)
    d.card(359, 366, 152, 68, '后段［102］', size=22)
    d.text(280, 497, 'N 的 101 已越界，S 的 103 仍是末尾。', size=22, weight=600, anchor='middle')
    d.text(280, 535, '从最早位置 102 继续，也补不回付款事件。', size=21, anchor='middle')
    d.rule(561)
    d.text(280, 599, '箭头表示清理前后的变化。', size=21, anchor='middle')
    d.save()


def kafka_partition_order():
    d = Drawing('kafka-partition-order', 822, '订单内依次处理，订单间各自推进', '教学模型 · P = 2 · 哈希值与 offset 为设定')
    orders = [
        (32, '订单 42', 'h42 = 8', '8 % 2 = 0', 'P0',
         ['100  下单', '101  付款', '102  发货'], 'N0', '下一位置 103'),
        (292, '订单 99', 'h99 = 5', '5 % 2 = 1', 'P1',
         ['7  下单', '8  付款', '9  发货'], 'N1', '下一位置 10'),
    ]
    for x, order, key_hash, routing, partition, records, consumer, end in orders:
        d.card(x, 112, 236, 86, order, key_hash)
        d.text(x+118, 232, routing, size=25, weight=650, anchor='middle')
        d.arrow([(x+118, 244), (x+118, 274)], color='teal')
        d.rect(x, 286, 236, 187, GREEN)
        d.text(x+118, 321, partition, size=25, weight=650, anchor='middle')
        for y, record in zip((365, 404, 443), records):
            d.text(x+118, y, record, size=24, anchor='middle')
        d.arrow([(x+118, 481), (x+118, 516)], color='teal')
        d.rect(x, 528, 236, 119)
        d.text(x+118, 565, consumer + ' 顺序处理', size=23, weight=650, anchor='middle')
        d.text(x+118, 604, end, size=23, anchor='middle')
        d.text(x+118, 633, '三条均完成之后', size=21, color=MUTED, anchor='middle')
    d.text(280, 695, 'N1 可以先完成，N0 仍在处理付款。', size=22, weight=600, anchor='middle')
    d.text(280, 735, '通知组 N 内，每条分区日志各有负责实例。', size=21, anchor='middle')
    d.rule(761)
    d.text(280, 798, '箭头表示各自的事件流。', size=21, anchor='middle')
    d.save()


def kafka_partition_expansion():
    d = Drawing('kafka-partition-expansion', 707, '分区数变了，同一个键可能换路', '教学分支 · 订单 42 的哈希值始终为 8')
    stages = [
        (112, '① 两个分区，先写下单', '8 % 2 = 0 → P0',
         '下单已写入 P0 的 100', WHITE),
        (279, '② 扩到三个分区，获知新元数据', '新增 P2，分区数 P = 3',
         'P0 的下单记录继续留在原处', PEACH),
        (446, '③ 下一条付款按新规则发送', '8 % 3 = 2 → P2',
         '付款进入 P2 的 0', GREEN),
    ]
    for y, title, route, detail, fill in stages:
        d.rect(32, y, 496, 125, fill)
        d.text(49, y+35, title, size=24, weight=650)
        d.text(49, y+75, route, size=24)
        d.text(49, y+108, detail, size=22, color=MUTED)
    for y in (237, 404):
        d.arrow([(280, y+7), (280, y+34)], color='teal')
    d.text(280, 613, 'P2 可能先被处理，P0 的下单仍在等待。', size=22, weight=600, anchor='middle')
    d.rule(649)
    d.text(280, 683, '箭头表示扩容前后的步骤。offset 属于各自分区。', size=20, anchor='middle')
    d.save()


def kafka_ack_frontier():
    d = Drawing('kafka-ack-frontier', 759, '写在 A 上，还要等共同前缀', '教学模型 · ISR 始终为 A、B、C · min ISR = 2')
    stages = [
        (112, '① A 追加付款事件 100', ['101', '100', '100'], 'HW = 100，目标 101 仍未覆盖', PEACH),
        (303, '② leader 确认 B 已追上', ['101', '101', '100'], 'HW = 100，C 还在 ISR 中', PEACH),
        (494, '③ leader 确认 C 也已追上', ['101', '101', '101'], 'HW = 101，可以成功确认本次写入', GREEN),
    ]
    for y, title, ends, outcome, fill in stages:
        d.rect(32, y, 496, 151, fill)
        d.text(49, y+35, title, size=24, weight=650)
        for x, replica, end in zip((113, 280, 447), ('A', 'B', 'C'), ends):
            d.text(x, y+75, replica+' 的 LEO', size=21, color=MUTED, anchor='middle')
            d.text(x, y+106, end, size=26, weight=650, anchor='middle')
        d.text(280, y+137, outcome, size=22, anchor='middle')
    for y in (263, 454):
        d.arrow([(280, y+6), (280, y+33)], color='teal')
    d.text(280, 685, 'LEO 是下一写入位置，100 这条记录的目标为 101。', size=20, anchor='middle')
    d.rule(708)
    d.text(280, 740, '箭头表示时序，进度为 leader 已获知的状态。', size=20, anchor='middle')
    d.save()


def kafka_ack_handoff():
    d = Drawing('kafka-ack-handoff', 729, '确认范围与接任范围一起约束', '独立故障分支 · ELR 关闭 · 不干净选主关闭')
    stages = [
        (112, '① C 掉队，ISR 变更已经生效', 'ISR = {A, B} · A、B 的 LEO 均为 101',
         'HW 可到 101，达到 min ISR = 2', GREEN),
        (279, '② 写入成功确认后，A 失联', 'B 接任，保有付款事件 100',
         'C 的 LEO 仍为 100，缺少付款事件', WHITE),
        (446, '③ 只剩 B 同步时', 'ISR = {B}，规模 1 小于最小规模 2',
         '后续新的 acks=all 写入不能成功', PEACH),
    ]
    for y, title, detail, outcome, fill in stages:
        d.rect(32, y, 496, 125, fill)
        d.text(49, y+35, title, size=24, weight=650)
        d.text(49, y+75, detail, size=22)
        d.text(49, y+108, outcome, size=22, color=MUTED)
    for y in (237, 404):
        d.arrow([(280, y+7), (280, y+34)], color='teal')
    d.text(280, 619, '成功确认的事件，由合格的接任副本承接。', size=22, weight=600, anchor='middle')
    d.rule(661)
    d.text(280, 700, '箭头表示故障与交接先后，全部为教学推演。', size=20, anchor='middle')
    d.save()


def kafka_idempotent_retry():
    d = Drawing('kafka-idempotent-retry', 840, '重试保留身份，日志只追加一次', '教学模型 · P0 · 生产者 ID 7 · epoch 0')
    stages = [
        (112, '① 首次发送：付款，序号 0', '追加到 offset 100，日志末尾 101',
         '成功回复丢失，客户端仍在等待', PEACH),
        (310, '② 自动重试：付款，仍是序号 0', '命中旧批次，返回原 offset 100',
         '不再追加，日志末尾仍为 101', GREEN),
        (508, '③ 收到回复，这次发送完成', '下一条发货用序号 1 → offset 101',
         '新记录追加后，日志末尾成为 102', WHITE),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 150, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+81, state, size=23)
        d.text(49, y+125, outcome, size=23, color=MUTED)
    for y in (262, 460):
        d.arrow([(280, y+9), (280, y+39)], color='teal')
    d.text(280, 709, '序号：生产者在 P0 的发送次序', size=23, anchor='middle')
    d.text(280, 745, 'offset：记录在整条 P0 日志的位置', size=23, anchor='middle')
    d.rule(772)
    d.text(280, 809, '箭头表示时序。无其他写入，每批一条记录。', size=20, anchor='middle')
    d.save()


def kafka_idempotent_scope():
    d = Drawing('kafka-idempotent-scope', 803, '新调用获得新身份，不按内容去重', '独立分支 · P0 已有付款 offset 100 · 下一位置 101')
    d.rect(32, 112, 496, 110, GREEN)
    d.text(280, 151, '已写入：付款，ID 7 / epoch 0 / 序号 0', size=22, weight=600, anchor='middle')
    d.text(280, 194, '下面两支互斥，各自从这一状态出发', size=22, color=MUTED, anchor='middle')
    d.arrow([(280, 232), (280, 252), (75, 252), (75, 276)], color='rust')
    d.arrow([(280, 252), (510, 252), (510, 530), (489, 530)], color='rust')
    d.rect(32, 286, 456, 146, PEACH)
    d.text(49, 324, 'A · 同一生产者另调 send', size=24, weight=650)
    d.text(49, 367, 'ID 7 / epoch 0 / 序号 1', size=24)
    d.text(49, 409, '付款再次追加 → offset 101', size=24, color=RUST)
    d.rect(32, 466, 456, 146, PEACH)
    d.text(49, 504, 'B · 重建生产者，获得新 ID 8', size=24, weight=650)
    d.text(49, 547, 'ID 8 / epoch 0 / 序号 0', size=24)
    d.text(49, 589, '付款再次追加 → offset 101', size=24, color=RUST)
    d.text(280, 664, '两支的 key 与内容都和原付款相同。', size=23, anchor='middle')
    d.text(280, 703, '追加身份不同，就不是旧批次的重试。', size=23, weight=600, anchor='middle')
    d.rule(737)
    d.text(280, 774, '箭头表示可选分支，不表示 A 后再执行 B。', size=20, anchor='middle')
    d.save()


def kafka_lso_frontier():
    d = Drawing('kafka-lso-frontier', 844, '复制完成，不等于事务结果已确定', '教学模型 · P0 · T 未结束 · 每批一条记录')
    d.card(32, 108, 496, 82, 'LSO = 100 · 从这里起暂不交付', '稳定范围只包含 offset < 100', PEACH, size=24)
    stages = [(225, '100 · T 的付款流水', '已复制，但事务结果未定', PEACH),
              (367, '101 · U 的普通心跳', '已复制，不属于事务 T', GREEN),
              (509, '102 · T 的通知任务', '已复制，但事务结果未定', PEACH)]
    for y, title, detail, fill in stages:
        d.card(52, y, 456, 100, title, detail, fill, size=24)
    for y in (325, 467):
        d.arrow([(280, y+7), (280, y+32)], color='ink')
    d.card(32, 645, 496, 82, 'HW = 103 · 三条记录均已复制', 'read_committed 从 100 读取仍需等待', WHITE, size=24)
    d.rule(756)
    d.text(280, 791, '向下表示 offset 增大，不是三次读取。', size=21, anchor='middle')
    d.text(280, 823, '心跳虽已写好，前面仍有未决事务。', size=21, color=MUTED, anchor='middle')
    d.save()


def kafka_lso_outcome():
    d = Drawing('kafka-lso-outcome', 855, '边界相同，交付结果由事务身份决定', '两支互斥 · 标记均在 103，且已完成复制')
    d.card(32, 108, 496, 82, '从图一选择一个结局', '原布局：100 T / 101 U / 102 T', WHITE, size=24)
    d.arrow([(280, 200), (280, 220), (74, 220), (74, 244)], color='teal')
    d.arrow([(280, 220), (513, 220), (513, 527), (490, 527)], color='rust')
    d.rect(32, 254, 456, 196, GREEN)
    d.text(49, 292, 'A · 103 是 COMMIT 标记', size=24, weight=650)
    d.text(49, 332, 'HW = LSO = 104', size=25, weight=600)
    d.text(49, 372, '交付 100 → 101 → 102', size=25, color=TEAL)
    d.text(49, 414, '标记 103 隐藏，下一位置 104', size=22, color=MUTED)
    d.rect(32, 490, 456, 196, PEACH)
    d.text(49, 528, 'B · 103 是 ABORT 标记', size=24, weight=650)
    d.text(49, 568, 'HW = LSO = 104', size=25, weight=600)
    d.text(49, 608, '过滤 T 的 100、102，只交付 101', size=22, color=RUST)
    d.text(49, 650, '标记 103 隐藏，下一位置 104', size=22, color=MUTED)
    d.text(280, 732, '中止不把整段删掉：U 的心跳仍然有效。', size=23, weight=600, anchor='middle')
    d.rule(768)
    d.text(280, 804, '箭头表示分支。下一位置按完整扫描后画出。', size=20, anchor='middle')
    d.text(280, 836, '不表示单次 poll 必须返回整个事务。', size=20, color=MUTED, anchor='middle')
    d.save()


def kafka_eos_split_commit():
    d = Drawing('kafka-eos-split-commit', 843, '调整先后，仍有两次提交之间的缺口', '教学分支 · 输入 P0 的付款在 100 · G 初始为 100')
    for y, title, first, second, third, fourth in [
        (115, 'A · 先写任务，再提交进度', '① Q0 的 200 已有有效任务', '② 进程退出，G 仍为 100', '③ 恢复重读 P0 的 100', '再次发送可能产生第二份有效任务'),
        (447, 'B · 先提交进度，再写任务', '① G 的下一位置已经是 101', '② 进程退出，Q0 还没有任务', '③ 恢复从 P0 的 101 继续', '输入 100 被跳过，任务未产生'),
    ]:
        d.rect(32, y, 496, 275, PEACH)
        d.text(49, y+37, title, size=25, weight=650)
        d.text(49, y+83, first, size=24)
        d.arrow([(73, y+96), (73, y+117)], color='rust')
        d.text(49, y+150, second, size=24)
        d.arrow([(73, y+164), (73, y+185)], color='rust')
        d.text(49, y+218, third, size=24)
        d.text(280, y+255, fourth, size=22, color=RUST, anchor='middle')
    d.rule(759)
    d.text(280, 796, '两支互斥；向下箭头表示各自的时间顺序。', size=20, anchor='middle')
    d.text(280, 828, 'G 保存输入位置，不是输出 Q0 的 offset。', size=20, color=MUTED, anchor='middle')
    d.save()


def kafka_eos_recovery():
    d = Drawing('kafka-eos-recovery', 963, '允许重做，把有效结果与进度一起决定', '教学时序 · Q0 无其他写入 · 下游 read_committed')
    stages = [
        (112, '① T1 写入两项待定数据', 'Q0@200：任务；暂存 G[P0] = 101', 'G 正式位置仍为 100，尚未请求提交', PEACH),
        (310, '② 崩溃后，同一事务标识初始化', 'T1 中止：Q0@201 是 ABORT 标记', '过滤任务 200；G 仍为 100', WHITE),
        (508, '③ 恢复重读 P0@100，开始 T2', 'Q0@202：新任务；加入 G[P0] = 101', '计算再次执行，输出仍等待事务决定', PEACH),
        (706, '④ T2 提交，相关处理完成', 'Q0@203 是 COMMIT；G[P0] = 101', '下游仅交付有效任务 202', GREEN),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 148, fill)
        d.text(49, y+37, title, size=24, weight=650)
        d.text(49, y+80, state, size=22)
        d.text(49, y+123, outcome, size=22, color=MUTED)
    for y in (260, 458, 656):
        d.arrow([(280, y+8), (280, y+40)], color='teal')
    d.rule(890)
    d.text(280, 925, '箭头表示时间，结束状态按标记处理完成画出。', size=20, anchor='middle')
    d.text(280, 952, 'G[P0] 是输入恢复位置值；Q0@ 是输出日志位置。', size=19, color=MUTED, anchor='middle')
    d.save()


def kafka_group_handoff():
    d = Drawing('kafka-group-handoff', 954, '旧进程仍可恢复，旧资格不能继续生效', '教学时序 · G 的普通提交 · 第 7 代 → 第 8 代')
    stages = [
        (112, '① 第 7 代：P0 由 A 处理', 'A 处理完 100，提交下一位置 101', '请求已发出但延迟，G 仍保存 100', PEACH),
        (308, '② A 心跳中断，会话超时', '移除 A，完成第 8 代分工', 'P0 交给 B；B 从保存位置 100 恢复', WHITE),
        (504, '③ B 处理 100、101 后提交', '成员 B / 第 8 代 / 下一位置 102', '协调器接受，G[P0] = 102', GREEN),
        (700, '④ A 的旧请求终于到达', '成员 A / 第 7 代 / 下一位置 101', 'UNKNOWN_MEMBER_ID，保留 102', PEACH),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 146, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+79, state, size=23)
        d.text(49, y+122, outcome, size=22, color=MUTED)
    for y in (258, 454, 650):
        d.arrow([(280, y+8), (280, y+40)], color='teal')
    d.rule(884)
    d.text(280, 921, '箭头表示时间。A 的旧请求没有取得新资格。', size=20, anchor='middle')
    d.text(280, 946, 'G[P0] 表示组保存的下一输入位置。', size=20, color=MUTED, anchor='middle')
    d.save()


def kafka_group_generation_check():
    d = Drawing('kafka-group-generation-check', 840, '认识这个成员，仍要检查请求的代次', '独立分支 · 当前第 8 代 · A 管 P1，B 管 P0')
    d.card(32, 112, 496, 90, '到达的是旧请求', '成员 A / 第 7 代 / P0 下一位置 101', PEACH, size=24)
    d.arrow([(280, 214), (280, 244)], color='teal')
    d.card(32, 256, 496, 100, '① 成员检查：A 仍在名单中', '当前成员为 A、B → 通过', GREEN, size=24)
    d.arrow([(280, 368), (280, 399)], color='rust')
    d.card(32, 411, 496, 106, '② 代次检查：7 不等于 8', '请求的分工依据已经过期', PEACH, size=24)
    d.arrow([(280, 529), (280, 560)], color='rust')
    d.card(32, 572, 496, 106, 'ILLEGAL_GENERATION', '拒绝这次提交，不更新保存位置', PEACH, color=RUST, size=25)
    d.text(280, 726, '成员身份可延续，旧请求不能自动换代。', size=23, weight=600, anchor='middle')
    d.rule(763)
    d.text(280, 800, '箭头表示校验步骤。A、B 是 member ID 简称。', size=20, anchor='middle')
    d.text(280, 828, '不是用新代次重新包装已经过期的工作。', size=20, color=MUTED, anchor='middle')
    d.save()


def kafka_cooperative_target():
    d = Drawing('kafka-cooperative-target', 788, '目标分工没有重复，交接仍可能重叠', '教学反事实 · C 新加入 · 只准备移动 P1')
    stages = [
        (112, '① 当前仍持有的分区', 'A: {P0, P1}   B: {P2}   C: {}', 'P1 目前属于 A', WHITE),
        (292, '② 期望的最终分工', 'A: {P0}   B: {P2}   C: {P1}', '这只是目标，还没有证明 A 已撤回', GREEN),
        (472, '③ 反事实：立刻让 C 执行目标', 'C 已开始 P1，A 尚未收到撤回', 'A 和 C 重叠使用 P1', PEACH),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 136, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+77, state, size=23)
        d.text(49, y+116, outcome, size=22, color=MUTED)
    for y in (248, 428):
        d.arrow([(280, y+8), (280, y+35)], color='rust')
    d.text(280, 660, '本轮可发布的分工，需要考虑旧持有关系。', size=23, weight=600, anchor='middle')
    d.rule(704)
    d.text(280, 744, '箭头表示计划与送达顺序。③ 是错误方案。', size=20, anchor='middle')
    d.text(280, 775, '不是 Kafka 协作式协议实际采用的步骤。', size=20, color=MUTED, anchor='middle')
    d.save()


def kafka_cooperative_rounds():
    d = Drawing('kafka-cooperative-rounds', 874, '本轮先撤回，下一轮再授予', '教学时序 · 所有成员健康 · 第二轮目标不变')
    stages = [
        (112, '① 第一轮发布安全的中间分工', 'A: {P0}   B: {P2}   C: {}', 'P1 暂不授予 C，等待 A 撤回', PEACH),
        (319, '② A 撤回 P1，并请求重新入组', '完成事件 100，成功保存下一位置 101', '下一轮上报：A 只持有 P0，B 持有 P2', WHITE),
        (526, '③ 第二轮授予已无旧持有者的 P1', 'A: {P0}   B: {P2}   C: {P1}', 'C 取得 P1，从保存位置 101 恢复', GREEN),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 155, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+83, state, size=22)
        d.text(49, y+131, outcome, size=22, color=MUTED)
    for y in (267, 474):
        d.arrow([(280, y+9), (280, y+40)], color='teal')
    d.text(280, 731, 'P0、P2 保留关系，无需撤回再初始化。', size=23, weight=600, anchor='middle')
    d.rule(775)
    d.text(280, 815, '箭头表示时间。迁移 P1 会经历交接空档。', size=20, anchor='middle')
    d.text(280, 850, '保留关系不等于整个组协议没有等待。', size=20, color=MUTED, anchor='middle')
    d.save()


def kafka_compaction_rewrite():
    d = Drawing('kafka-compaction-rewrite', 1000, '删去被覆盖的值，留下原来的地址', '教学模型 · P0 · 活动段已滚动到 106')
    d.text(40, 122, '① 清理前：六条记录均可读', size=24, weight=650)
    d.rect(32, 144, 496, 254, WHITE)
    d.text(54, 176, 'offset', size=22, weight=600)
    d.text(181, 176, '订单键', size=22, weight=600)
    d.text(323, 176, '完整新状态', size=22, weight=600)
    for i, (offset, key, state, keep) in enumerate([
        ('100', '42', '已下单', False), ('101', '77', '已付款', True),
        ('102', '99', '待付款', False), ('103', '42', '已付款', False),
        ('104', '99', 'null / 删除', True), ('105', '42', '已发货', True),
    ]):
        y = 211 + 33 * i
        color = TEAL if keep else MUTED
        d.text(58, y, offset, size=23, color=color, weight=600 if keep else 400)
        d.text(200, y, key, size=23, color=color)
        d.text(323, y, state, size=23, color=color)
    d.arrow([(280, 407), (280, 440)], color='teal')
    d.card(32, 452, 496, 100, '② 摘要：键 → 较后的位置', '42→105  ·  77→101  ·  99→104', GREEN, size=24)
    d.arrow([(280, 563), (280, 597)], color='teal')
    d.text(40, 633, '③ 重写后：仍保留删除标记', size=24, weight=650)
    for i, (offset, key, state) in enumerate([
        ('101', '77', '已付款'), ('104', '99', 'null / 删除'), ('105', '42', '已发货')
    ]):
        y = 655 + i * 54
        d.rect(32, y, 496, 46, GREEN)
        d.text(58, y+31, offset, size=23, weight=600)
        d.text(200, y+31, key, size=23)
        d.text(323, y+31, state, size=23)
    d.text(280, 857, '从空表重放：77 已付款，42 已发货', size=23, weight=600, anchor='middle')
    d.text(280, 893, '99 不存在；读取位置最后推进到 106', size=22, anchor='middle')
    d.rule(924)
    d.text(280, 959, '箭头表示清理步骤。原 offset 不重新编号。', size=20, anchor='middle')
    d.text(280, 986, '段界、摘要覆盖范围与结果均为教学设定。', size=20, color=MUTED, anchor='middle')
    d.save()


def kafka_compaction_tombstone():
    d = Drawing('kafka-compaction-tombstone', 1028, '追到了末尾，旧缓存仍可能出错', '教学故障时序 · C 暂停跨过删除保留窗口')
    stages = [
        (112, '① C 在清理前读完 102', '本地：99 = 待付款', '保存的下一读取位置：103', WHITE),
        (302, '② C 暂停，后台先清理旧值', '102 被去掉，104 删除仍保留', '这是 C 清除本地 99 的观察机会', GREEN),
        (492, '③ 保留条件满足，再次清理', '104 也消失；剩余记录：101、105', 'C 仍未恢复，并没有见过删除', PEACH),
        (682, '④ C 从 103 继续，取得 105', '进度追到 106；只更新订单 42', '本地 99 仍是待付款 → 状态错误', PEACH),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 142, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+79, state, size=22)
        d.text(49, y+121, outcome, size=22, color=MUTED)
    for y in (254, 444, 634):
        d.arrow([(280, y+8), (280, y+36)], color='rust')
    d.text(280, 872, '若丢弃旧表，从空表完整重建：', size=23, weight=600, anchor='middle')
    d.text(280, 909, '101 建立 77，105 建立 42；99 不出现', size=22, anchor='middle')
    d.rule(942)
    d.text(280, 979, '箭头表示时间。到期不等于立刻发生清理。', size=20, anchor='middle')
    d.text(280, 1011, '从空表重建与沿用旧缓存，前提不同。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_checkpoint_cut():
    d = Drawing('flink-checkpoint-cut', 866, '边界前的输入，配上边界前的状态', '教学模型 · 单输入 · P0 的 100、101、102')
    d.card(32, 112, 496, 94, '源固定 C7 的下一位置：102', '100、101 已发出；102 尚未发出', GREEN, size=24)
    d.text(40, 260, '源向下游发送的逻辑顺序（左 → 右）', size=23, weight=600)
    for x, title, detail, fill in [
        (32, '100', '+10 元', WHITE), (162, '101', '+20 元', WHITE),
        (292, 'C7', '边界标记', PEACH), (422, '102', '+5 元', WHITE),
    ]:
        d.card(x, 292, 106, 84, title, detail, fill, size=24)
    for x in (138, 268, 398):
        d.arrow([(x+4, 333), (x+18, 333)], color='teal')
    d.text(280, 416, 'C7 不越过 100、101，102 也不能越过 C7', size=21, anchor='middle')
    d.arrow([(345, 434), (345, 459), (280, 459), (280, 482)], color='rust')
    d.rect(32, 494, 496, 134, GREEN)
    d.text(49, 530, '算子收到 C7：固定 sum = 30', size=24, weight=650)
    d.text(49, 573, '已包含 100、101：10 + 20 = 30', size=23)
    d.text(49, 610, '尚未包含 102：它的 5 元属于边界之后', size=22, color=MUTED)
    d.arrow([(280, 640), (280, 670)], color='teal')
    d.card(32, 682, 496, 88, 'C7 的配套视图', '下一源位置 102  ·  算子总额 30', GREEN, size=24)
    d.rule(797)
    d.text(280, 829, '箭头表示数据顺序与取快照的因果关系。', size=20, anchor='middle')
    d.text(280, 855, '视图已固定，保存与整轮确认仍待完成。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_checkpoint_replay():
    d = Drawing('flink-checkpoint-replay', 1048, '状态回到 30，最后的 5 元重新计算', '教学时序 · C7 成功 · C8 未完成时故障')
    stages = [
        (112, '① 固定 C7，异步保存', 'C7：下一源位置 102  ·  sum = 30', '后续实时更新不能改写这份旧视图', GREEN),
        (314, '② 实时计算继续处理 102', '实时 sum：30 + 5 = 35', 'C7 仍为 102 / 30，不是 103 / 35', WHITE),
        (516, '③ C7 已完成，随后机器故障', 'C8 尚未完成 → 选最新完成的 C7', '丢弃故障前的工作状态 sum = 35', PEACH),
        (718, '④ 恢复 C7，再处理输入 102', '载入 sum = 30，从 102 重读 5 元', '重新得到 35；下一源位置推进到 103', GREEN),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 148, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+82, state, size=22)
        d.text(49, y+128, outcome, size=22, color=MUTED)
    for y in (260, 462, 664):
        d.arrow([(280, y+9), (280, y+42)], color='teal')
    d.text(280, 913, '输入 102 执行过两次，有效状态只加一次。', size=23, weight=600, anchor='middle')
    d.text(280, 950, '下游仍可能再次收到累计值 35。', size=22, anchor='middle')
    d.rule(980)
    d.text(280, 1014, '箭头表示先后，数字是教学推演。', size=20, anchor='middle')
    d.text(280, 1039, '受管状态恢复不等于外部输出自动撤回。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_alignment_mixed_cut():
    d = Drawing('flink-alignment-mixed-cut', 1008, '不挡住快通道，未来混进旧快照', '教学反事实 · C8 下一位置：P0:102 · P1:201')
    d.card(32, 112, 496, 90, '开始观察：sum = 30', 'P0 的 100、101 已计入，P1 的 200 尚未计入', WHITE, size=24)
    d.text(40, 247, '快通道 P0：先收到 C8', size=23, weight=650)
    for x, title, detail, fill in [
        (32, '100、101', '10 + 20 已计入', GREEN),
        (208, 'C8 已到', '仅作登记', PEACH),
        (384, '102:+5', '被继续处理', PEACH),
    ]:
        d.card(x, 270, 144, 84, title, detail, fill, size=23)
    d.text(40, 412, '慢通道 P1：200 和 C8 后到', size=23, weight=650)
    for x, title, detail, fill in [
        (32, '200:+7', '随后处理', WHITE),
        (208, 'C8 后到', '现在标记齐备', PEACH),
        (384, '201:+3', '留在快照之后', WHITE),
    ]:
        d.card(x, 435, 144, 84, title, detail, fill, size=23)
    for y in (311, 476):
        d.arrow([(184, y), (200, y)], color='rust')
        d.arrow([(360, y), (376, y)], color='rust')
    d.text(280, 569, '自然方案：先算 5，再算 7，等齐才保存', size=22, anchor='middle')
    d.arrow([(280, 588), (280, 622)], color='rust')
    d.rect(32, 634, 496, 144, PEACH)
    d.text(49, 672, 'C8 错误快照：30 + 5 + 7 = 42', size=24, weight=650)
    d.text(49, 717, '源位置却仍是 P0:102 · P1:201', size=23)
    d.text(49, 759, '恢复重读 5、3：42 + 5 + 3 = 50', size=23, color=RUST)
    d.card(32, 814, 496, 82, '正确总额应为 45，多算的是那笔 5 元', '', PEACH, color=RUST, size=22)
    d.rule(927)
    d.text(280, 960, '横箭头表示通道顺序，行间没有全局顺序。', size=20, anchor='middle')
    d.text(280, 990, '这是错误方案，真实的对齐步骤见图二。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_alignment_recovery():
    d = Drawing('flink-alignment-recovery', 1100, '先让未到边界的通道走到边界', '教学时序 · 暂停交付不等于丢弃后续记录')
    stages = [
        (112, '① P0 的 C8 先到，sum = 30', '暂停 P0 后续交付：102 的 5 元先等', 'P1 继续处理标记前的记录', PEACH),
        (324, '② 加入 P1 的 7 元，再收到 C8', 'sum = 37，两条通道都到达边界', '固定 C8：P0:102 · P1:201 · 总额 37', GREEN),
        (536, '③ 同步步骤结束，解除暂停', '实时：37 + 5 + 3 = 45', 'C8 旧视图仍为 37，后台继续保存', WHITE),
        (748, '④ C8 完成后故障：配套恢复', '恢复 37，重读 P0:102 和 P1:201', '再得 45；下一位置分别为 103、202', GREEN),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 154, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+83, state, size=22)
        d.text(49, y+132, outcome, size=22, color=MUTED)
    for y in (266, 478, 690):
        d.arrow([(280, y+9), (280, y+44)], color='teal')
    d.text(280, 955, '快照承接 10、20、7；重放只补回 5、3。', size=23, weight=600, anchor='middle')
    d.text(280, 996, '本例故障时，C8 是最新完成的检查点。', size=22, anchor='middle')
    d.rule(1029)
    d.text(280, 1064, '向下箭头表示时间，数字是教学推演。', size=20, anchor='middle')
    d.text(280, 1090, '通道恢复处理可早于整轮可靠保存完成。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_unaligned_capture():
    d = Drawing('flink-unaligned-capture', 988, '7 元还没算进去，恢复责任不能丢', '教学模型 · C9 源位置：P0:102 · P1:201')
    d.card(32, 112, 496, 92, '任务开始处理首个 C9 标记', 'P0 的 10、20 已计入，P1 的 7 尚未计入', WHITE, size=24)
    d.rect(32, 260, 232, 132, GREEN)
    d.text(148, 298, '算子工作状态', size=24, weight=650, anchor='middle')
    d.text(148, 342, 'sum = 30', size=26, anchor='middle')
    d.text(148, 377, '来自 10 + 20', size=22, color=MUTED, anchor='middle')
    d.rect(296, 260, 232, 132, PEACH)
    d.text(412, 298, 'P1 输入缓冲', size=24, weight=650, anchor='middle')
    d.text(412, 342, '200:+7', size=26, anchor='middle')
    d.text(412, 377, '尚未交给求和函数', size=22, color=MUTED, anchor='middle')
    d.arrow([(148, 402), (148, 433), (180, 433), (180, 478)], color='teal')
    d.arrow([(412, 402), (412, 433), (380, 433), (380, 478)], color='rust')
    d.text(112, 458, '固定', size=21, color=TEAL, anchor='middle')
    d.text(449, 458, '捕获', size=21, color=RUST, anchor='middle')
    d.rect(32, 492, 496, 224, GREEN)
    d.text(49, 532, 'C9 的配套恢复材料', size=25, weight=650)
    d.text(49, 578, '源位置：P0:102 · P1:201', size=23)
    d.text(49, 625, '算子快照：sum = 30', size=24)
    d.text(49, 674, '通道状态：P1 的 200:+7', size=24)
    d.text(280, 772, '边界前的 37 元，由 30 + 7 共同承接。', size=23, weight=600, anchor='middle')
    d.text(280, 817, '标记可以先推进，7 元数据仍需保留。', size=23, anchor='middle')
    d.rule(867)
    d.text(280, 906, '箭头表示状态固定与通道捕获的归属。', size=20, anchor='middle')
    d.text(280, 939, '只画 P1 的一条记录，其他通道无恢复数据。', size=20, color=MUTED, anchor='middle')
    d.text(280, 972, '固定与捕获不等于整轮可靠保存已完成。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_unaligned_recovery():
    d = Drawing('flink-unaligned-recovery', 1100, '先补通道缺口，再接源的后续数据', '教学恢复时序 · C9 是最新完成的检查点')
    stages = [
        (112, '① C9 完整成功，材料成套保存', '源 P0:102 / P1:201 · 算子 30', '另有通道记录 P1 的 200:+7', GREEN),
        (324, '② 实时总额已到 45，任务故障', '协调器与可靠存储仍可用，选择 C9', '故障前的工作状态 45 被丢弃', PEACH),
        (536, '③ 载入 30，重放通道的 7', 'sum：30 + 7 = 37', '消费通道记录 200，不再从源补 200', WHITE),
        (748, '④ 从源位置接上后续数据', 'P0:102 加 5，P1:201 加 3', '37 + 5 + 3 = 45；下一位置 103 / 202', GREEN),
    ]
    for y, title, state, outcome, fill in stages:
        d.rect(32, y, 496, 154, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+83, state, size=22)
        d.text(49, y+132, outcome, size=22, color=MUTED)
    for y in (266, 478, 690):
        d.arrow([(280, y+9), (280, y+44)], color='teal')
    d.text(280, 954, '漏掉通道 7 → 38；把 7 补两次 → 52', size=23, weight=600, color=RUST, anchor='middle')
    d.text(280, 995, '源位置与通道重放，必须共同解释恢复。', size=22, anchor='middle')
    d.rule(1029)
    d.text(280, 1064, '箭头是选定的教学时序，非运行追踪。', size=20, anchor='middle')
    d.text(280, 1090, '每条通道先接续恢复数据，再接后续数据。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_filesink_publication():
    d = Drawing('flink-filesink-publication', 1040, '先保存发布责任，再发布文件', 'C10 · 单 writer、单 bucket · 教学模型')
    stages = [
        (112, '① 处理 P0 的 100、101', 'sum = 30；F10 正在写（in-progress）', '两行：(100,10) · (101,30)', WHITE),
        (314, '② writer 收到 C10，关闭 F10', 'F10 待提交（pending）· 产生 H10', 'H10 交给 committer，正文留在磁盘', PEACH),
        (516, '③ C10 整轮可靠完成', '下一源位置 102 · 算子状态 30', '提交端状态包含 H10，可恢复补交', GREEN),
        (718, '④ committer 提交同一份 F10', 'F10 正式完成（finished）', '读者此后才将这两行作为正式结果', GREEN),
    ]
    for y, title, state, detail, fill in stages:
        d.rect(32, y, 496, 154, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+83, state, size=22)
        d.text(49, y+132, detail, size=22, color=MUTED)
    for y in (266, 468, 670):
        d.arrow([(280, y+9), (280, y+42)], color='teal')
    d.text(280, 923, '字节已写下 ≠ 检查点完成 ≠ 文件已发布', size=22, weight=600, anchor='middle')
    d.rule(954)
    d.text(280, 988, '箭头：先后与提交责任传递；非运行追踪。', size=20, anchor='middle')
    d.text(280, 1021, 'F10、H10 为代号；pending 是逻辑状态。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_filesink_recovery():
    d = Drawing('flink-filesink-recovery', 1240, '恢复既要重放，也要补交', '原机进程故障 · 磁盘与 C10 保留 · 教学时序')
    stages = [
        (112, '① C10 完成，F10 尚未发布', 'C10：位置 102 · 状态 30 · H10', '实时 sum=35；F11 暂存 (102,35)', PEACH),
        (314, '② 进程故障，恢复到 C10', '装载 30；凭 H10 补交原 F10', 'F10 finished；旧 F11 不当正式结果', WHITE),
        (516, '③ 从 P0:102 重读 5 元', 'sum：30 + 5 = 35', '新尝试 F11R 写入 (102,35)', WHITE),
        (718, '④ C11 完成后提交 F11R', 'F10 与 F11R 均为 finished', '正式行：(100,10) · (101,30) · (102,35)', GREEN),
    ]
    for y, title, state, detail, fill in stages:
        d.rect(32, y, 496, 154, fill)
        d.text(49, y+36, title, size=24, weight=650)
        d.text(49, y+83, state, size=22)
        d.text(49, y+132, detail, size=21, color=MUTED)
    for y in (266, 468, 670):
        d.arrow([(280, y+9), (280, y+42)], color='teal')
    d.rect(32, 916, 496, 170, GREEN)
    d.text(49, 955, '相邻窗口：F10 在故障前已发布？', size=23, weight=650)
    d.text(49, 1002, '恢复仍重试 H10 · 暂存源无、正式目标有', size=21)
    d.text(49, 1052, '本地实现不再移动，不生成第二份文件。', size=22)
    d.rule(1120)
    d.text(280, 1157, '重复尝试同一提交，不是换名重写正文。', size=22, weight=600, anchor='middle')
    d.text(280, 1192, '只读 finished；旧尝试字节可暂时残留。', size=20, color=MUTED, anchor='middle')
    d.text(280, 1224, '箭头为主路径先后；下框是另一故障窗口。', size=20, color=MUTED, anchor='middle')
    d.save()


def flink_keygroups_assignment():
    d = Drawing('flink-keygroups-assignment', 910, '键组不变，处理者可以换', '最大并行度 M=8 · 当前并行度从 P=2 变 P=3')
    for x, title, detail, fill in [(32, '客户 3 → g1', 'sum = 10', GREEN),
                                  (202, '客户 9 → g3', 'sum = 25', PEACH),
                                  (372, '客户 1 → g6', 'sum = 7', GREEN)]:
        d.card(x, 112, 156, 100, title, detail, fill, size=22)
    d.text(32, 267, '保存 S12 时：P=2', size=24, weight=650)
    for x, w, title in [(32,244,'旧 0：g0–g3'),(284,244,'旧 1：g4–g7')]:
        d.rect(x, 287, w, 124, WHITE)
        d.text(x+w/2, 321, title, size=23, anchor='middle', weight=600)
    for g in range(8):
        x=36+62*g
        fill=PEACH if g==3 else GREEN if g in (1,6) else PAPER
        d.card(x, 342, 54, 53, 'g'+str(g), fill=fill, size=22)
    for g in (1,3,6):
        x=63+62*g
        d.arrow([(x,420),(x,463)],color='rust' if g==3 else 'teal')
    d.text(32, 500, '恢复 S12 时：P=3', size=24, weight=650)
    for x,w,title in [(32,182,'新 0：g0–g2'),(218,182,'新 1：g3–g5'),(404,124,'新 2：g6–g7')]:
        d.rect(x, 520, w, 124, WHITE)
        d.text(x+w/2,554,title,size=20,anchor='middle',weight=600)
    for g in range(8):
        x=36+62*g
        fill=PEACH if g==3 else GREEN if g in (1,6) else PAPER
        d.card(x,575,54,53,'g'+str(g),fill=fill,size=22)
    d.text(280,693,'新 0：客户 3=10 · 新 1：客户 9=25',size=23,anchor='middle')
    d.text(280,735,'新 2：客户 1=7；每键仍有自己的 sum',size=23,anchor='middle')
    d.rule(779)
    d.text(280,817,'竖箭头：同一键组的身份延续。',size=21,anchor='middle')
    d.text(280,854,'组边界决定新主人，不按旧任务号照搬。',size=21,weight=600,anchor='middle')
    d.text(280,890,'只画三个键；空组有归属，组不等于文件。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_keygroups_restore():
    d = Drawing('flink-keygroups-restore', 1090, '恢复状态与后续记录必须同向', 'S12 已完成 · 源下一位置 104 · 放大新任务 1')
    for x,title,groups,line1,line2 in [(32,'旧 0 的句柄 H0','g0–g3','g1：客户 3=10','g3：客户 9=25'),
                                      (286,'旧 1 的句柄 H1','g4–g7','g6：客户 1=7','g4、g5 无客户记录')]:
        d.rect(x,112,242,184,WHITE)
        d.text(x+121,148,title,size=23,weight=650,anchor='middle')
        d.text(x+121,188,groups,size=23,anchor='middle')
        d.text(x+121,231,line1,size=21,anchor='middle')
        d.text(x+121,273,line2,size=21,color=MUTED,anchor='middle')
    d.arrow([(153,307),(153,378)],color='rust')
    d.arrow([(407,307),(407,378)],color='teal')
    d.text(93,351,'取 g3',size=21,color=RUST,anchor='middle')
    d.text(469,351,'取 g4–g5',size=20,color=TEAL,anchor='middle')
    d.rect(32,394,496,178,GREEN)
    d.text(280,434,'新 1 的目标范围：g3–g5',size=24,weight=650,anchor='middle')
    d.text(280,484,'恢复 g3：客户 9 的 sum = 25',size=23,anchor='middle')
    d.text(280,536,'g4、g5 也归新 1，本例无客户记录',size=22,color=MUTED,anchor='middle')
    d.arrow([(280,583),(280,618)],color='teal')
    d.rect(32,634,496,154,GREEN)
    d.text(280,674,'输入 104：客户 9 再付 3 元',size=24,weight=650,anchor='middle')
    d.text(280,722,'仍属 g3 → floor(3×3/8) = 新 1',size=23,anchor='middle')
    d.text(280,768,'与旧状态相遇：25 + 3 = 28',size=24,weight=600,anchor='middle')
    d.rect(32,830,496,123,PEACH)
    d.text(280,870,'若按相同任务号照搬旧状态：',size=23,weight=600,anchor='middle')
    d.text(280,919,'25 留在新 0；新 1 从零加，误得 3',size=23,color=RUST,anchor='middle')
    d.rule(986)
    d.text(280,1020,'箭头：状态选取与后续路由；非运行追踪。',size=20,anchor='middle')
    d.text(280,1054,'H0、H1 为句柄代号，不是一组一份文件。',size=20,color=MUTED,anchor='middle')
    d.text(280,1080,'旧执行已停止，只保留一个有效主人。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_watermark_minimum():
    d = Drawing('flink-watermark-minimum', 1000, '快路不能替慢路结束过去', 'D=2000 毫秒 · 两路始终 active · 教学起点')
    d.rect(32,112,242,208,WHITE)
    d.text(153,150,'快路 P0',size=24,weight=650,anchor='middle')
    d.text(153,198,'1000:+10',size=23,anchor='middle')
    d.text(153,244,'8000:+20',size=23,anchor='middle')
    d.text(153,292,'12000:+5（下窗）',size=21,color=MUTED,anchor='middle')
    d.rect(286,112,242,208,WHITE)
    d.text(407,150,'慢路 P1',size=24,weight=650,anchor='middle')
    d.text(407,198,'7000:+7 已到',size=23,anchor='middle')
    d.text(407,244,'9000:+3 尚未到',size=22,color=RUST,anchor='middle')
    d.text(407,292,'不能替它结束等待',size=21,color=MUTED,anchor='middle')
    for x in (153,407):d.arrow([(x,329),(x,348)],color='teal')
    d.card(32,362,242,100,'m0 = 12000','W0 = 9999',GREEN,size=24)
    d.card(286,362,242,100,'m1 = 7000','W1 = 4999',PEACH,size=24)
    for x in (153,407):d.arrow([(x,473),(x,509)],color='teal')
    d.rect(32,524,496,122,GREEN)
    d.text(280,566,'汇合进度 W = min(9999,4999)',size=24,weight=650,anchor='middle')
    d.text(280,618,'W = 4999，慢路仍决定等待边界',size=23,anchor='middle')
    d.arrow([(280,658),(280,695)],color='teal')
    d.rect(32,710,496,144,PEACH)
    d.text(280,750,'目标窗口 [0,10000)：sum = 37',size=24,weight=650,anchor='middle')
    d.text(280,797,'4999 < 9999，尚未达到触发时刻',size=23,anchor='middle')
    d.text(280,834,'P0 的 5 元继续留在下一窗口',size=21,color=MUTED,anchor='middle')
    d.rule(900)
    d.text(280,940,'箭头表示进度汇合；不是数据排序。',size=21,anchor='middle')
    d.text(280,978,'时间均为相对起点的毫秒；非运行追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_watermark_window():
    d = Drawing('flink-watermark-window', 1060, '先推进时间，再触发与清理', '目标窗口 [0,10000) · allowedLateness = 0')
    stages=[
        (112,'① P1 送到 9000:+3','旧窗口：37 + 3 = 40','W1=6999 → W=6999，继续等待',WHITE),
        (318,'② P1 送到 12000:+2','下一窗口：5 + 2 = 7','W0=W1=9999 → W=9999',GREEN),
        (524,'③ 触发事件时间定时器 9999','主输出：旧窗口结果 40','零允许迟到：输出后清理旧窗口状态',GREEN),
        (730,'④ P1 又送到 6000:+4','已过清理边界 → 迟到侧输出','主结果不自动改成 44，W 不后退',PEACH),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,154,fill)
        d.text(49,y+36,title,size=24,weight=650)
        d.text(49,y+83,state,size=23)
        d.text(49,y+132,detail,size=22,color=MUTED)
    for y in (266,472,678):d.arrow([(280,y+9),(280,y+44)],color='teal')
    d.text(280,936,'终点：旧窗已清理，下一窗口仍保存 7',size=23,weight=600,anchor='middle')
    d.rule(967)
    d.text(280,1006,'箭头：选定教学先后；非运行或性能证据。',size=20,anchor='middle')
    d.text(280,1042,'4 元违反乱序界，不会让水位线自动倒退。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_asyncio_segments():
    d = Drawing('flink-asyncio-segments', 974, '完成了，还得等到自己的段', '容量 4 · 请求并发，输出资格按段推进')
    d.card(32,112,496,100,'输入：A → B → W → C','A:8000,+20 · B:9000,+3 · C:12000,+5',size=25)
    d.text(280,259,'A、B、C 的三个外部查询均已发起',size=23,anchor='middle')
    d.rect(32,286,496,148,WHITE)
    d.text(280,326,'段 1：A、B 均未完成',size=24,weight=650,anchor='middle')
    d.text(280,374,'本段可乱序，当前还没有结果可输出',size=23,anchor='middle')
    d.text(280,414,'A、B 的输入条目各占一个位置',size=21,color=MUTED,anchor='middle')
    d.arrow([(280,446),(280,471)],color='rust')
    d.rect(32,486,496,112,PEACH)
    d.text(280,525,'段 2：W=9999，条目已完成',size=24,weight=650,anchor='middle')
    d.text(280,573,'仍要等段 1 的结果全部输出',size=23,anchor='middle')
    d.arrow([(280,610),(280,637)],color='rust')
    d.rect(32,652,496,140,GREEN)
    d.text(280,690,'段 3：C′ 查询已完成',size=24,weight=650,anchor='middle')
    d.text(280,738,'t=12000,+5，先缓存，不跨过 W',size=23,anchor='middle')
    d.text(280,775,'没有输出，仍然占一个位置',size=21,color=MUTED,anchor='middle')
    d.text(280,845,'队列占用：A + B + W + C = 4',size=24,weight=600,anchor='middle')
    d.rule(877)
    d.text(280,913,'箭头：段间输出资格；不是请求串行执行。',size=20,anchor='middle')
    d.text(280,949,'W 不查外部服务，但也占队列条目。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_asyncio_emission():
    d = Drawing('flink-asyncio-emission', 1080, '回调顺序，不等于下游顺序', '选定回调先后 C → B → A · 均在超时前')
    stages=[
        (112,'① C 的回调先递交结果','C′ 缓存在后段，尚无下游输出','队列占用 4；A、B 仍待完成',PEACH),
        (318,'② B 完成，可以先出首段','输出 B′：旧窗口得到 3','剩 A、W、C；队列占用降为 3',GREEN),
        (524,'③ A 完成，首段才排空','输出 A′：3 + 20 = 23','现在允许 W 通过，不能漏掉这 20',GREEN),
        (730,'④ 输出 W，然后才输出 C′','W 触发旧窗口 23；C′ 进入下一窗口','下一窗口为 5；队列最终排空',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,154,fill)
        d.text(49,y+36,title,size=24,weight=650)
        d.text(49,y+83,state,size=22)
        d.text(49,y+132,detail,size=22,color=MUTED)
    for y in (266,472,678):d.arrow([(280,y+9),(280,y+44)],color='teal')
    d.text(280,938,'下游：B′ → A′ → W → C′',size=25,weight=650,anchor='middle')
    d.rule(970)
    d.text(280,1010,'箭头：教学先后，不是运行或性能证据。',size=20,anchor='middle')
    d.text(280,1046,'容量按输入条目计；时间戳沿用原记录。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_mailbox_wait_cycle():
    d = Drawing('flink-mailbox-wait-cycle', 984, '只等空位，会把完成待办也堵住', '错误等待方案 · 业务队列与 mailbox 是两个容器')
    d.card(32,112,496,100,'Q：A 的查询已经返回','只投递 R_A，不直接移除业务队列中的 A',size=24)
    d.arrow([(280,224),(280,248)],color='teal')
    d.rect(32,264,496,122,PEACH)
    d.text(280,306,'mailbox：R_A 已排队',size=25,weight=650,anchor='middle')
    d.text(280,355,'等待任务线程 T 来执行',size=23,anchor='middle')
    d.arrow([(280,398),(280,428)],color='rust')
    d.rect(32,444,496,122,PEACH)
    d.text(280,486,'T：处理 B，普通阻塞等空位',size=24,weight=650,anchor='middle')
    d.text(280,536,'B 未入队；T 不再执行待办',size=23,anchor='middle')
    d.arrow([(280,578),(280,608)],color='rust')
    d.rect(32,624,496,122,PEACH)
    d.text(280,666,'业务队列：只有 A，占用 1/1',size=24,weight=650,anchor='middle')
    d.text(280,715,'释放空位，要先执行 R_A 并输出 A′',size=22,anchor='middle')
    d.arrow([(529,685),(545,685),(545,325),(530,325)],color='rust')
    d.text(280,804,'T 等空位 → 空位等 R_A → R_A 等 T',size=23,weight=650,color=RUST,anchor='middle')
    d.rule(845)
    d.text(280,884,'红箭头：等待依赖；绿箭头：投递待办。',size=20,anchor='middle')
    d.text(280,921,'不考虑取消与故障，正常完成路径无法前进。',size=20,color=MUTED,anchor='middle')
    d.text(280,958,'教学依赖图，不是实际线程追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_mailbox_yield_resume():
    d = Drawing('flink-mailbox-yield-resume', 1238, '同一线程，先释放资源再回来', '容量 1 · T 始终是任务线程 · Q 只递交结果')
    stages=[
        (112,'① T 处理 B，入队失败','业务队列只有 A，占用 1/1','B 仍在当前调用中，尚未发起查询',PEACH),
        (310,'② T 在原调用内执行 yield','等待一封可执行 mail','Q 完成 A 后，投递 R_A 并唤醒 T',WHITE),
        (508,'③ T 执行 R_A，输出 A′','A 被移除，占用变为 0/1','没有换线程；B 的原调用仍未返回',GREEN),
        (706,'④ yield 返回，T 重试 B 入队','B 入队成功，占用重新为 1/1','此时才发起 B 的查询，然后返回',GREEN),
        (904,'⑤ Q 投递 R_B，T 再执行它','输出 B′，业务队列最终为空','A′、B′ 各输出一次；片段结束',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,148,fill)
        d.text(49,y+36,title,size=24,weight=650)
        d.text(49,y+82,state,size=23)
        d.text(49,y+127,detail,size=22,color=MUTED)
    for y in (260,458,656,854):d.arrow([(280,y+9),(280,y+37)],color='teal')
    d.text(280,1105,'等待条件必须重查，不是执行过 mail 就有空位。',size=21,weight=600,anchor='middle')
    d.rule(1144)
    d.text(280,1183,'箭头：选定教学先后，不是线程切换记录。',size=20,anchor='middle')
    d.text(280,1220,'业务队列更新与输出，均由同一 T 完成。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_credit_reserved_capacity():
    d = Drawing('flink-credit-reserved-capacity', 880, '先承诺接收位置，再允许发送', '固定两个专属位置 · 普通数据块 · 教学模型')
    d.rect(32,118,496,176,PEACH)
    d.text(54,158,'发送端 S：本通道的输出队列',size=24,weight=650)
    d.card(54,180,220,88,'C 已就绪','留在发送侧等待',size=24)
    d.card(292,180,214,88,'可用 credit = 0','初始 2 已被花完',fill=PEACH,color=RUST,size=23)
    d.arrow([(168,310),(168,410)],color='teal')
    d.text(204,344,'A、B 已发送',size=24,weight=600)
    d.text(204,383,'每块消耗 1 个额度',size=22,color=MUTED)
    d.rect(32,430,496,226,GREEN)
    d.text(54,470,'接收端 R：两个位置都已有承诺',size=24,weight=650)
    d.card(54,492,220,94,'位置 1 → A','容量 32 KiB',fill=WHITE,size=24)
    d.card(292,492,214,94,'位置 2 → B','容量 32 KiB',fill=WHITE,size=24)
    d.text(280,630,'A、B 在途或已接收，均计为尚未回收',size=22,anchor='middle')
    d.text(280,710,'不能把同一个位置同时承诺给 C',size=25,weight=650,color=RUST,anchor='middle')
    d.rule(751)
    d.text(280,792,'绿箭头：数据传输；不是共享物理内存。',size=21,anchor='middle')
    d.text(280,829,'只有位置可复用，才可能产生新增额度。',size=21,color=MUTED,anchor='middle')
    d.text(280,862,'无共享借入、无控制事件；不是运行追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_credit_recycle_accounting():
    d = Drawing('flink-credit-recycle-accounting', 1260, '回收空位与额度到账，是两步', '固定容量 2 · 每行 c + o + u = 2 · 教学先后')
    stages=[
        ('① 初始额度已到达 S','R 的两个位置都可承接数据',2,0,0,WHITE),
        ('② S 发送 A','A 已占一份接收承诺，可以仍在途',1,1,0,GREEN),
        ('③ S 发送 B，C 开始等额度','A、B 共占两份；额度已用尽',0,2,0,PEACH),
        ('④ R 回收 A 的位置','新位置可用；+1 通知尚未到达 S',0,1,1,WHITE),
        ('⑤ +1 额度到达 S','B 仍未回收；S 得到一次发送资格',1,1,0,GREEN),
        ('⑥ S 发送 C，额度又归零','B、C 各占一份接收承诺',0,2,0,GREEN),
        ('⑦ B、C 回收，通知全部到账','片段结束，两个位置可再承接数据',2,0,0,GREEN),
    ]
    for i,(title,detail,c,o,u,fill) in enumerate(stages):
        y=112+i*142
        d.rect(32,y,496,116,fill)
        d.text(49,y+30,title,size=24,weight=650)
        d.text(49,y+66,detail,size=21,color=MUTED)
        d.text(280,y+100,f'c = {c}          o = {o}          u = {u}',size=24,weight=650,anchor='middle')
        if i<6:d.arrow([(280,y+120),(280,y+136)],color='teal')
    d.rule(1106)
    d.text(48,1142,'c：发送端 S 可花的额度',size=22)
    d.text(48,1177,'o：已发送、接收位置尚未回收的块数',size=22)
    d.text(48,1212,'u：已回收、但新额度尚未到达 S 的位置数',size=21)
    d.text(280,1245,'u 包含通知待发送与在途；不是抓包结果。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_incremental_file_sets():
    d = Drawing('flink-incremental-file-sets', 1050, '文件清单完整，重复内容不重传', '框内是引用清单 · F1、F2 在远端各只存一份')
    d.rect(32,112,496,234,WHITE)
    d.text(54,151,'C21：源位置 102 · 恢复信息 M21',size=24,weight=650)
    d.card(54,173,216,98,'引用 F1','键 3 = 10',size=24)
    d.card(290,173,216,98,'引用 F2','键 9 = 25',size=24)
    d.text(280,319,'首次上传 F1、F2；本轮完整成功',size=23,anchor='middle')
    d.arrow([(102,361),(102,406)],color='teal')
    d.text(144,392,'输入 102：给键 9 加 3',size=23)
    d.rect(32,430,496,406,GREEN)
    d.text(54,471,'C22：源位置 103 · 恢复信息 M22',size=24,weight=650)
    d.card(54,496,216,103,'复用引用 F1','键 3 = 10',size=23)
    d.card(290,496,216,103,'复用引用 F2','键 9 = 25（旧）',size=23)
    d.card(54,622,452,98,'新增引用 F3','键 9 = 28（新版本遮住旧值）',fill=PEACH,size=24)
    d.text(280,763,'SST 内容新增仅 F3；本轮非 SST 另存',size=23,weight=600,anchor='middle')
    d.text(280,808,'完整 SST 集合仍是 F1、F2、F3',size=24,anchor='middle')
    d.text(280,896,'恢复 C22：键 3 = 10，键 9 = 28',size=25,weight=650,anchor='middle')
    d.rule(937)
    d.text(280,976,'M21、M22 是恢复信息集合的教学代号。',size=21,anchor='middle')
    d.text(280,1010,'箭头：选定状态演化；不是上传追踪。',size=21,color=MUTED,anchor='middle')
    d.text(280,1039,'复用的是文件依赖，不是逐笔业务补丁。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_incremental_retention():
    d = Drawing('flink-incremental-retention', 1120, '创建者退役，不代表共享文件可删', '普通保留策略：最近两轮已完成检查点 · 教学模型')
    stages=[
        (112,'① 保留 C21、C22','C21 → F1、F2','C22 → F1、F2、F3','F1、F2 被两轮使用；F3 被 C22 使用',WHITE),
        (406,'② C23 完成，C21 退役','C22 → F1、F2、F3','C23 → G（合并后的完整 SST）','旧文件仍由 C22 保护，不能删除',PEACH),
        (700,'③ C24 完成，C22 退役','C23 → G；C24 → G','G 继续保留，C24 复用它','F1、F2、F3 才具备回收条件',GREEN),
    ]
    for y,title,line1,line2,detail,fill in stages:
        d.rect(32,y,496,236,fill)
        d.text(52,y+40,title,size=25,weight=650)
        d.text(52,y+96,line1,size=24)
        d.text(52,y+150,line2,size=23)
        d.text(280,y+208,detail,size=22,weight=600,anchor='middle')
    for y in (348,642):d.arrow([(280,y+12),(280,y+45)],color='teal')
    d.text(280,980,'C22 后无新输入；G 仍表示 3=10、9=28',size=22,anchor='middle')
    d.rule(1015)
    d.text(280,1053,'箭头：完成后的选定先后；不是删除时序。',size=21,anchor='middle')
    d.text(280,1088,'无其他持有者；可回收不等于立即物理删除。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_ttl_visibility():
    d = Drawing('flink-ttl-visibility', 1108, '资格到期，不要求文件同时删除', '键 9 · TTL 10000 ms · 读取不续期')
    stages=[
        (112,'① t=1000：写入 28','保存表示 (28, 1000)','随后进入 SST 文件 F',GREEN),
        (322,'② t=9000：读取返回 28','时间戳仍为 1000，不续期','到期边界仍是 11000',GREEN),
        (532,'③ t=11000：读取资格失效','1000 + 10000 <= 11000','此处没有实际读取，也没有后台清理',PEACH),
        (742,'④ t=12000：拍摄 C31','F 中仍可能保存 (28, 1000)','增量检查点不逐项过滤 TTL；随后完成',WHITE),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,156,fill)
        d.text(50,y+37,title,size=25,weight=650)
        d.text(50,y+86,state,size=24)
        d.text(50,y+134,detail,size=22,color=MUTED)
    for y in (268,478,688):d.arrow([(280,y+12),(280,y+42)],color='teal')
    d.text(280,957,'同一份旧表示，可以仍存在却已不能返回',size=23,weight=600,anchor='middle')
    d.rule(994)
    d.text(280,1035,'关闭默认后台清理，且未另配显式策略。',size=21,anchor='middle')
    d.text(280,1072,'箭头：教学先后；单位毫秒，不是运行追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def flink_ttl_restore():
    d = Drawing('flink-ttl-restore', 1070, '恢复旧字节，不会重开有效期', '同一 10 秒策略 · 不返回过期值')
    stages=[
        (112,'① 已完成 C31 → 文件 F','键 9：用户值 28，时间戳 1000','到期边界 11000，随旧表示一起可推导',WHITE),
        (312,'② t=15000：恢复保存的表示','仍是 (28, 1000)','没有把时间戳改成恢复时刻',WHITE),
        (512,'③ t=15000：调用 value()','11000 <= 15000，已经过期','调用底层 clear；返回 null',PEACH),
        (712,'④ t=16000：输入增量 3','空值按 0 算：0 + 3 = 3','写入 (3, 16000)；新边界 26000',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,150,fill)
        d.text(50,y+37,title,size=25,weight=650)
        d.text(50,y+83,state,size=23)
        d.text(50,y+129,detail,size=22,color=MUTED)
    for y in (262,462,662):d.arrow([(280,y+11),(280,y+39)],color='teal')
    d.text(280,915,'在线 clear，不会自动改写旧检查点 C31',size=23,weight=600,anchor='middle')
    d.rule(952)
    d.text(280,991,'C31 仍保留时，它的文件依赖仍需保护。',size=21,anchor='middle')
    d.text(280,1026,'箭头：教学先后；不是实际调用追踪。',size=21,color=MUTED,anchor='middle')
    d.text(280,1056,'时间单位：毫秒；新输出为 3，不是 31。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_leader_unknown_commit():
    d = Drawing('etcd-leader-unknown-commit', 1044, 'A 已回成功，B 还不知道提交', '固定投票成员 A、B、C · 共同前缀到 10 / 任期 5')
    members=[
        (112,'A：已回成功，随后停止','日志末尾：11 / 任期 5','已知提交 11 · 已应用 11','键 /workers = 3',PEACH),
        (420,'B：已经保存 11，尚未获知提交','日志末尾：11 / 任期 5','已知提交 10 · 已应用 10','键 /workers = 2',PEACH),
        (676,'C：尚未收到 11','日志末尾：10 / 任期 5','已知提交 10 · 已应用 10','键 /workers = 2',WHITE),
    ]
    for y,title,log,progress,state,fill in members:
        d.rect(32,y,496,210,fill)
        d.text(50,y+39,title,size=24,weight=650)
        d.text(50,y+93,log,size=24)
        d.text(50,y+144,progress,size=23)
        d.text(50,y+187,state,size=23,weight=600)
    d.arrow([(124,334),(124,405)],color='rust',dash=True)
    d.text(159,376,'A → B：提交通知未送达',size=23,color=RUST)
    d.text(280,941,'三个框：同一故障边界上的成员状态',size=23,weight=600,anchor='middle')
    d.rule(978)
    d.text(280,1018,'11 是 Put；箭头是选定消息，不是运行追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_leader_noop_prefix():
    d = Drawing('etcd-leader-noop-prefix', 1172, '空条目提交，旧前缀一起确定', '任期 6 · 多数为 2 票 · 无其他提议与租约操作')
    stages=[
        (112,'① B 成为任期 6 的领导者','保留旧条目：11 / 任期 5 / Put','B 已知提交仍为 10，键仍为 2',WHITE),
        (350,'② B 追加空条目 N','N：12 / 任期 6 / 业务载荷为空','它占日志位置，仍需保存与复制',WHITE),
        (588,'③ C 补齐 11、12，确认复制','B、C 两票覆盖 12；12 属于当前任期','B 的提交位置：10 → 12',GREEN),
        (826,'④ 按提交前缀依次应用','先执行 11：键变 3；再处理 N','C 得知提交后也应用；两者均到 12',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,172,fill)
        d.text(50,y+39,title,size=25,weight=650)
        d.text(50,y+96,state,size=22)
        d.text(50,y+148,detail,size=22,color=MUTED)
    for y in (284,522,760):d.arrow([(280,y+13),(280,y+50)],color='teal')
    d.text(280,1052,'终点：B、C 的 /workers = 3；A 仍停止',size=23,weight=600,anchor='middle')
    d.rule(1088)
    d.text(280,1127,'箭头：教学先后；省略实际探测、重传细节。',size=20,anchor='middle')
    d.text(280,1157,'空的是载荷；Raft 索引不等于键值 revision。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_readindex_two_gaps():
    d = Drawing('etcd-readindex-two-gaps', 1140, '写入已成功，两种读取缺口', '三个固定投票成员 · 多数为 2 · 键 /workers')
    for y,title,log,progress,state,fill in [
        (112,'C：新领导者 / 任期 7','日志到 14：13 空条目、14 Put','已知提交 14 · 已应用 14','值 = 4；Put 已回复成功',GREEN),
        (420,'A：跟随者 / 任期 7 / R2 到达','日志到 14：13 空条目、14 Put','已知提交 14 · 已应用 12','值 = 3；本地应用尚未追上',PEACH),
        (780,'B：旧领导者 / 任期 6 / R1 到达','日志仍只到 12','已知提交 12 · 已应用 12','值 = 3；尚未处理失效检测',PEACH),
    ]:
        d.rect(32,y,496,210,fill)
        d.text(50,y+39,title,size=23,weight=650)
        d.text(50,y+92,log,size=23)
        d.text(50,y+143,progress,size=23)
        d.text(50,y+187,state,size=23,weight=600)
    d.arrow([(100,334),(100,406)],color='teal')
    d.arrow([(126,406),(126,334)],color='teal')
    d.text(158,375,'C ↔ A：仍可通信',size=24,color=TEAL)
    d.rule(697)
    d.text(280,741,'网络隔离：B 不能联系 A、C',size=24,color=RUST,anchor='middle')
    d.text(280,1040,'R1、R2 均在 Put 成功回复后发起',size=23,weight=600,anchor='middle')
    d.rule(1072)
    d.text(280,1107,'同一边界的状态；箭头为通信关系。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_readindex_apply_gate():
    d = Drawing('etcd-readindex-apply-gate', 1512, '多数确认后，还要等本地应用', 'R2 到跟随者 A · r 为读取下界 · a 为应用索引')
    stages=[
        (112,'① A → C：ReadIndex(q)','A 的 a = 12，键仍为 3','q 关联本轮请求；C 是任期 7 领导者',WHITE),
        (340,'② C → A：携带 q 的心跳','当前任期已有提交；记录 r = 14','C 也向 B 广播，但 B 的回应不可达',WHITE),
        (568,'③ A → C：回应同一个 q','A 的确认 + C 自身 = 2 票','回应心跳，不代表 A 已应用到 14',GREEN),
        (796,'④ C → A：ReadIndexResp','匹配 q；读取下界 r = 14','a = 12 < 14：仍不能执行 Range',PEACH),
        (1024,'⑤ A：应用 13，再应用 14','13 空条目；14 Put workers=4','a = 14；键变为 4；满足 a >= r',GREEN),
        (1252,'⑥ A：本地 Range → 返回 4','不为本次读取追加日志 15','R1 在 B 上得不到多数，不能返回 3',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,166,fill)
        d.text(50,y+38,title,size=24,weight=650)
        d.text(50,y+92,state,size=23)
        d.text(50,y+141,detail,size=21,color=MUTED)
    for y in (278,506,734,962,1190):d.arrow([(280,y+12),(280,y+47)],color='teal')
    d.rule(1450)
    d.text(280,1488,'箭头：选定教学先后；不是实际消息追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_txn_lost_update():
    d = Drawing('etcd-txn-lost-update', 1080, '每次读写都正确，仍会丢更新', '无条件方案 · m：键修改修订 · R：全局修订')
    stages=[
        (112,'① 共同起点：/workers = 4','m = 21，R = 21','业务意图：P 增加 1；Q 增加 2',WHITE),
        (340,'② P、Q 各自 Get，再计算','两者都读到值 4、m = 21','P 准备 5；Q 准备 6；尚未写入',WHITE),
        (568,'③ P 无条件 Put 5，成功','值 = 5，m = 22，R = 22','P 的增加 1 已经生效',GREEN),
        (796,'④ Q 无条件 Put 6，成功','值 = 6，m = 23，R = 23','Q 仍用旧计算；应累计到 7 的意图丢失',PEACH),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,166,fill)
        d.text(50,y+38,title,size=24,weight=650)
        d.text(50,y+92,state,size=24)
        d.text(50,y+141,detail,size=21,color=MUTED)
    for y in (278,506,734):d.arrow([(280,y+12),(280,y+47)],color='teal')
    d.rule(1000)
    d.text(280,1034,'箭头为教学先后，不是实际运行追踪。',size=21,color=MUTED,anchor='middle')
    d.text(280,1064,'两幅图从同一起点分别推演两种方案。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_txn_conditional_retry():
    d = Drawing('etcd-txn-conditional-retry', 1320, '比较与分支一起接受，失败重算', '条件事务方案 · m：键修改修订 · R：全局修订')
    stages=[
        (112,'① 同一起点：值 4、m = 21','P 准备 5；Q 准备 6；R = 21','两者都要求 m = 21 才执行 Put',WHITE),
        (340,'② P 的事务：比较 + Then','21 = 21 → Put 5 → Succeeded=true','值 = 5，m = 22，R = 22',GREEN),
        (568,'③ Q 的事务：比较 + Else','22 ≠ 21 → Get → Succeeded=false','返回值 5、m = 22；R 仍为 22',PEACH),
        (796,'④ Q：保留意图，重新计算','仍需增加 2：5 + 2 = 7','新请求：要求 m = 22 才 Put 7',WHITE),
        (1024,'⑤ Q 新事务：比较 + Then','22 = 22 → Put 7 → Succeeded=true','终点：值 = 7，m = 23，R = 23',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,166,fill)
        d.text(50,y+38,title,size=24,weight=650)
        d.text(50,y+92,state,size=22)
        d.text(50,y+141,detail,size=22,color=MUTED)
    for y in (278,506,734,962):d.arrow([(280,y+12),(280,y+47)],color='teal')
    d.rule(1232)
    d.text(280,1268,'比较与分支之间，不插入其他状态修改。',size=22,weight=600,anchor='middle')
    d.text(280,1301,'箭头：应用与客户端重算的选定教学先后。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_watch_snapshot_handoff():
    d = Drawing('etcd-watch-snapshot-handoff', 1320, '快照到 23，变化从 24 接上', '同一前缀 /cfg/ · c：缓存已完整应用的边界')
    stages=[
        (112,'① 完整 Range：响应 R = 23','workers = 7，mode = blue','整体安装缓存：c = 23',WHITE),
        (340,'② 连接间隙中，两笔修改已完成','24：workers=8；25：两个键的事务','25 的结果：workers=9，mode=green',PEACH),
        (568,'③ Watch：start_revision = 24','当前已到 25；所需事件历史仍在','创建成功时，缓存仍为 7、blue，c=23',WHITE),
        (796,'④ 补齐并应用修订 24','workers = 8，mode = blue','应用完成，c = 24',GREEN),
        (1024,'⑤ 完整应用修订 25 的两个事件','workers = 9，mode = green','本地整体发布完成，c = 25',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,166,fill)
        d.text(50,y+38,title,size=24,weight=650)
        d.text(50,y+92,state,size=22)
        d.text(50,y+141,detail,size=21,color=MUTED)
    for y in (278,506,734,962):d.arrow([(280,y+12),(280,y+47)],color='teal')
    d.rule(1232)
    d.text(280,1268,'历史保留，让连接间隙仍可补齐。',size=21,weight=600,anchor='middle')
    d.text(280,1301,'箭头：选定事件与应用先后；不是运行追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_watch_compaction_rebuild():
    d = Drawing('etcd-watch-compaction-rebuild', 1320, '历史接不上，就重建完整状态', '同一前缀 /cfg/ · 压缩边界 30 · 旧应用边界 25')
    stages=[
        (112,'① 旧缓存断线：c = 25','workers = 9，mode = green','此后服务端继续更新，缓存停止推进',WHITE),
        (340,'② 服务端到 40；压缩到 30','从 26 重接：历史已不可用，监听取消','不能把缺失 26—30 当作没有修改',PEACH),
        (568,'③ 旧缓存标为不可确认最新','不能只把起点改成 31','重新完整 Range /cfg/，准备替换',PEACH),
        (796,'④ 新 Range：响应 R = 40','workers = 12，mode = green','完整结果准备好；旧项不可盲目保留',WHITE),
        (1024,'⑤ 整体替换缓存，c = 40','workers = 12，mode = green','从 41 监听；历史失效时再次重建',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,166,fill)
        d.text(50,y+38,title,size=24,weight=650)
        d.text(50,y+92,state,size=22)
        d.text(50,y+141,detail,size=21,color=MUTED)
    for y in (278,506,734,962):d.arrow([(280,y+12),(280,y+47)],color='teal')
    d.rule(1232)
    d.text(280,1268,'重建当前状态，不会恢复每个历史动作。',size=22,weight=600,anchor='middle')
    d.text(280,1301,'箭头：教学恢复先后；具体值为教学设定。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_mutex_predecessor_chain():
    d = Drawing('etcd-mutex-predecessor-chain', 1040, '排好创建次序，只监听最近前驱', '锁前缀 /locks/job/ · 三个独立 Session 与租约')
    for y,title,state,detail,fill in [
        (112,'P：kP，CreateRevision = 41','绑定 P 的 Session 租约','最早的存活登记；P 已持锁',GREEN),
        (390,'Q：kQ，CreateRevision = 42','绑定 Q 的 Session 租约','存在更早登记；Q 等待 kP',WHITE),
        (668,'R：kR，CreateRevision = 43','绑定 R 的 Session 租约','存在更早登记；R 等待 kQ',WHITE),
    ]:
        d.rect(32,y,496,166,fill)
        d.text(50,y+38,title,size=24,weight=650)
        d.text(50,y+92,state,size=23)
        d.text(50,y+141,detail,size=22,color=MUTED)
    for low,high,label in [(390,278,'Q → kP：等待其 Delete'),(668,556,'R → kQ：等待其 Delete')]:
        d.arrow([(100,low-13),(100,high+15)],color='teal')
        d.text(145,(low+high)/2+8,label,size=23,color=TEAL)
    d.text(280,898,'41 < 42 < 43：按创建修订，不按键名',size=22,weight=600,anchor='middle')
    d.rule(936)
    d.text(280,974,'箭头：等待者 → 被监听的最近前驱。',size=21,anchor='middle')
    d.text(280,1010,'kP、kQ、kR 是键的教学别名；不是运行追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_mutex_predecessor_recheck():
    d = Drawing('etcd-mutex-predecessor-recheck', 1320, '前驱删除后，先复查再取得锁', 'P@41 持锁 · Q@42 等待 · R@43 等待')
    stages=[
        (112,'① Q 租约到期：44 删除 kQ','R 收到前驱 kQ 的 Delete','P 的 kP@41 仍存在；R 不能获锁',PEACH),
        (340,'② R 再查：响应修订 44','最近前驱变成 kP@41','查询范围：CreateRevision <= 42',WHITE),
        (568,'③ Watch 尚未建立，P 已解锁','45 删除 kP；R 随后从 44 监听 kP','历史尚在，仍能收到删除 45',WHITE),
        (796,'④ R 再查：更早登记已为空','只剩自己的 kR@43；尚需检查自己','没有前驱，不代表自己的登记仍有效',WHITE),
        (1024,'⑤ 确认 kR 仍存在，Lock 成功','R 的租约有效，创建修订仍为 43','R 开始受协调任务；不含外部资源保证',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,166,fill)
        d.text(50,y+38,title,size=24,weight=650)
        d.text(50,y+92,state,size=22)
        d.text(50,y+141,detail,size=21,color=MUTED)
    for y in (278,506,734,962):d.arrow([(280,y+12),(280,y+47)],color='teal')
    d.rule(1232)
    d.text(280,1268,'删除通知触发复查；队列条件决定资格。',size=22,weight=600,anchor='middle')
    d.text(280,1301,'箭头：选定教学先后；未运行集群。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_receipt_atomic_effect():
    d = Drawing('etcd-receipt-atomic-effect', 1056, '把修改与完成凭据放进同一事务', 'A7：/workers 增加 2 · 凭据键 /ops/A7')
    d.rect(32,112,496,166,WHITE)
    d.text(50,150,'① 读取起点：全局修订 45',size=24,weight=650)
    d.text(50,204,'/workers = 7，mod_revision = 23',size=23)
    d.text(50,253,'/ops/A7 不存在；候选结果 = 9',size=22,color=MUTED)
    d.rect(32,350,496,166,WHITE)
    d.text(50,388,'② 同时检查两个接受条件',size=24,weight=650)
    d.text(50,442,'A7 凭据的 CreateRevision = 0',size=23)
    d.text(50,491,'workers 的 ModRevision = 23',size=23)
    d.rect(32,588,496,300,GREEN)
    d.text(50,628,'③ 同一事务：修订 46 生效',size=24,weight=650)
    d.text(50,685,'/workers = 9；修改修订 46',size=23,weight=600)
    d.text(50,739,'A7 凭据：target = /workers',size=23)
    d.text(50,787,'delta = 2，result = 9',size=23,weight=600)
    d.text(50,856,'凭据创建修订 46；与修改一起发布',size=22,color=MUTED)
    for y in (278,516):d.arrow([(280,y+12),(280,y+57)],color='teal')
    d.text(280,940,'两键一起生效；发送回复是另一件事。',size=22,weight=600,anchor='middle')
    d.rule(978)
    d.text(280,1016,'箭头：教学状态变化；没有执行故障实验。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_receipt_lost_reply():
    d = Drawing('etcd-receipt-lost-reply', 1320, '回复丢了，仍返回原操作的结果', '固定业务编号 A7 · 另一笔操作使用不同编号 A8')
    stages=[
        (112,'① A7：请求增加 2','起点 workers = 7；候选结果 = 9','同一逻辑操作的重试始终使用 A7',WHITE),
        (340,'② 修订 46：效果与凭据已生效','workers = 9；A7 的 result = 9','成功回复丢失；客户端只看到超时',PEACH),
        (568,'③ A8：另一笔增加 1 完成','修订 47：workers = 10','A7 凭据仍为 9；A8 另记结果 10',WHITE),
        (796,'④ 重试 A7：读取并核对凭据','目标、增量匹配；原结果 = 9','不能按当前值 10 再增加 2',GREEN),
        (1024,'⑤ 返回 A7 的结果 9','当前 workers 仍为 10；全局仍为 47','纯查询没有新增修订 48',GREEN),
    ]
    for y,title,state,detail,fill in stages:
        d.rect(32,y,496,166,fill)
        d.text(50,y+38,title,size=24,weight=650)
        d.text(50,y+92,state,size=23)
        d.text(50,y+141,detail,size=21,color=MUTED)
    for y in (278,506,734,962):d.arrow([(280,y+12),(280,y+47)],color='teal')
    d.rule(1232)
    d.text(280,1268,'原操作结果，与当前状态是两种回答。',size=22,weight=600,anchor='middle')
    d.text(280,1301,'箭头：选定教学先后；不是网络追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_fence_stale_publisher():
    d = Drawing('etcd-fence-stale-publisher', 1320, '旧进程恢复，下一行仍然会执行', '教学反例 · 向下为先后 · 外部存储没有资格校验')
    rows = [
        (112, '① P 已获锁，准备发布 vP', 'kP@41；写前检查通过后暂停', '外部报告指针仍为 v0', WHITE),
        (340, '② 租约失效，队列可以推进', '修订 45：kP 被删除', 'P 的进程与在途请求不会被撤销', PEACH),
        (568, '③ Q 用新的登记取得锁', 'kQ@46；Lock 已返回成功', 'Q 准备发布新报告 vQ', WHITE),
        (796, '④ Q 的发布先到达外部存储', '不校验资格：pointer = vQ', 'etcd 锁与这次写入没有共同事务', GREEN),
        (1024, '⑤ P 恢复，旧发布随后到达', '不校验资格：pointer = vP', '旧结果覆盖了 Q 已发布的新结果', PEACH),
    ]
    for i, (y, title, state, detail, fill) in enumerate(rows):
        d.rect(32, y, 496, 166, fill)
        d.text(50, y+38, title, size=24, weight=600)
        d.text(50, y+92, state, size=22)
        d.text(50, y+141, detail, size=21, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+178), (280, rows[i+1][0]-15)], color='rust')
    d.rule(1232)
    d.text(280,1268,'租约清理登记，不会停止远端执行。',size=22,anchor='middle')
    d.text(280,1301,'41、45、46 是键值修订，不是时间。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_fence_receiver_frontier():
    d = Drawing('etcd-fence-receiver-frontier', 1320, '新资格生效后，接收端挡住旧写入', '教学协议 · 向下为先后 · H 属于外部报告存储')
    rows = [
        (112, '① P 已发布 v0，又准备了 vP', '外部存储：(H=41, pointer=v0)', 'P 在持锁期间暂停，旧发布尚未到达', WHITE),
        (340, '② 删除 kP；Q 以 kQ@46 获锁', '外部存储仍是 (41, v0)', 'etcd 的交接还没有推进外部 H', PEACH),
        (568, '③ Q 携 t=46 发布 vQ', '46 ≥ 41：原子保存 (46, vQ)', '比较、H 与指针写入不可分开', GREEN),
        (796, '④ P 的旧请求携 t=41 到达', '41 < 46：拒绝，不修改状态', '不能用过期工作覆盖已接受的新资格', PEACH),
        (1024, '⑤ 本轮发布结束', '外部存储仍是 (46, vQ)', 'P 放弃旧工作；不会擅自改用 t=46', GREEN),
    ]
    for i, (y, title, state, detail, fill) in enumerate(rows):
        d.rect(32, y, 496, 166, fill)
        d.text(50, y+38, title, size=24, weight=600)
        d.text(50, y+92, state, size=22)
        d.text(50, y+141, detail, size=21, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+178), (280, rows[i+1][0]-15)], color='teal')
    d.rule(1232)
    d.text(280,1268,'不变量：接收端已接受的资格不倒退。',size=22,anchor='middle')
    d.text(280,1301,'H=46 前仍有空隙；相同令牌不自动去重。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_learner_voter_gap():
    d = Drawing('etcd-learner-voter-gap', 904, 'D 尚未启动，多数已经变成三台', '教学模型 · 箭头指向下一状态')
    rows = [
        ('A、B、C 正常运行', '三名投票成员，多数需两台', '共同应用到 100，workers = 2', WHITE),
        ('索引 101 的加入记录生效', '投票成员增为 A、B、C、D', '多数需三台，D 尚未启动', PEACH),
        ('C 在配置生效后断线', 'A、B 仍可通信', '可提供确认的投票成员只剩两台', PEACH),
        ('索引 102 的写入等待提交', '两份确认低于三份门槛', '已应用的 workers 仍为 2', PEACH),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='rust')
    d.rule(812)
    d.text(280,849,'C 断线只减少可用确认。',size=22,anchor='middle')
    d.text(280,882,'配置保留四名投票成员。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_learner_promotion():
    d = Drawing('etcd-learner-promotion', 1256, 'D 先复制日志，再成为投票成员', '教学模型 · 箭头指向下一状态')
    rows = [
        ('加入 D 作为学习者', '应用 101，投票成员 A、B、C', 'D 开始复制，多数仍需两台', WHITE),
        ('C 断线，A 和 B 保存 102', '两份确认满足旧配置', 'A 应用后 workers 从 2 变为 3', GREEN),
        ('D 到 60 时申请晋升', '60 ÷ 102 < 0.9，检查未通过', 'D 保持学习者身份并继续复制', PEACH),
        ('C 恢复，C 和 D 都到 102', '管理员再次提出晋升', '这时多数仍需两台', WHITE),
        ('旧配置提交 103，随后应用', 'D 成为投票成员', 'A、B、C、D 投票，多数需三台', GREEN),
        ('A、B、D 保存 104', '三份确认满足新配置', 'A 应用后 workers 从 3 变为 4', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(1164)
    d.text(280,1201,'进度达标后仍须提交并应用晋升。',size=22,anchor='middle')
    d.text(280,1234,'图中数字是 Raft 日志索引。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_snapshot_log_boundary():
    d = Drawing('etcd-snapshot-log-boundary', 904, 'D 需要补 61，A 的条目从 181 起', '教学模型 · 箭头指向下一步')
    rows = [
        ('D 已应用到索引 60', '正常续传需要从 61 开始', '追加消息要带前驱 60 的任期', WHITE),
        ('A 已应用到索引 200', '压缩后完整条目从 181 开始', '180 只保留索引与任期', GREEN),
        ('A 尝试构造发给 D 的追加', '前驱 60 的任期已取不到', '直接发 181 也接不上 D 的前缀', PEACH),
        ('A 转向快照复制', '交付索引 200 所代表的状态', '让 D 从新的共同位置继续', WHITE),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='rust')
    d.rule(812)
    d.text(280,849,'匹配到 180 的副本仍可从 181 追赶。',size=21,anchor='middle')
    d.text(280,882,'图中数字是 Raft 日志索引。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_snapshot_tail_replay():
    d = Drawing('etcd-snapshot-tail-replay', 1080, 'D 从快照的下一条日志继续', '教学模型 · 箭头指向下一状态')
    rows = [
        ('A 捕获索引 200、任期 7 的状态', 'workers=4，quota=8，mode=blue', '快照附带成员配置，D 仍是学习者', WHITE),
        ('快照传输期间，A、B 提交新写入', '201 设 workers=5', '202 设 mode=green', WHITE),
        ('D 安装快照，应用位置到 200', 'workers=4，quota=8，mode=blue', '日志匹配从边界 (200, 7) 接续', GREEN),
        ('D 接收并应用索引 201', 'workers=5，quota=8，mode=blue', '按共同前缀继续执行已提交条目', GREEN),
        ('D 应用索引 202', 'workers=5，quota=8，mode=green', 'D 达到例子指定的应用位置', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(988)
    d.text(280,1025,'快照覆盖到 200，增量从 201 开始。',size=21,anchor='middle')
    d.text(280,1058,'接收日志与应用到数据库有各自的进度。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_pipeline_match_next():
    d = Drawing('etcd-pipeline-match-next', 1080, '先发下一批，确认位置等回复', '教学模型 · A 记录 B 的进度 · 向下为先后')
    rows = [
        ('B 已确认匹配到 202', 'Match=202，Next=203', '在途 0 / 2 批，A 有 203 至 206', WHITE),
        ('A 发出 203、204', 'Match=202，Next=205', '在途 1 / 2 批，记录批末 204', WHITE),
        ('A 接着发出 205、206', 'Match=202，Next=207', '在途 2 / 2 批，批末为 204、206', PEACH),
        ('A 收到 B 对 206 的确认', 'Match=206，Next=207', 'B 保存两批，A 一起释放额度', GREEN),
        ('A 和 B 达到当前任期的多数', 'A 提交并应用到 206', 'workers=7，quota=9，mode=drain', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(988)
    d.text(280,1025,'计算可提交前缀时使用 Match。',size=21,anchor='middle')
    d.text(280,1058,'A 未收到 204 的回复也能继续。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_pipeline_full_window():
    d = Drawing('etcd-pipeline-full-window', 1256, '窗口满了，空追加仍能探测', '教学模型 · A 记录 B 的进度 · 向下为先后')
    rows = [
        ('两批都丢失，B 仍在 202', 'Match=202，Next=207', 'A 的在途记录仍占满两格', PEACH),
        ('A 收到 B 的心跳回应', '允许尝试一次追加', 'Match 仍是 202，窗口仍满', WHITE),
        ('A 发送以前驱 206 开头的空追加', 'B 找不到匹配的 206，拒绝', '空追加无需登记新的数据批次', PEACH),
        ('A 回到探测状态', 'Match=202，Next=203', '清空旧记录，重发 203、204', WHITE),
        ('B 确认 204，A 恢复正常复制', 'Match=204，Next=205', 'A 接着发送 205、206', GREEN),
        ('B 再确认到 206', 'Match=206，Next=207', 'A 和 B 足以提交到 206', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=23, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(1164)
    d.text(280,1201,'空追加询问 B 能否匹配发送末尾。',size=21,anchor='middle')
    d.text(280,1234,'拒绝使 A 从已确认的前缀重新探测。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_transfer_catchup():
    d = Drawing('etcd-transfer-catchup', 904, 'A 把追赶的终点定在 208', '教学模型 · A 在任期 7 · 向下为先后')
    rows = [
        ('A、B 日志到 208，C 到 206', 'A 已提交并应用到 208', '数据库中 workers=8', WHITE),
        ('A 登记目标 C，拒绝新提案', 'A 的日志末尾停在 208', 'A 仍在任，继续向 C 复制', PEACH),
        ('C 保存 207、208 并确认', 'A 将 C 的 Match 推到 208', '确认的是日志匹配位置', GREEN),
        ('A 向 C 发送 MsgTimeoutNow', 'Match 与日志末尾均为 208', '通知 C 立即发起选举', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(812)
    d.text(280,849,'收到 C 的确认后才发出选举通知。',size=21,anchor='middle')
    d.text(280,882,'206 至 208 是 Raft 日志索引。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_transfer_election():
    d = Drawing('etcd-transfer-election', 1080, 'C 以多数票接手，再处理写入', '教学模型 · 任期 7 → 8 · 向下为先后')
    rows = [
        ('C 收到 MsgTimeoutNow', '立即发起任期 8 的正式选举', '候选日志末尾为任期 7、索引 208', WHITE),
        ('B 检查日志，投给 C', 'C 加上自己的票，获得 2 / 3', 'C 成为任期 8 的领导者', GREEN),
        ('etcd 观察到 C 已接班', 'MoveLeader 可以返回', '返回条件是已观察到领导者 C', GREEN),
        ('C 和 B 提交空日志 209', '209 属于任期 8', '此后 A 可以下线维护', WHITE),
        ('C 和 B 提交写入 210', 'C 应用后，workers=9', '客户端收到写入成功', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(988)
    d.text(280,1025,'图中取交班返回先于 209 提交的时序。',size=21,anchor='middle')
    d.text(280,1058,'领导者观察与日志提交各有判定条件。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_prevote_rejoin():
    d = Drawing('etcd-prevote-rejoin', 904, 'C 归队时带回了更高任期', '教学模型 · 关闭预投票 · 向下为先后')
    rows = [
        ('C 与 A、B 双向失联', 'A 与 B 在任期 7 提交 209', 'C 的日志还停在 208', WHITE),
        ('C 连续三次超时并正式参选', '实际任期 7 → 8 → 9 → 10', '每轮只有 C 的 1 票', PEACH),
        ('网络恢复，C 收到 A 的心跳', '心跳任期 7 小于 C 的 10', 'C 用任期 10 回送 MsgAppResp', PEACH),
        ('A 收到更高任期的响应', 'A 从领导者退为跟随者', '新写入要等下一次选举', WHITE),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='rust')
    d.rule(812)
    d.text(280,849,'C 没有当选，A 仍须处理真实的高任期。',size=21,anchor='middle')
    d.text(280,882,'208、209 是 Raft 日志索引。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_prevote_two_rounds():
    d = Drawing('etcd-prevote-two-rounds', 1080, '先拿到预票，再推进实际任期', '教学模型 · 开启预投票 · 向下为先后')
    rows = [
        ('C 隔离，三次超时', '每轮都发任期 8 的 MsgPreVote', '实际任期仍为 7，只有 1 张预票', WHITE),
        ('C 归队，收到 A 的任期 7 心跳', '恢复跟随状态，随后补上 209', 'A 继续在任期 7 领导', GREEN),
        ('A 停止，B 发起预投票', 'B 与 C 日志均到 209', 'C 同意任期 8，双方实际仍为 7', WHITE),
        ('B 得到 2 张预票，正式参选', 'B 的实际任期改为 8', 'B 自投并向 C 请求正式票', PEACH),
        ('C 采用任期 8，正式投给 B', 'B 以 2 张正式票当选', 'B 追加任期 8 的空条目 210', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(988)
    d.text(280,1025,'多数预票启动竞选，多数正式票决定当选。',size=21,anchor='middle')
    d.text(280,1058,'正式选举后，B 才能作为领导者追加日志。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_quorum_activity_window():
    d = Drawing('etcd-quorum-activity-window', 1080, '活跃标记每个检查窗口重新收集', '教学模型 · 相邻检查间隔 1 秒 · 向下为先后')
    rows = [
        ('t=0，成功检查刚结束', 'A 活跃，B 与 C 标记清零', 'A 仍是任期 7 的领导者', WHITE),
        ('t=0.2 秒，B 确认日志 210', 'A、B 活跃，C 无回应', 'A 提交并应用 workers=10', GREEN),
        ('t=0.3 秒，A 与 B、C 隔离', 'A 不再收到任何远端回应', 'B 的真标记留在本轮窗口', PEACH),
        ('t=1 秒，检查通过', 'A、B 两名活跃，达到 2 / 3', '随后将 B、C 的标记清零', WHITE),
        ('t=2 秒，检查失败', '只有 A 活跃，只有 1 / 3', 'A 退为跟随者，任期仍为 7', PEACH),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(988)
    d.text(280,1025,'1 秒处用过的回应，2 秒处不能再算。',size=21,anchor='middle')
    d.text(280,1058,'时间是教学设定，依赖 tick 按时处理。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_quorum_role_and_commit():
    d = Drawing('etcd-quorum-role-and-commit', 904, '两侧角色可以暂时不同步', '教学模型 · 向下为先后 · 数字为日志索引')
    rows = [
        ('t=0.4 秒，A 追加旧 211', '任期 7，设 workers=11', '只有 A 保存，已应用值仍为 10', PEACH),
        ('约 t=1.6 秒，B、C 接手', '任期 8，提交空条目 211', '随后提交 212，workers=12', GREEN),
        ('t=2 秒，A 主动退位', '活跃检查仅有 A 的 1 / 3', 'A 保持任期 7，等待接续', WHITE),
        ('恢复通信，A 接上 B 的历史', '以任期 8 的 211 替换旧后缀', '再应用到 212，workers=12', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(812)
    d.text(280,849,'A 的旧 211 始终没有被提交或应用。',size=21,anchor='middle')
    d.text(280,882,'角色维护与日志提交各有判定条件。',size=21,color=MUTED,anchor='middle')
    d.save()


def etcd_defrag_free_slots():
    d = Drawing('etcd-defrag-free-slots', 1080, '清理旧版本，留下可复用的空槽', '教学模型 · 每份版本占一槽 · 省略树页')
    versions = [
        (40, 'workers=4'), (41, 'workers=5'), (42, 'workers=6'),
        (43, 'workers=7'), (44, 'workers=8'), (45, 'workers=9'),
        (46, 'workers=10'), (47, 'quota=10'), (48, 'mode=green'),
        (49, 'workers=11'), (50, 'quota=11'), (51, 'mode=drain'),
    ]
    d.text(32, 118, '压缩前：总共 12 槽，在用 12 槽', size=23, weight=600)
    for i, (rev, value) in enumerate(versions):
        x = 32 + 170 * (i % 3)
        y = 138 + 79 * (i // 3)
        d.rect(x, y, 156, 67, WHITE)
        d.text(x+12, y+25, f'槽 {i+1} · 修订 {rev}', size=19, color=MUTED)
        d.text(x+12, y+53, value, size=21)
    d.arrow([(280, 463), (280, 495)], color='teal')
    d.text(32, 530, '压缩到 48：总共 12 槽，在用 6 槽', size=23, weight=600)
    for i, (rev, value) in enumerate(versions):
        x = 32 + 170 * (i % 3)
        y = 550 + 79 * (i // 3)
        d.rect(x, y, 156, 67, GREEN if i < 6 else WHITE)
        label = f'槽 {i+1} · 空闲' if i < 6 else f'槽 {i+1} · 修订 {rev}'
        d.text(x+12, y+25, label, size=19, color=MUTED)
        d.text(x+12, y+53, '可以复用' if i < 6 else value, size=21)
    d.rect(32, 888, 496, 92, PEACH)
    d.text(50, 922, '接着写修订 52：workers=12', size=23, weight=600)
    d.text(50, 958, '可复用槽 1，总共 12 槽，在用 7 槽', size=22)
    d.rule(1000)
    d.text(280, 1035, '空闲槽仍属于旧库所占的空间。', size=22, anchor='middle')
    d.text(280, 1065, '槽位分布只作教学，真实页可能重排。', size=21, color=MUTED, anchor='middle')
    d.save()


def etcd_defrag_compact_copy():
    d = Drawing('etcd-defrag-compact-copy', 1060, '把留下的七份版本写进新库', '教学模型 · 箭头表示复制同一份版本')
    d.text(32, 122, '旧库 · 12 槽', size=24, weight=600)
    d.text(342, 122, '新库 · 7 槽', size=24, weight=600)
    kept = [
        (7, 46, 'workers=10'),
        (8, 47, 'quota=10'),
        (9, 48, 'mode=green'),
        (10, 49, 'workers=11'),
        (11, 50, 'quota=11'),
        (12, 51, 'mode=drain'),
        (1, 52, 'workers=12'),
    ]
    for i, (old_slot, rev, value) in enumerate(kept):
        y = 143 + 82 * i
        d.rect(32, y, 176, 67, WHITE)
        d.rect(342, y, 186, 67, GREEN)
        d.text(44, y+25, f'槽 {old_slot} · 修订 {rev}', size=20, color=MUTED)
        d.text(44, y+53, value, size=22)
        d.text(354, y+25, f'槽 {i+1} · 修订 {rev}', size=20, color=MUTED)
        d.text(354, y+53, value, size=22)
        d.arrow([(219, y+34), (329, y+34)], color='teal')
    d.rect(32, 748, 496, 94, WHITE)
    d.text(50, 782, '查询修订 49，整理前后相同', size=23, weight=600)
    d.text(50, 819, 'workers=11，quota=10，mode=green', size=21)
    d.rect(32, 862, 496, 94, GREEN)
    d.text(50, 896, '当前修订 52，整理前后相同', size=23, weight=600)
    d.text(50, 933, 'workers=12，quota=11，mode=drain', size=21)
    d.rule(980)
    d.text(280, 1015, '复制完成，再替换文件并重新打开。', size=22, anchor='middle')
    d.text(280, 1045, '重建期间旧库与临时新库同时占空间。', size=21, color=MUTED, anchor='middle')
    d.save()


def etcd_cindex_shared_commit():
    d = Drawing('etcd-cindex-shared-commit', 904, '修改与进度进入同一后端事务', '教学模型 · 普通 v3 Put · 向下为先后')
    rows = [
        ('后端最初已落盘到 c=500', 'workers=12，KV revision=52', 'Raft 日志索引与键值修订分开计数', WHITE),
        ('日志 501 已提交并保存于 WAL', '任期 9，Put workers=13', '后端仍可以停在旧的批次边界', WHITE),
        ('应用 Put，提交前并入进度', '新值为 13，KV revision=53', '同一事务写入 c=501、任期 9', PEACH),
        ('提交这一份后端事务', 'workers=13，KV revision=53', '数据与 c=501 一起成为恢复依据', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(812)
    d.text(280,849,'c 是后端承接到的 Raft 日志索引。',size=21,anchor='middle')
    d.text(280,882,'内存中已执行与后端批次已落盘有各自时刻。',size=20,color=MUTED,anchor='middle')
    d.save()


def etcd_cindex_replay_two_cases():
    d = Drawing('etcd-cindex-replay-two-cases', 1000, '恢复后，用落盘的进度决定重放', '教学模型 · 两侧 WAL 都仍保存日志 501')
    d.text(32, 125, '后端提交前崩溃', size=23, weight=600)
    d.text(292, 125, '后端提交后崩溃', size=23, weight=600)
    rows = [
        (156, '恢复出旧后端', ['c=500', 'workers=12', 'KV revision=52'],
              '恢复出新后端', ['c=501', 'workers=13', 'KV revision=53']),
        (368, '处理日志 501', ['501 > 500', '执行这条 Put', 'KV revision 到 53'],
              '处理日志 501', ['501 ≤ 501', '跳过 v3 键值修改', 'KV revision 仍为 53']),
        (580, '数据与进度提交', ['c=501', 'workers=13', 'KV revision=53'],
              '保留已有结果', ['c=501', 'workers=13', 'KV revision=53']),
    ]
    for y, lt, ls, rt, rs in rows:
        for x, title, lines in [(32, lt, ls), (292, rt, rs)]:
            d.rect(x, y, 236, 168, GREEN if y == 580 else WHITE)
            d.text(x+16, y+32, title, size=22, weight=600)
            for j, line in enumerate(lines):
                d.text(x+16, y+71+j*34, line, size=21)
        if y < 580:
            d.arrow([(150, y+177), (150, y+200)], color='teal')
            d.arrow([(410, y+177), (410, y+200)], color='teal')
    d.rect(32, 800, 496, 98, PEACH)
    d.text(50, 836, '恢复结束，两侧均为修订 53', size=23, weight=600)
    d.text(50, 875, '同一条日志没有再生成修订 54', size=22)
    d.rule(928)
    d.text(280,965,'判断依据是恢复后的后端及其进度。',size=22,anchor='middle')
    d.save()


def bbolt_meta_cow_roots():
    d = Drawing('bbolt-meta-cow-roots', 1050, '旧根继续可读，新根另行准备', '教学模型 · 实线为页面引用 · 虚线为待发布')
    d.text(32, 119, '当前有效入口选择旧树', size=24, weight=600)
    d.rect(32, 140, 184, 90, WHITE)
    d.text(48, 174, 'M0 · 事务 40', size=23, weight=600)
    d.text(48, 211, '根为页 10', size=22)
    d.rect(296, 140, 232, 90, WHITE)
    d.text(312, 174, '目录根页 10', size=23, weight=600)
    d.text(312, 211, '版本→20，进度→30', size=20)
    d.arrow([(226, 185), (284, 185)], color='ink')
    d.arrow([(412, 238), (412, 255), (150, 255), (150, 273)], color='ink')
    d.arrow([(412, 238), (412, 273)], color='ink')
    d.rect(32, 285, 236, 112, WHITE)
    d.text(48, 319, '版本页 20', size=23, weight=600)
    d.text(48, 354, 'workers=12', size=22)
    d.text(48, 383, 'KV revision=52', size=21)
    d.rect(292, 285, 236, 112, WHITE)
    d.text(308, 319, '进度页 30', size=23, weight=600)
    d.text(308, 354, 'c=500', size=22)
    d.text(308, 383, '任期 9', size=21)
    d.rule(441)
    d.text(32, 487, '新树先准备，M1 随后发布', size=24, weight=600)
    d.rect(32, 510, 184, 90, PEACH, dash=True)
    d.text(48, 544, '待写 M1', size=23, weight=600)
    d.text(48, 581, '事务 41，根 11', size=21)
    d.rect(296, 510, 232, 90, GREEN)
    d.text(312, 544, '新目录根页 11', size=23, weight=600)
    d.text(312, 581, '版本→21，进度→31', size=20)
    d.arrow([(226, 555), (284, 555)], color='rust', dash=True)
    d.arrow([(412, 608), (412, 625), (150, 625), (150, 643)], color='teal')
    d.arrow([(412, 608), (412, 643)], color='teal')
    d.rect(32, 655, 236, 112, GREEN)
    d.text(48, 689, '新版本页 21', size=23, weight=600)
    d.text(48, 724, '新增值 13 的版本', size=22)
    d.text(48, 753, 'KV revision=53', size=21)
    d.rect(292, 655, 236, 112, GREEN)
    d.text(308, 689, '新进度页 31', size=23, weight=600)
    d.text(308, 724, 'c=501', size=22)
    d.text(308, 753, '任期 9', size=21)
    d.rect(32, 815, 496, 96, WHITE)
    d.text(50, 850, 'M0 仍指向旧根 10', size=24, weight=600)
    d.text(50, 888, '旧页 10、20、30 仍解释原来的版本', size=22)
    d.rule(955)
    d.text(280, 993, 'c 是 etcd 的 consistent_index。', size=22, anchor='middle')
    d.text(280, 1025, '页号作教学，省略其他分支与元数据字段。', size=20, color=MUTED, anchor='middle')
    d.save()


def bbolt_meta_sync_order():
    d = Drawing('bbolt-meta-sync-order', 1080, '先同步新树，再同步新入口', '教学模型 · 正常同步配置 · 向下为先后')
    rows = [
        ('提交前，M0 有效且较新', 'M0：事务 40，根 10', 'M1 仍是较早的事务 39', WHITE),
        ('写出新版本的页面', '新页 21、31 与目录根页 11', 'M0 继续保留完整的旧入口', WHITE),
        ('完成第一次同步', '新树的页面已可靠保存', '此刻中断，仍可选择 M0', GREEN),
        ('向 M1 写事务 41、根 11', '通过验证且较新 → 选择 M1', 'M1 未通过验证 → 回退到 M0', PEACH),
        ('完成第二次同步，提交成功', '事务 41 的入口已可靠保存', '新树包含值 13、修订 53、c=501', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + 176 * i
        d.rect(32, y, 496, 134, fill)
        d.text(50, y+34, title, size=24, weight=600)
        d.text(50, y+76, state, size=23)
        d.text(50, y+112, detail, size=22, color=MUTED)
        if i < len(rows)-1:
            d.arrow([(280, y+142), (280, y+164)], color='teal')
    d.rule(988)
    d.text(280,1025,'恢复选择有效元数据页中事务号最大的。',size=21,anchor='middle')
    d.text(280,1058,'新入口引用的页面须在它之前可靠保存。',size=21,color=MUTED,anchor='middle')
    d.save()


def bbolt_reader_snapshot_roots():
    d = Drawing('bbolt-reader-snapshot-roots', 1030, '新读者换根，旧读者保留自己的树', '教学模型 · 箭头为引用 · 两个视图同时存在')
    d.text(32, 120, 'S40：快照只读事务，仍固定事务 40', size=23, weight=600)
    d.card(32, 144, 184, 86, 'S40 的入口', '保存根页号 10', size=23)
    d.card(296, 144, 232, 86, '根页 10', '版本→20，进度→30', PEACH, size=24)
    d.arrow([(224, 187), (284, 187)], color='rust')
    d.arrow([(412, 238), (412, 254), (150, 254), (150, 273)], color='rust')
    d.arrow([(412, 238), (412, 273)], color='rust')
    d.rect(32, 285, 236, 112, PEACH)
    d.text(48, 320, '版本页 20', size=24, weight=600)
    d.text(48, 356, 'workers=12', size=23)
    d.text(48, 385, 'KV revision=52', size=21)
    d.rect(292, 285, 236, 112, PEACH)
    d.text(308, 320, '进度页 30', size=24, weight=600)
    d.text(308, 356, 'c=500', size=23)
    d.text(308, 385, '任期 9', size=21)
    d.text(280, 434, '旧页 10、20、30：待释放，不能重用', size=23, color=RUST, anchor='middle')
    d.rule(469)
    d.text(32, 511, '当前入口：事务 41 已提交', size=24, weight=600)
    d.card(32, 535, 184, 86, '新读者的入口', '采用根页号 11', size=22)
    d.card(296, 535, 232, 86, '根页 11', '版本→21，进度→31', GREEN, size=24)
    d.arrow([(224, 578), (284, 578)], color='teal')
    d.arrow([(412, 629), (412, 645), (150, 645), (150, 664)], color='teal')
    d.arrow([(412, 629), (412, 664)], color='teal')
    d.rect(32, 676, 236, 112, GREEN)
    d.text(48, 711, '版本页 21', size=24, weight=600)
    d.text(48, 747, '新增 workers=13', size=22)
    d.text(48, 776, 'KV revision=53', size=21)
    d.rect(292, 676, 236, 112, GREEN)
    d.text(308, 711, '进度页 31', size=24, weight=600)
    d.text(308, 747, 'c=501', size=23)
    d.text(308, 776, '任期 9', size=21)
    d.rect(32, 829, 496, 90, WHITE)
    d.text(280, 863, '当前树不再引用 ≠ 所有读者都已离开', size=23, weight=600, anchor='middle')
    d.text(280, 899, 'S40 仍可能沿根 10 访问页 20。', size=22, anchor='middle')
    d.rule(952)
    d.text(280, 987, 'c 为 consistent_index；省略其他树分支。', size=21, color=MUTED, anchor='middle')
    d.save()


def bbolt_reader_page_release():
    d = Drawing('bbolt-reader-page-release', 1090, '页 20：退出当前树，还不能复用', '教学模型 · 向下为时间 · 其他读者不阻挡释放')
    rows = [
        ('① S40 固定事务 40', '页 20：workers=12，修订 52', '只读视图仍可能访问它', WHITE),
        ('② 事务 41 改用新页 21', '页 20 → pending（待释放）', '退出当前树；S40 仍未读完', PEACH),
        ('③ 复制返回，关闭 S40', '只读事务 Rollback：结束视图', '撤销这个读者的保留要求', WHITE),
        ('④ 后续写事务检查 pending', '满足读者边界 → 可分配', '实现可能保守延后，非立即回收', GREEN),
        ('⑤ 新写入可以重用页 20', '把这个位置存放为新页面', '复用空间，不等于缩短文件', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + i * 176
        d.rect(32, y, 496, 134, fill)
        d.text(50, y + 34, title, size=24, weight=600)
        d.text(50, y + 76, state, size=23)
        d.text(50, y + 112, detail, size=22, color=MUTED)
        if i < len(rows) - 1:
            d.arrow([(280, y + 142), (280, y + 164)], color='teal')
    d.rule(989)
    d.text(280, 1028, '仍可能读取旧页的快照未结束 → 不能重用', size=22, anchor='middle')
    d.text(280, 1063, '图不表示复制期间原文件的所有字节冻结。', size=20, color=MUTED, anchor='middle')
    d.save()


def etcd_buffer_read_lookup():
    d = Drawing('etcd-buffer-read-lookup', 950, '索引选版本，缓冲补齐新记录', '教学模型 · 箭头为查找顺序 · 点查修订键')
    rows = [
        (112, 100, '① 读取 R53：查询 workers', '固定当前 KV 修订 53', WHITE),
        (250, 100, '② 内存索引选出 (53,0)', '主修订 53，子修订 0', WHITE),
        (388, 116, '③ 先查读取缓冲 Δ53', '命中 (53,0)：workers=13', GREEN),
        (542, 88, '返回 13', '这次点查不必进入 B40', GREEN),
    ]
    for i, (y, h, title, detail, fill) in enumerate(rows):
        d.card(32, y, 496, h, title, detail, fill, size=24)
        if i < len(rows) - 1:
            d.arrow([(280, y + h + 7), (280, rows[i+1][0] - 10)], color='teal')
    d.rule(676)
    d.rect(32, 703, 496, 124, WHITE)
    d.text(50, 739, '同一组合中的基底 B40', size=24, weight=600)
    d.text(50, 777, '含 (52,0)：workers=12', size=23)
    d.text(50, 811, '尚无 (53,0)，无法单独回答 R53', size=22, color=MUTED)
    d.text(280, 875, 'R53 使用：B40 ＋ Δ53', size=24, weight=600, anchor='middle')
    d.text(280, 915, '40 是 bbolt 事务号；53 是 KV 主修订。', size=21, color=MUTED, anchor='middle')
    d.save()


def etcd_buffer_read_handoff():
    d = Drawing('etcd-buffer-read-handoff', 1130, '批次切换时，保住读者自己的组合', '教学时序 · 向下为时间 · 没有后续新写入')
    rows = [
        ('① R53 捕获读取组合', 'B40 ＋ Δ53 的稳定副本', '(53,0) 由 Δ53 提供，值为 13', WHITE),
        ('② 在协调锁内提交事务 41', '当前共享读取状态重置', '打开新基底 B41，已含 (53,0)', GREEN),
        ('③ 已有 R53 继续读取', '仍使用 B40 ＋ 自己的 Δ53', '记录没有消失 → 返回 13', PEACH),
        ('④ 新读取采用新基底 B41', '修订 53 已有后端依据', '缓存可保留同值记录 → 返回 13', GREEN),
        ('⑤ R53 结束，解除旧视图占用', '旧视图的使用者全结束后', '才关闭旧 bbolt 只读事务', WHITE),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + i * 176
        d.rect(32, y, 496, 134, fill)
        d.text(50, y + 34, title, size=24, weight=600)
        d.text(50, y + 76, state, size=23)
        d.text(50, y + 112, detail, size=22, color=MUTED)
        if i < len(rows) - 1:
            d.arrow([(280, y + 142), (280, y + 164)], color='teal')
    d.rule(990)
    d.text(280, 1028, '缓冲副本可以按版本共享，不复制整份数据库。', size=20, anchor='middle')
    d.text(280, 1067, '提交不要求每份缓存副本立即变空。', size=22, color=MUTED, anchor='middle')
    d.text(280, 1105, '要求每位读者的组合始终能解释所需修订。', size=20, color=MUTED, anchor='middle')
    d.save()


def redis_rdb_cow_view():
    d = Drawing('redis-rdb-cow-view', 1030, '同名虚拟页，写入后去向分离', '教学映射 · 每页 4 KiB · 箭头表示两页映射')
    d.text(32, 122, '① fork 后：两边共享物理页', size=24, weight=600)
    d.card(32, 146, 236, 86, '主进程 A、B', 'A→17，B→18', size=24)
    d.card(292, 146, 236, 86, '子进程 A、B', 'A→17，B→18', size=24)
    d.arrow([(150, 240), (150, 257), (205, 257), (205, 274)], color='teal')
    d.arrow([(410, 240), (410, 257), (355, 257), (355, 274)], color='teal')
    d.rect(32, 286, 496, 116, GREEN)
    d.text(50, 320, '共享物理页 17、18', size=24, weight=600)
    d.text(50, 357, '17：workers=12', size=23)
    d.text(50, 389, '18：quota=9', size=23)
    d.rule(441)
    d.text(32, 483, '② MSET 后，SET 又改 workers', size=23, weight=600)
    d.card(32, 507, 236, 86, '主进程 A、B', 'A→27，B→28', PEACH, size=24)
    d.card(292, 507, 236, 86, '子进程 A、B', 'A→17，B→18', GREEN, size=24)
    d.arrow([(150, 601), (150, 630)], color='rust')
    d.arrow([(410, 601), (410, 630)], color='teal')
    d.rect(32, 642, 236, 138, PEACH)
    d.text(48, 678, '主进程私有页', size=24, weight=600)
    d.text(48, 719, '27：workers=13→14', size=20)
    d.text(48, 757, '28：quota=10', size=22)
    d.rect(292, 642, 236, 138, GREEN)
    d.text(308, 678, '子进程旧页', size=24, weight=600)
    d.text(308, 719, '17：workers=12', size=22)
    d.text(308, 757, '18：quota=9', size=22)
    d.text(280, 833, '子进程始终从自己的映射读到 (12,9)', size=23, anchor='middle')
    d.text(280, 875, '父进程在自己的新页上前进到 (14,10)', size=22, anchor='middle')
    d.rule(916)
    d.text(280, 953, '模型只画两页，复制量为 2 × 4 KiB = 8 KiB。', size=20, anchor='middle')
    d.text(280, 992, '假定孩子仍保留旧页；省略其他内存布局。', size=20, color=MUTED, anchor='middle')
    d.save()


def redis_rdb_save_boundary():
    d = Drawing('redis-rdb-save-boundary', 1130, '保存成功，覆盖的仍是开始时的状态', '教学时序 · 向下为时间 · 只用 RDB 恢复')
    rows = [
        ('① fork：固定 (12,9)', '主进程 dirty=5', '回复 Background saving started', WHITE),
        ('② 主进程执行 MSET、SET', '内存 (14,10)；dirty=8', '子进程仍保存 (12,9)', PEACH),
        ('③ 子进程写临时 RDB', 'temp-<pid>.rdb ← (12,9)', '写完后刷新、同步并关闭文件', WHITE),
        ('④ 发布新 RDB，成功退出', 'rename → 同步所在目录', 'dump.rdb 保存 (12,9)', GREEN),
        ('⑤ 主进程确认本次成功', 'dirty：8−5=3', '后台期间的修改仍需后续保存', GREEN),
    ]
    for i, (title, state, detail, fill) in enumerate(rows):
        y = 112 + i * 176
        d.rect(32, y, 496, 134, fill)
        d.text(50, y + 34, title, size=24, weight=600)
        d.text(50, y + 76, state, size=23)
        d.text(50, y + 112, detail, size=22, color=MUTED)
        if i < len(rows) - 1:
            d.arrow([(280, y + 142), (280, y + 164)], color='teal')
    d.rule(990)
    d.text(280, 1028, '只加载本次 RDB → 恢复 (12,9)', size=24, anchor='middle')
    d.text(280, 1067, '在线的 (14,10) 没有自动补入这份文件。', size=21, color=MUTED, anchor='middle')
    d.text(280, 1105, 'dirty 是变更计数，既非页数也非修订号。', size=20, color=MUTED, anchor='middle')
    d.save()


def redis_aof_base_tail():
    d = Drawing('redis-aof-base-tail', 1050, '两条恢复路线，共用同一段后缀', '教学模型 · 向下为加载和重放 · 数值为状态')
    rows = [
        (112, '旧路线：加载 B1', '(workers, quota) = (12,9)', WHITE),
        (264, '重放 I1', 'INCR 两次，SET quota 10 → (14,10)', WHITE),
        (416, '重放 I2', 'INCR 一次，SET quota 11 → (15,11)', GREEN),
        (654, '新路线：直接加载 B2', '(workers, quota) = (14,10)', PEACH),
        (806, '重放同一份 I2', 'INCR 一次，SET quota 11 → (15,11)', GREEN),
    ]
    for i,(y,title,detail,fill) in enumerate(rows):
        d.card(32,y,496,112,title,detail,fill,size=24)
        if i in [0,1,3]: d.arrow([(280,y+120),(280,y+140)],color='teal')
    d.rule(584)
    d.text(280,624,'B2 已吸收 B1 ＋ I1，I2 仍须保留',size=23,weight=600,anchor='middle')
    d.rule(953)
    d.text(280,992,'错接 B2 ＋ I1 ＋ I2 → workers=17',size=22,color=RUST,anchor='middle')
    d.text(280,1026,'基线不等于全部历史；增量不能重复重放。',size=20,color=MUTED,anchor='middle')
    d.save()


def redis_aof_manifest_handoff():
    d = Drawing('redis-aof-manifest-handoff', 1130, '先发布可恢复组合，再清理旧文件', '教学时序 · M0/M1/M2 是清单版本的代称')
    rows = [
        ('① 开始前：M0', '有效组合：B1 ＋ I1', '在线状态 (14,10)', WHITE),
        ('② 创建 I2，先发布 M1', '有效组合：B1 ＋ I1 ＋ I2', '切换追加目标后才 fork', GREEN),
        ('③ 子进程准备 B2', 'B2 保存 (14,10)，尚未发布', 'I2 收下新写入；M1 继续有效', PEACH),
        ('④ 发布 M2', '有效组合：B2 ＋ I2', '两条路线都恢复到 (15,11)', GREEN),
        ('⑤ 清理历史文件', 'B1、I1 可回收；I2 继续写', '删除落后只多占空间，提前会断链', WHITE),
    ]
    for i,(title,state,detail,fill) in enumerate(rows):
        y=112+i*176
        d.rect(32,y,496,134,fill)
        d.text(50,y+34,title,size=24,weight=600)
        d.text(50,y+76,state,size=23)
        d.text(50,y+112,detail,size=22,color=MUTED)
        if i<4:d.arrow([(280,y+142),(280,y+164)],color='teal')
    d.rule(990)
    d.text(280,1028,'B2 已存在，不能替代清单已经发布的证据。',size=21,anchor='middle')
    d.text(280,1067,'M2 发布前必须保住 M1 需要的全部文件。',size=21,color=MUTED,anchor='middle')
    d.text(280,1105,'图示为正常同步边界，不是实际故障追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def redis_wait_offset_target():
    d = Drawing('redis-wait-offset-target', 880, '等待自己的写入，不追逐移动终点', '教学位置 · 单位为复制流字节位置 · 非实测')
    rows=[
        (112,'A 的 WAIT 2 1000','捕获目标 w=1040，保持不变',WHITE),
        (268,'M 的当前复制位置','另一连接 B 写入后：1080',WHITE),
        (424,'R1 已确认：1080','1080 ≥ 1040 → 计入',GREEN),
        (580,'R2 已确认：1000','1000 < 1040 → 不计入',PEACH),
    ]
    for y,title,detail,fill in rows:d.card(32,y,496,116,title,detail,fill,size=24)
    d.rule(742)
    d.text(280,784,'当前计数 1 < 要求 2，A 继续等待',size=24,weight=600,anchor='middle')
    d.text(280,827,'主节点自己不算进要求的副本数量。',size=22,color=MUTED,anchor='middle')
    d.save()


def redis_wait_ack_timeout():
    d = Drawing('redis-wait-ack-timeout', 1020, '同一等待目标，两种结束条件', '教学时序 · 向下为先后 · 每个分支独立推演')
    d.card(32,112,496,116,'共同起点：目标 1040','R1=1080，R2=1000 → 计数 1',WHITE,size=24)
    d.arrow([(280,236),(280,269)],color='teal')
    d.rect(32,282,496,184,GREEN)
    d.text(50,319,'分支一：有效确认先到',size=24,weight=600)
    d.text(50,365,'R2 报告已处理到 1120',size=24)
    d.text(50,408,'两个副本都覆盖 1040 → 返回 2',size=23)
    d.text(50,446,'M 上 workers=15 保留',size=22,color=MUTED)
    d.rule(510)
    d.rect(32,554,496,184,PEACH)
    d.text(50,591,'分支二：超时处理先到',size=24,weight=600)
    d.text(50,637,'R2 仍未覆盖 1040',size=24)
    d.text(50,680,'只有一个副本达标 → 返回 1',size=23)
    d.text(50,718,'M 上 workers=15 仍然保留',size=22,color=MUTED)
    d.rule(790)
    d.text(280,836,'WAIT 超时不撤销已经执行的 SET。',size=23,weight=600,anchor='middle')
    d.text(280,883,'调用方必须比较返回数量与要求数量。',size=22,anchor='middle')
    d.text(280,930,'普通 ACK 不等于 AOF 已完成 fsync。',size=22,color=MUTED,anchor='middle')
    d.text(280,977,'位置与时序为教学设定，不表示定时精度。',size=20,color=MUTED,anchor='middle')
    d.save()


def redis_waitaof_two_frontiers():
    d = Drawing('redis-waitaof-two-frontiers', 900, '已经处理，不等于已经同步完成', '教学位置 · 同一连接目标 w=1040 · 非实测')
    d.card(32,112,496,104,'WAITAOF 1 1 2000','要求：本机 1 份，副本至少 1 份',WHITE,size=24)
    for y,name in [(262,'M'),(422,'R1'),(582,'R2')]:
        d.rect(32,y,496,120,PEACH)
        d.text(50,y+34,name+'：已处理到 1120',size=24,weight=600)
        d.text(50,y+77,'已发布同步位置 F=1000',size=23)
        d.text(50,y+109,'1000 < 1040 → 同步条件未满足',size=21,color=MUTED)
    d.rule(750)
    d.text(280,795,'当前完成数量：[本机 0，副本 0]',size=24,weight=600,anchor='middle')
    d.text(280,842,'普通复制确认不能替代同步确认。',size=22,color=MUTED,anchor='middle')
    d.save()


def redis_waitaof_job_result():
    d = Drawing('redis-waitaof-job-result', 1130, '任务完成，发布它捕获的那份位置', '教学时序 · 向下为先后 · M 已同步到 1040')
    rows=[
        ('① R1 提交同步任务 J1080','相应 AOF 已写出，任务位置 1080','任务同时携带文件描述符',WHITE),
        ('② 主线程继续处理到 1200','任务 J1080 仍在后台进行','在线进度与任务目标分别前进',PEACH),
        ('③ 工作线程同步成功','发布任务捕获的位置 1080','不能直接冒用最新处理位置 1200',GREEN),
        ('④ R1 主线程接入完成结果','F_R1=1080，向 M 报告 FACK','报告传递的是同步完成前缀',WHITE),
        ('⑤ M 收到远端确认','本机 1040，R1 同步确认 1080','都覆盖目标 1040 → 返回 [1,1]',GREEN),
    ]
    for i,(title,state,detail,fill) in enumerate(rows):
        y=112+i*176
        d.rect(32,y,496,134,fill)
        d.text(50,y+34,title,size=24,weight=600)
        d.text(50,y+76,state,size=23)
        d.text(50,y+112,detail,size=22,color=MUTED)
        if i<4:d.arrow([(280,y+142),(280,y+164)],color='teal')
    d.rule(990)
    d.text(280,1028,'完成依据绑定任务，不能追着最新数字走。',size=21,anchor='middle')
    d.text(280,1067,'本地同步、结果发布、远端报告分别完成。',size=21,color=MUTED,anchor='middle')
    d.text(280,1105,'位置与交错为教学设定，不是运行追踪。',size=20,color=MUTED,anchor='middle')
    d.save()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    drawings = [pipe_flow, pipe_eof, vm_mapping, cow_states, wal_commit, wal_readers,
                git_objects, git_refs, tcp_window, tcp_gap, bloom_insert, bloom_query,
                snapshot_money, snapshot_marker, snapshot_order,
                lsm_path, lsm_versions, lsm_delete,
                rocksdb_version_readers, rocksdb_publication_crash, rocksdb_retirement,
                rocksdb_pressure_loop, rocksdb_debt_budget, rocksdb_stall_recovery,
                rocksdb_snapshot_views, rocksdb_snapshot_stripes, rocksdb_snapshot_release,
                rocksdb_batch_publication, rocksdb_batch_read_view,
                rocksdb_txn_conflict, rocksdb_txn_retry,
                pg_row_versions, pg_snapshot_hole, pg_snapshot_readers,
                pg_hot_chain, pg_hot_prune, pg_ios_candidates, pg_ios_lifecycle,
                pg_ssi_write_skew, pg_ssi_dependencies, pg_ssi_retry,
                pg_group_frontier, pg_group_followers,
                pg_checkpoint_moving_pages, pg_checkpoint_redo_start, pg_checkpoint_publication,
                linux_vfs_open_state, linux_vfs_unlink_lifetime,
                linux_pagecache_shared, linux_pagecache_redirty,
                linux_mmap_fault, linux_mmap_sharing,
                linux_epoll_ready, linux_epoll_level,
                linux_futex_handoff, linux_futex_check_sleep,
                linux_pidns_views, linux_pidns_lifecycle,
                linux_cgroup_budget, linux_cgroup_throttle,
                linux_memcg_reclaim, linux_memcg_max,
                go_netpoll_handoff, go_netpoll_resume,
                go_stack_copy, go_stack_pointers,
                go_gc_deletion, go_gc_insertion,
                go_scheduler_steal, go_scheduler_claim,
                go_preempt_safe_point, go_preempt_resume,
                go_channel_handoff, go_channel_wait_race,
                go_select_registration, go_select_winner,
                go_context_cancel_tree, go_context_register_race,
                go_errgroup_buffer_lifetime, go_errgroup_cancel_join,
                go_singleflight_register, go_singleflight_delivery,
                go_weighted_admission, go_weighted_cancel,
                go_rate_reservation, go_rate_cancel,
                kafka_log_cursors, kafka_log_replay, kafka_log_retention,
                kafka_partition_order, kafka_partition_expansion,
                kafka_ack_frontier, kafka_ack_handoff,
                kafka_idempotent_retry, kafka_idempotent_scope,
                kafka_lso_frontier, kafka_lso_outcome,
                kafka_eos_split_commit, kafka_eos_recovery,
                kafka_group_handoff, kafka_group_generation_check,
                kafka_cooperative_target, kafka_cooperative_rounds,
                kafka_compaction_rewrite, kafka_compaction_tombstone,
                flink_checkpoint_cut, flink_checkpoint_replay,
                flink_alignment_mixed_cut, flink_alignment_recovery,
                flink_unaligned_capture, flink_unaligned_recovery,
                flink_filesink_publication, flink_filesink_recovery,
                flink_keygroups_assignment, flink_keygroups_restore,
                flink_watermark_minimum, flink_watermark_window,
                flink_asyncio_segments, flink_asyncio_emission,
                flink_mailbox_wait_cycle, flink_mailbox_yield_resume,
                flink_credit_reserved_capacity, flink_credit_recycle_accounting,
                flink_incremental_file_sets, flink_incremental_retention,
                flink_ttl_visibility, flink_ttl_restore,
                etcd_leader_unknown_commit, etcd_leader_noop_prefix,
                etcd_readindex_two_gaps, etcd_readindex_apply_gate,
                etcd_txn_lost_update, etcd_txn_conditional_retry,
                etcd_watch_snapshot_handoff, etcd_watch_compaction_rebuild,
                etcd_mutex_predecessor_chain, etcd_mutex_predecessor_recheck,
                etcd_receipt_atomic_effect, etcd_receipt_lost_reply,
                etcd_fence_stale_publisher, etcd_fence_receiver_frontier,
                etcd_learner_voter_gap, etcd_learner_promotion,
                etcd_snapshot_log_boundary, etcd_snapshot_tail_replay,
                etcd_pipeline_match_next, etcd_pipeline_full_window,
                etcd_transfer_catchup, etcd_transfer_election,
                etcd_prevote_rejoin, etcd_prevote_two_rounds,
                etcd_quorum_activity_window, etcd_quorum_role_and_commit,
                etcd_defrag_free_slots, etcd_defrag_compact_copy,
                etcd_cindex_shared_commit, etcd_cindex_replay_two_cases,
                bbolt_meta_cow_roots, bbolt_meta_sync_order,
                bbolt_reader_snapshot_roots, bbolt_reader_page_release,
                etcd_buffer_read_lookup, etcd_buffer_read_handoff,
                redis_rdb_cow_view, redis_rdb_save_boundary,
                redis_aof_base_tail, redis_aof_manifest_handoff,
                redis_wait_offset_target, redis_wait_ack_timeout,
                redis_waitaof_two_frontiers, redis_waitaof_job_result]
    for draw in drawings:
        draw()
    print(f'Generated {len(drawings)} teaching diagrams in assets/figures/')


if __name__ == '__main__':
    main()
