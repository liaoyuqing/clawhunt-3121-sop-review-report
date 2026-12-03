# -*- coding: utf-8 -*-
"""结论判定规则：四选一，且与模板「判断依据填写表」同源。

模板第 9 章的表 9-2 由本文件的 THRESHOLDS 渲染，示例报告的结论也按本文件校验，
保证「模板写的规则」与「示例填的结论」不会各说各话。
"""

OPTIONS = ("保持现版", "小修订", "大修订", "下线")

# 判定顺序即优先级：先判下线，再判大修订，再判小修订，都不触发则保持现版。
THRESHOLDS = [
    {"order": 1, "group": "下线", "item": "近 3 期实例总数", "metric": "recent_total",
     "op": "<", "value": 5, "unit": "个", "threshold_text": "< 5 个", "conclusion": "下线"},
    {"order": 2, "group": "大修订", "item": "实例完成率", "metric": "completed_rate",
     "op": "<", "value": 90.0, "unit": "%", "threshold_text": "< 90%", "conclusion": "大修订"},
    {"order": 3, "group": "大修订", "item": "实例超时率", "metric": "overdue_rate",
     "op": ">", "value": 10.0, "unit": "%", "threshold_text": "> 10%", "conclusion": "大修订"},
    {"order": 4, "group": "大修订", "item": "步骤跳过率", "metric": "skip_rate",
     "op": ">", "value": 15.0, "unit": "%", "threshold_text": "> 15%", "conclusion": "大修订"},
    {"order": 5, "group": "大修订", "item": "同一根因连续两期未闭环", "metric": "same_root_cause",
     "op": "is", "value": True, "unit": "", "threshold_text": "是", "conclusion": "大修订"},
    {"order": 6, "group": "小修订", "item": "实例完成率", "metric": "completed_rate",
     "op": "<", "value": 95.0, "unit": "%", "threshold_text": "< 95%", "conclusion": "小修订"},
    {"order": 7, "group": "小修订", "item": "实例超时率", "metric": "overdue_rate",
     "op": ">", "value": 5.0, "unit": "%", "threshold_text": "> 5%", "conclusion": "小修订"},
    {"order": 8, "group": "小修订", "item": "步骤跳过率", "metric": "skip_rate",
     "op": ">", "value": 5.0, "unit": "%", "threshold_text": "> 5%", "conclusion": "小修订"},
]

FALLBACK = "保持现版"


def normalize_conclusion(text):
    """把填写值规范成四选一；出现第五种表述直接报错。"""
    value = (text or "").strip()
    if value not in OPTIONS:
        raise ValueError(
            "结论只能是 %s 之一，收到：%r" % (" / ".join(OPTIONS), text)
        )
    return value


def evaluate(metrics, same_root_cause_two_periods=False):
    """按 THRESHOLDS 顺序判定；metrics 需含 recent_total / completed_rate /
    overdue_rate / skip_rate。返回 OPTIONS 之一。"""
    for rule in THRESHOLDS:
        if rule["metric"] == "same_root_cause":
            if same_root_cause_two_periods:
                return rule["conclusion"]
            continue
        value = metrics[rule["metric"]]
        if rule["op"] == "<" and value < rule["value"]:
            return rule["conclusion"]
        if rule["op"] == ">" and value > rule["value"]:
            return rule["conclusion"]
    return FALLBACK


def describe(metrics, same_root_cause_two_periods=False):
    """逐条列出是否触发，供示例报告与自检使用。"""
    rows = []
    for rule in THRESHOLDS:
        if rule["metric"] == "same_root_cause":
            hit = same_root_cause_two_periods
            actual = "是" if hit else "否"
        else:
            value = metrics[rule["metric"]]
            hit = (value < rule["value"]) if rule["op"] == "<" else (value > rule["value"])
            actual = ("%s%%" % value) if rule["unit"] == "%" else ("%s 个" % value)
        rows.append({"rule": rule, "actual": actual, "hit": hit})
    return rows
