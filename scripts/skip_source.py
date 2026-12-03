# -*- coding: utf-8 -*-
"""步骤级跳过记录的唯一数据源（示例报告专用）。

第 3 章表 3-2（按步骤聚合）与第 4 章表 4-1（按原因 × 步骤聚合）都不手写数字，
统一由 SKIP_RECORDS 派生：两表的步骤级计数、两表合计与第 2 章「跳过实例数」
必然一致，改数据只需改 SKIP_RECORDS 一处。
"""

TOTAL_INSTANCES = 128

REASONS = [
    {"code": "R01", "name": "客户未按时到访"},
    {"code": "R02", "name": "会员材料不全"},
    {"code": "R03", "name": "重复预约合并"},
    {"code": "R04", "name": "临时改期"},
    {"code": "R05", "name": "其他"},
]

REASON_NAMES = {r["code"]: r["name"] for r in REASONS}

# 步骤顺序用于同次数时的稳定排序，与 SOP 模板步骤顺序一致
STEP_ORDER = [
    "会员资质预审",
    "到访签到",
    "需求访谈",
    "参观动线讲解",
    "权益说明签署",
    "会员卡交付",
]

# 14 条步骤级跳过记录：每行一个被跳过的步骤实例（实例号均为虚构）
SKIP_RECORDS = [
    {"instance": "A-2303", "step": "到访签到", "reason": "R01"},
    {"instance": "A-2307", "step": "到访签到", "reason": "R01"},
    {"instance": "A-2309", "step": "到访签到", "reason": "R01"},
    {"instance": "A-2314", "step": "到访签到", "reason": "R01"},
    {"instance": "A-2318", "step": "到访签到", "reason": "R01"},
    {"instance": "A-2320", "step": "到访签到", "reason": "R01"},
    {"instance": "A-2322", "step": "会员资质预审", "reason": "R02"},
    {"instance": "A-2324", "step": "会员资质预审", "reason": "R02"},
    {"instance": "A-2326", "step": "会员资质预审", "reason": "R02"},
    {"instance": "A-2329", "step": "会员资质预审", "reason": "R02"},
    {"instance": "A-2331", "step": "需求访谈", "reason": "R03"},
    {"instance": "A-2333", "step": "需求访谈", "reason": "R03"},
    {"instance": "A-2335", "step": "参观动线讲解", "reason": "R04"},
    {"instance": "A-2336", "step": "会员卡交付", "reason": "R05"},
]


def total():
    """跳过实例总数，等于第 2 章「跳过实例数」。"""
    return len(SKIP_RECORDS)


def _step_index(step):
    return STEP_ORDER.index(step)


def by_step():
    """按步骤聚合，返回 [(步骤名, 跳过次数)]，次数降序、同次数按步骤顺序。"""
    counts = {}
    for record in SKIP_RECORDS:
        counts[record["step"]] = counts.get(record["step"], 0) + 1
    ordered = sorted(counts.items(), key=lambda kv: (-kv[1], _step_index(kv[0])))
    return ordered


def by_reason_step():
    """按原因 × 步骤聚合，返回 [(原因代码, 原因名称, 步骤名, 跳过次数)]，次数降序。"""
    counts = {}
    for record in SKIP_RECORDS:
        key = (record["reason"], record["step"])
        counts[key] = counts.get(key, 0) + 1
    rows = [
        (code, REASON_NAMES[code], step, count)
        for (code, step), count in counts.items()
    ]
    rows.sort(key=lambda r: (-r[3], r[0], _step_index(r[2])))
    return rows


def step_rate(count):
    """步骤级跳过率：跳过次数 ÷ 实例总数，保留 1 位小数。"""
    return round(count / TOTAL_INSTANCES * 100, 1)


def reason_ratio(count):
    """原因占比：该原因跳过次数 ÷ 跳过实例总数，保留 1 位小数。"""
    return round(count / total() * 100, 1)


def _self_check():
    assert len(SKIP_RECORDS) == 14, "示例数据固定为 14 条步骤级跳过记录"
    assert len({r["instance"] for r in SKIP_RECORDS}) == 14, "同一实例不应重复出现"
    assert all(r["step"] in STEP_ORDER for r in SKIP_RECORDS), "出现未登记的步骤"
    assert all(r["reason"] in REASON_NAMES for r in SKIP_RECORDS), "出现未登记的原因代码"
    assert sum(c for _s, c in by_step()) == total()
    assert sum(r[3] for r in by_reason_step()) == total()
    assert round(sum(reason_ratio(r[3]) for r in by_reason_step()), 1) == 100.0


_self_check()
